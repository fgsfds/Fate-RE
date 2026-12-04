"""Check the complete tile-view save path, with rendering calls modeled."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, pack_into, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_start_hook import image
from check_setviewback import OFFSETS as VIEW_OFFSETS
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, BASE, FINISH = 0x5d2f4, 377, 0x80000, 0x54374
STACK, STOP, CLIP_BYTES, ROW_BYTES = 0x3e0000, 0x3ff000, 3200, 4804
OFFSETS = dict(VIEW_OFFSETS, _tilesizx=0x1f2020, _tilesizy=0x1f4020,
               _window_top=0x286b94, _window_bottom=0x286b90,
               _saved_tile_height=0x190310, _waloff=0x1ffca0)
DATA = {name: BASE + offset for name, offset in OFFSETS.items()}
FUNCTIONS = {'setview_': 0x56f0a, 'setaspect_': 0x5708a,
             'setvlinebpl_': 0x74090, 'finish_tile_view_': FINISH}
PARTS = (('tile_view_retained_prefix', 'viewtile', 0, 58),
         ('tile_view_native_modes', 'tvmodes', 58, 42),
         ('tile_view_retained_suffix', 'viewtile', 100, 277))
SAVED = (UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
TABLES = tuple(name for name in OFFSETS if name.startswith('_saved_')
               and name not in ('_saved_startumost', '_saved_startdmost'))
MASK = 0xffffffff


@dataclass(frozen=True)
class Case:
    depth: int = 0
    tile: int = 7
    width: int = 9
    height: int = 5
    left: int = 3
    right: int = 8
    stereo: int = 0x87654321
    chain: int = 0x83
    backend: int = 0xd7


def exercise(body, epilogue, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(ENTRY, body)
    cpu.mem_write(FINISH, epilogue)
    events = []

    def put(name, value, offset=0, fmt='<I'):
        cpu.mem_write(DATA[name] + offset, pack(fmt, value))

    def get(name, offset=0, fmt='<I'):
        return unpack(fmt, cpu.mem_read(DATA[name] + offset, len(pack(fmt, 0))))[0]

    old_frame, new_frame = 0x340000, 0x350000
    window = (case.left, 11, case.right, 24)
    for name, value in zip(('left', 'top', 'right', 'bottom'), window):
        put('_window_' + name, value)
    put('_view_stack_depth', case.depth)
    put('_restored_stereo_mode', case.stereo)
    put('_chainstat', case.chain, fmt='<B')
    put('_video_backend', case.backend, fmt='<B')
    put('_frameplace', old_frame)
    put('_bytesperline', 320)
    for name in TABLES:
        cpu.mem_write(DATA[name], b'\xa5' * 16)
    cpu.mem_write(DATA['_tilesizx'], b'\xa6' * 8192)
    cpu.mem_write(DATA['_tilesizy'], b'\xb4' * 8192)
    cpu.mem_write(DATA['_waloff'], b'\0' * 16384)
    put('_waloff', new_frame, 4 * case.tile)
    upper = b''.join(pack('<H', 100 + i) for i in range(1600))
    lower = b''.join(pack('<H', 1800 - i) for i in range(1600))
    cpu.mem_write(DATA['_startumost'], upper)
    cpu.mem_write(DATA['_startdmost'], lower)
    for name in ('_saved_startumost', '_saved_startdmost'):
        cpu.mem_write(DATA[name] - 16, b'\x93' * 16 + b'\xa5' * CLIP_BYTES + b'\x94' * 16)
    cpu.mem_write(DATA['_ylookup'] - 16, b'\x95' * 16 + b'\xa5' * ROW_BYTES + b'\x96' * 16)
    start, end = case.left * 2, (case.right + 1) * 2
    expected_clips = []
    for original in (upper, lower):
        saved = bytearray(b'\xa5' * CLIP_BYTES)
        saved[start:end] = original[start:end]
        expected_clips.append(saved)
    expected_tables = {name: bytearray(b'\xa5' * 16) for name in TABLES}
    values = dict(_saved_window_left=window[0], _saved_window_top=window[1],
                  _saved_window_right=window[2], _saved_window_bottom=window[3],
                  _saved_tile_width=case.width, _saved_tile_height=case.height,
                  _saved_stereo_mode=case.stereo, _saved_chainstat=case.chain,
                  _saved_video_backend=case.backend, _saved_frameplace=old_frame)
    for name, value in values.items():
        pack_into('<I', expected_tables[name], 4 * case.depth, value)

    def hook(machine, address, _size, name):
        if name == 'setview_':
            args = tuple(machine.reg_read(reg) for reg in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
            events.append(('view', *args))
            assert get('_view_stack_depth') == case.depth
            assert (get('_restored_stereo_mode'), get('_chainstat', fmt='<B'),
                    get('_video_backend', fmt='<B'), get('_frameplace')) == (0, 0, 2, new_frame)
            for field, expected in expected_tables.items():
                assert cpu.mem_read(DATA[field], 16) == expected
            for field, expected in zip(('_saved_startumost', '_saved_startdmost'), expected_clips):
                assert cpu.mem_read(DATA[field], CLIP_BYTES) == expected
            for field, value in zip(('left', 'top', 'right', 'bottom'), args):
                put('_window_' + field, value)
            # Modeled rendering setup overwrites active clips after they were saved.
            cpu.mem_write(DATA['_startumost'], b'\x6d' * CLIP_BYTES)
            cpu.mem_write(DATA['_startdmost'], b'\x7e' * CLIP_BYTES)
        elif name == 'setaspect_':
            events.append(('aspect', machine.reg_read(UC_X86_REG_EAX)))
        else:
            events.append(('stride', machine.reg_read(UC_X86_REG_EAX)))
        clobbers = (UC_X86_REG_EAX,) if name == 'setvlinebpl_' else (
            UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX)
        for index, reg in enumerate(clobbers):
            machine.reg_write(reg, 0xacdc1000 + index)

    for name in ('setview_', 'setaspect_', 'setvlinebpl_'):
        address = FUNCTIONS[name]
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, hook, user_data=name, begin=address, end=address)
    for index, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x88880000 + index)
    cpu.reg_write(UC_X86_REG_EAX, 0x5a5a0000 | case.tile)
    cpu.reg_write(UC_X86_REG_EDX, case.width)
    cpu.reg_write(UC_X86_REG_EBX, case.height)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK - 128, b'\xa7' * 128)
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xa5' * 16)
    cpu.emu_start(ENTRY, STOP, count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == 0x88880000 + index for index, reg in enumerate(SAVED))
    assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
    assert cpu.mem_read(STACK - 128, 100) == b'\xa7' * 100
    assert events == [('view', 0, 0, case.height - 1, case.width - 1),
                      ('aspect', 65536), ('stride', case.height)], (case, events)
    assert get('_view_stack_depth') == case.depth + 1
    assert get('_restored_stereo_mode') == 0 and get('_chainstat', fmt='<B') == 0
    assert get('_video_backend', fmt='<B') == 2 and get('_frameplace') == new_frame
    assert get('_bytesperline') == 320
    assert tuple(get('_window_' + field) for field in ('left', 'top', 'right', 'bottom')) == (
        0, 0, case.height - 1, case.width - 1)
    for field, expected in expected_tables.items():
        assert cpu.mem_read(DATA[field], 16) == expected
    for field, expected in zip(('_saved_startumost', '_saved_startdmost'), expected_clips):
        assert cpu.mem_read(DATA[field], CLIP_BYTES) == expected
        assert cpu.mem_read(DATA[field] - 16, 16) == b'\x93' * 16
        assert cpu.mem_read(DATA[field] + CLIP_BYTES, 16) == b'\x94' * 16
    for field, fill, value in (('_tilesizx', b'\xa6', case.width), ('_tilesizy', b'\xb4', case.height)):
        expected = bytearray(fill * 8192)
        pack_into('<h', expected, 2 * case.tile, value)
        assert cpu.mem_read(DATA[field], 8192) == expected
    expected_rows = bytearray(b'\xa5' * ROW_BYTES)
    for row in range(case.width + 1):
        pack_into('<I', expected_rows, 4 * row, row * case.height)
    assert cpu.mem_read(DATA['_ylookup'], ROW_BYTES) == expected_rows
    assert cpu.mem_read(DATA['_ylookup'] - 16, 16) == b'\x95' * 16
    assert cpu.mem_read(DATA['_ylookup'] + ROW_BYTES, 16) == b'\x96' * 16
    assert cpu.mem_read(DATA['_startumost'], CLIP_BYTES) == b'\x6d' * CLIP_BYTES
    assert cpu.mem_read(DATA['_startdmost'], CLIP_BYTES) == b'\x7e' * CLIP_BYTES


def check(executable, build):
    pointers = read_le_fixups(executable)['pointers']
    raw = ENTRY + 0x25600
    original_raw = executable[raw:raw + SIZE]
    candidate = bytearray(SIZE)
    total_refs = 0
    for symbol, obj, offset, size in PARTS:
        code, refs = bind_leaf_details((build / (obj + '.obj')).read_bytes(), symbol, OFFSETS,
                                      address=ENTRY + offset, functions=FUNCTIONS)
        assert len(code) == size and code == original_raw[offset:offset + size]
        verify_leaf_relocations(code, refs, pointers, ENTRY + offset)
        total_refs += len(refs)
        loaded, _ = bind_leaf_details((build / (obj + '.obj')).read_bytes(), symbol, DATA,
                                     address=ENTRY + offset, functions=FUNCTIONS)
        candidate[offset:offset + size] = loaded
    assert total_refs == 37
    mapped = image(executable)
    original, epilogue = bytes(mapped[ENTRY:ENTRY + SIZE]), bytes(mapped[FINISH:FINISH + 8])
    assert epilogue == bytes.fromhex('83c4085d5f5e59c3')
    cases = [Case(depth=d, tile=4095 if d & 1 else 0) for d in range(4)] + [
        Case(width=1, height=1, left=0, right=0), Case(left=1, right=2),
        Case(left=2, right=4), Case(depth=3, left=1599, right=1599),
        Case(left=1598, right=1599), Case(left=0, right=1599),
        Case(depth=3, width=1200, height=1600),
        Case(depth=2, width=200, height=320, stereo=0, chain=0, backend=0),
        Case(width=320, height=200, stereo=MASK, chain=255, backend=255),
    ]
    for case in cases:
        for body in (original, bytes(candidate)):
            exercise(body, epilogue, case)
    print(f'PASS: {SIZE} exact placed bytes, {total_refs} LE pointers, {len(cases)} complete tile-save cases for original and C')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
