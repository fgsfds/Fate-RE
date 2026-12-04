"""Check saved-view restoration with modeled view calls and real string copies."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, BASE, FINISH = 0x5d46d, 309, 0x80000, 0x4abbe
STACK, STOP, CLIP_BYTES, ROW_BYTES = 0x3e0000, 0x3ff000, 3200, 1201 * 4
OFFSETS = {
    '_view_stack_depth': 0x14190, '_window_left': 0x286b9c, '_window_right': 0x286b98,
    '_restored_stereo_mode': 0x14004, '_saved_window_left': 0x1902f0,
    '_saved_window_top': 0x1902c0, '_saved_window_right': 0x1902e0,
    '_saved_window_bottom': 0x190350, '_saved_stereo_mode': 0x1902d0,
    '_saved_chainstat': 0x190340, '_saved_video_backend': 0x190320,
    '_saved_frameplace': 0x190330, '_saved_tile_width': 0x190300,
    '_bytesperline': 0x286b64, '_frameplace': 0x286b74, '_ylookup': 0x286bb0,
    '_startumost': 0x1f13a0, '_startdmost': 0x1f8020,
    '_saved_startumost': 0x1a31e0, '_saved_startdmost': 0x1a7060,
    '_chainstat': 0x14003, '_video_backend': 0x2891db,
}
FUNCTIONS = {'setview_': 0x56f0a, 'setvlinebpl_': 0x74090,
             'finish_restored_view_': FINISH}
DATA = {name: BASE + offset for name, offset in OFFSETS.items()}
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
MASK = 0xffffffff
TABLES = tuple(name for name in OFFSETS if name.startswith('_saved_')
               and name not in ('_saved_startumost', '_saved_startdmost'))


@dataclass(frozen=True)
class Case:
    depth: int = 1
    left: int = 3
    right: int = 8
    widths: tuple = (6, 8, 5, 12)
    stride: int = 320
    post_depth: int | None = None
    post_stride: int | None = None


def exercise(body, epilogue, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(ENTRY, body)
    cpu.mem_write(FINISH, epilogue)
    events = []

    def write(name, value, offset=0, fmt='<I'):
        cpu.mem_write(DATA[name] + offset, pack(fmt, value))

    def read(name, fmt='<I'):
        return unpack(fmt, cpu.mem_read(DATA[name], len(pack(fmt, 0))))[0]

    write('_view_stack_depth', case.depth, fmt='<i')
    write('_window_left', 100)
    write('_window_right', 200)
    write('_bytesperline', case.stride & MASK)
    write('_restored_stereo_mode', 0xdeadbeef)
    write('_chainstat', 0x55, fmt='<B')
    write('_video_backend', 0x66, fmt='<B')
    write('_frameplace', 0x350000)
    selected = case.depth - 1
    for slot in range(4):
        left, right = (case.left, case.right) if slot == selected else (slot * 10, slot * 10 + 7)
        for axis, value in [('left', left), ('right', right), ('top', 2 + slot), ('bottom', 20 + slot)]:
            write('_saved_window_' + axis, value, 4 * slot)
        write('_saved_tile_width', case.widths[slot], 4 * slot, '<i')
        write('_saved_stereo_mode', 0x87654300 + slot, 4 * slot)
        write('_saved_chainstat', 0xa1b2c380 + slot, 4 * slot)
        write('_saved_video_backend', 0xe1f2ab40 + slot, 4 * slot)
        write('_saved_frameplace', 0x360000 + slot * 0x100, 4 * slot)
    tables_before = {name: bytes(cpu.mem_read(DATA[name], 16)) for name in TABLES}
    upper = b''.join(pack('<H', i + 100) for i in range(1600))
    lower = b''.join(pack('<H', 1800 - i) for i in range(1600))
    for name, fill in (('_startumost', b'\xa6'), ('_startdmost', b'\xb4')):
        cpu.mem_write(DATA[name] - 16, b'\x93' * 16 + fill * CLIP_BYTES + b'\x94' * 16)
    cpu.mem_write(DATA['_saved_startumost'], upper)
    cpu.mem_write(DATA['_saved_startdmost'], lower)
    cpu.mem_write(DATA['_ylookup'] - 16, b'\x95' * 16 + b'\xa5' * ROW_BYTES + b'\x96' * 16)

    def hook(machine, _address, _size, name):
        if name == 'setview_':
            args = tuple(machine.reg_read(reg) for reg in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
            assert read('_view_stack_depth') == selected
            events.append(('view', *args))
            write('_window_left', args[0])
            write('_window_right', args[2])
            # Synthetic mutations check the original post-call global reloads.
            if case.post_depth is not None:
                write('_view_stack_depth', case.post_depth)
            if case.post_stride is not None:
                write('_bytesperline', case.post_stride & MASK)
            for index, reg in enumerate((UC_X86_REG_EAX, UC_X86_REG_EBX,
                                         UC_X86_REG_ECX, UC_X86_REG_EDX)):
                machine.reg_write(reg, 0xacdc1000 + index)
        else:
            events.append(('stride', machine.reg_read(UC_X86_REG_EAX)))
            machine.reg_write(UC_X86_REG_EAX, 0xacdc1000)

    for name in ('setview_', 'setvlinebpl_'):
        address = FUNCTIONS[name]
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, hook, user_data=name, begin=address, end=address)
    for index, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x88880000 + index)
    cpu.reg_write(UC_X86_REG_EAX, 0x12345678)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK - 128, b'\xa7' * 128)
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xa5' * 16)
    cpu.emu_start(ENTRY, STOP, count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == 0x88880000 + index for index, reg in enumerate(SAVED))
    assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
    assert cpu.mem_read(STACK - 128, 100) == b'\xa7' * 100
    expected_upper, expected_lower = bytearray(b'\xa6' * CLIP_BYTES), bytearray(b'\xb4' * CLIP_BYTES)
    expected_rows = bytearray(b'\xa5' * ROW_BYTES)
    if case.depth > 0:
        depth = selected if case.post_depth is None else case.post_depth
        stride = case.stride if case.post_stride is None else case.post_stride
        assert events == [('view', case.left, 2 + selected, case.right, 20 + selected),
                          ('stride', stride & MASK)], (case, events)
        assert read('_view_stack_depth') == depth
        assert (read('_window_left'), read('_window_right')) == (case.left, case.right)
        start, end = 2 * case.left, 2 * (case.right + 1)
        expected_upper[start:end] = upper[start:end]
        expected_lower[start:end] = lower[start:end]
        assert read('_restored_stereo_mode') == 0x87654300 + depth
        assert read('_chainstat', '<B') == 0x80 + depth
        assert read('_video_backend', '<B') == 0x40 + depth
        assert read('_frameplace') == 0x360000 + depth * 0x100
        limit = case.widths[0] if depth == 0 else max(case.widths[depth - 1:depth + 1])
        for row in range(limit + 1):
            expected_rows[4 * row:4 * row + 4] = pack('<I', (row * stride) & MASK)
    else:
        assert not events and read('_view_stack_depth', '<i') == case.depth
        assert (read('_window_left'), read('_window_right')) == (100, 200)
        assert (read('_restored_stereo_mode'), read('_chainstat', '<B'),
                read('_video_backend', '<B'), read('_frameplace')) == (0xdeadbeef, 0x55, 0x66, 0x350000)
    for name, expected in (('_startumost', expected_upper), ('_startdmost', expected_lower)):
        assert cpu.mem_read(DATA[name], CLIP_BYTES) == expected, (case, name)
        assert cpu.mem_read(DATA[name] - 16, 16) == b'\x93' * 16
        assert cpu.mem_read(DATA[name] + CLIP_BYTES, 16) == b'\x94' * 16
    assert cpu.mem_read(DATA['_ylookup'], ROW_BYTES) == expected_rows
    assert cpu.mem_read(DATA['_ylookup'] - 16, 16) == b'\x95' * 16
    assert cpu.mem_read(DATA['_ylookup'] + ROW_BYTES, 16) == b'\x96' * 16
    assert bytes(cpu.mem_read(DATA['_saved_startumost'], CLIP_BYTES)) == upper
    assert bytes(cpu.mem_read(DATA['_saved_startdmost'], CLIP_BYTES)) == lower
    assert {name: bytes(cpu.mem_read(DATA[name], 16)) for name in TABLES} == tables_before


def check(executable, obj):
    code, refs = bind_leaf_details(obj, 'setviewback_', OFFSETS, address=ENTRY, functions=FUNCTIONS)
    raw = ENTRY + 0x25600
    assert len(code) == SIZE and code == executable[raw:raw + SIZE] and len(refs) == 31
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    candidate, _ = bind_leaf_details(obj, 'setviewback_', DATA, address=ENTRY, functions=FUNCTIONS)
    mapped = image(executable)
    original, epilogue = bytes(mapped[ENTRY:ENTRY + SIZE]), bytes(mapped[FINISH:FINISH + 7])
    assert epilogue == bytes.fromhex('5d5f5e5a595bc3')
    cases = [Case(depth=d) for d in (0, -1, -2147483648, 1, 2, 3, 4)] + [
        Case(left=0, right=0, widths=(0, 0, 0, 0)),
        Case(left=1, right=2), Case(left=2, right=4),
        Case(depth=2, widths=(11, 5, 7, 8)), Case(depth=2, widths=(4, 9, 7, 8)),
        Case(depth=3, widths=(4, 10, 10, 8)),
        Case(depth=4, left=1599, right=1599), Case(depth=4, left=1598, right=1599),
        Case(left=0, right=1599, widths=(320, 200, 320, 200)),
        Case(depth=4, widths=(5, 7, 900, 1200)), Case(depth=2, widths=(-3, -1, 7, 8)),
        Case(stride=0xfffffffc), Case(post_stride=640),
        Case(depth=4, widths=(3, 9, 1, 5), post_depth=1),
    ]
    for case in cases:
        for body in (original, candidate):
            exercise(body, epilogue, case)
    print(f'PASS: {SIZE} exact bytes, {len(refs)} LE pointers, {len(cases)} modeled view cases for original and C')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
