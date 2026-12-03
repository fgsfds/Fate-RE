"""Verify loadtile's ART/cache call contract with modeled I/O and its real return."""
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

ENTRY, SIZE, BASE, FINISH = 0x4bb0d, 385, 0x80000, 0x4abbe
STACK, STOP, CACHED, ALLOCATED = 0x3e0000, 0x3ff000, 0x350000, 0x350100
MASK = 0xffffffff
OFFSETS = {
    '_tilesizx': 0x1f2020, '_tilesizy': 0x1f4020, '_art_tile_file': 0x1e3d20,
    '_walock': 0x1f8ca0, '_waloff': 0x1ffca0, '_art_tile_offsets': 0x1e6fe0,
    '_debug_tile_loads': 0x1418f, '_loaded_art_number': 0x2863c4,
    '_art_file_position': 0x2863c8, '_shutdown_art_handle': 0x1418b,
    '_art_filename': 0x2863a8, '_tile_load_message': 0x1bd5,
}
FUNCTIONS = {
    'finish_tile_load_': FINISH, 'shutdown_close_art_': 0x41503,
    'open_tile_art_': 0x41281, 'seek_tile_art_': 0x41451,
    'read_tile_art_': 0x4137d, 'faketimerhandler_': 0x31ec4,
    'allocache_': 0x40c73, 'printf_': 0x40bb4,
}
DATA = {name: BASE + offset for name, offset in OFFSETS.items()}
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)


@dataclass(frozen=True)
class Case:
    tile: int = 7
    width: int = 3
    height: int = 4
    archive: int = 7
    current: int = 7
    handle: int = 11
    cached: bool = True
    position: int = 100
    offset: int = 100
    debug: bool = False
    opened: int = 29
    tail_offset: int | None = None
    read_result: int | None = None


def exercise(body, epilogue, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(ENTRY, body)
    cpu.mem_write(FINISH, epilogue)
    events = []
    read_seen = False
    valid_tile = 0 <= case.tile < 4096
    active = valid_tile and case.width * case.height > 0
    size = case.width * case.height
    destination = CACHED if case.cached else ALLOCATED
    transferred = size if case.read_result is None else max(0, case.read_result)

    def write(name, fmt, value, offset=0):
        cpu.mem_write(DATA[name] + offset, pack(fmt, value))

    def word(name, offset=0):
        return unpack('<I', cpu.mem_read(DATA[name] + offset, 4))[0]

    cpu.mem_write(DATA['_walock'], b'\x80' * 4096)
    for pointer in (CACHED, ALLOCATED):
        cpu.mem_write(pointer, b'\xcc' * 32)
    if valid_tile:
        write('_tilesizx', '<h', case.width, 2 * case.tile)
        write('_tilesizy', '<h', case.height, 2 * case.tile)
        write('_art_tile_file', '<B', case.archive, case.tile)
        write('_waloff', '<I', CACHED if case.cached else 0, 4 * case.tile)
        write('_art_tile_offsets', '<I', case.offset, 4 * case.tile)
    write('_loaded_art_number', '<I', case.current & MASK)
    write('_shutdown_art_handle', '<I', case.handle & MASK)
    write('_art_file_position', '<I', case.position)
    write('_debug_tile_loads', '<B', int(case.debug))
    cpu.mem_write(DATA['_art_filename'], b'tiles000.art\0')
    table_before = bytes(cpu.mem_read(DATA['_waloff'], 4096 * 4))
    offsets_before = bytes(cpu.mem_read(DATA['_art_tile_offsets'], 4096 * 4))

    def poison(*registers):
        for index, reg in enumerate(registers):
            cpu.reg_write(reg, 0xacdc1000 + index)

    def hook(machine, address, _size, name):
        nonlocal read_seen
        eax, edx, ebx = (machine.reg_read(reg) for reg in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX))
        if name == 'shutdown_close_art_':
            events.append(('close', eax))
            poison(UC_X86_REG_EAX)
        elif name == 'open_tile_art_':
            assert eax == DATA['_art_filename'] and edx == 0
            path = bytes(machine.mem_read(eax, 13)).split(b'\0', 1)[0]
            events.append(('open', path))
            assert word('_art_file_position') == 0
            assert word('_loaded_art_number') == case.archive
            machine.reg_write(UC_X86_REG_EAX, case.opened & MASK)
            poison(UC_X86_REG_EDX)
        elif name == 'allocache_':
            assert (eax, edx, ebx) == (DATA['_waloff'] + 4 * case.tile, size,
                                       DATA['_walock'] + case.tile)
            assert machine.mem_read(ebx, 1) == b'\xc7'
            events.append(('allocate', size))
            machine.mem_write(eax, pack('<I', ALLOCATED))
            poison(UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX)
        elif name == 'seek_tile_art_':
            events.append(('seek', eax, edx, ebx))
            poison(UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX)
        elif name == 'read_tile_art_':
            assert edx == destination and ebx == size
            events.append(('read', eax, ebx))
            assert 0 <= transferred <= size
            if transferred:
                machine.mem_write(edx, bytes((3 + 7 * i) & 255 for i in range(transferred)))
            read_seen = True
            poison(UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX)
            if case.read_result is not None:
                machine.reg_write(UC_X86_REG_EAX, case.read_result & MASK)
        elif name == 'faketimerhandler_':
            events.append(('timer',))
            if read_seen and case.tail_offset is not None:
                # Synthetic callback mutation checks the original post-call reload.
                write('_art_tile_offsets', '<I', case.tail_offset, 4 * case.tile)
            poison(UC_X86_REG_EAX)
        elif name == 'printf_':
            esp = machine.reg_read(UC_X86_REG_ESP)
            fmt, tile = unpack('<Ii', machine.mem_read(esp + 4, 8))
            assert fmt == DATA['_tile_load_message']
            events.append(('debug', tile))
            poison(UC_X86_REG_EAX)
        else:
            raise AssertionError(name)

    for name, address in FUNCTIONS.items():
        if address == FINISH:
            continue
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, hook, user_data=name, begin=address, end=address)
    for index, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x88880000 + index)
    cpu.reg_write(UC_X86_REG_EAX, 0x5a5a0000 | (case.tile & 0xffff))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK - 128, b'\xa7' * 128)
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xa5' * 16)
    cpu.emu_start(ENTRY, STOP, count=1500)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == 0x88880000 + index for index, reg in enumerate(SAVED))
    assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
    # Six saved registers, at most two debug arguments and a return address.
    assert cpu.mem_read(STACK - 128, 92) == b'\xa7' * 92

    expected = []
    handle = case.handle & MASK
    position = case.position
    if active:
        if case.archive != case.current:
            if handle != MASK:
                expected.append(('close', handle))
            expected += [('open', f'tiles{case.archive:03}.art'.encode()), ('timer',)]
            handle, position = case.opened & MASK, 0
        if case.debug:
            expected.append(('debug', case.tile))
        if not case.cached:
            expected.append(('allocate', size))
        if position != case.offset:
            expected += [('seek', handle, (case.offset - position) & MASK, 1), ('timer',)]
        expected += [('read', handle, size), ('timer',)]
        final_offset = case.offset if case.tail_offset is None else case.tail_offset
        assert word('_art_file_position') == (final_offset + size) & MASK
        payload = bytes((3 + 7 * i) & 255 for i in range(transferred)) + b'\xcc' * (32 - transferred)
        assert cpu.mem_read(destination, 32) == payload
    else:
        assert word('_art_file_position') == case.position
    assert events == expected, (case, events, expected)
    assert word('_shutdown_art_handle') == handle
    assert word('_loaded_art_number') == ((case.archive if active else case.current) & MASK)
    expected_table = bytearray(table_before)
    expected_offsets = bytearray(offsets_before)
    expected_locks = bytearray(b'\x80' * 4096)
    if active and not case.cached:
        expected_table[4 * case.tile:4 * case.tile + 4] = pack('<I', ALLOCATED)
        expected_locks[case.tile] = 199
    if active and case.tail_offset is not None:
        expected_offsets[4 * case.tile:4 * case.tile + 4] = pack('<I', case.tail_offset)
    assert cpu.mem_read(DATA['_waloff'], 4096 * 4) == expected_table
    assert cpu.mem_read(DATA['_art_tile_offsets'], 4096 * 4) == expected_offsets
    assert cpu.mem_read(DATA['_walock'], 4096) == expected_locks


def check(executable, obj):
    code, refs = bind_leaf_details(obj, 'loadtile_', OFFSETS, address=ENTRY, functions=FUNCTIONS)
    raw = ENTRY + 0x25600
    assert len(code) == SIZE and code == executable[raw:raw + SIZE] and len(refs) == 25
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    candidate, _ = bind_leaf_details(obj, 'loadtile_', DATA, address=ENTRY, functions=FUNCTIONS)
    mapped = image(executable)
    original = bytes(mapped[ENTRY:ENTRY + SIZE])
    fmt = DATA['_tile_load_message']
    assert bytes(mapped[fmt:fmt + 32]).split(b'\0', 1)[0] == b'Tile:%ld\n'
    epilogue = bytes(mapped[FINISH:FINISH + 7])
    assert epilogue == bytes.fromhex('5d5f5e5a595bc3')
    cases = [Case(tile=n) for n in (-32768, -1, 4096, 32767)] + [
        Case(width=0), Case(width=-3), Case(width=-3, height=-4),
        Case(tile=0, archive=0, current=0, cached=False, position=0, offset=0),
        Case(tile=4095, archive=255, current=0, offset=200),
        Case(archive=42, current=0, handle=-1, cached=False, offset=0, debug=True),
        Case(archive=100, current=-1, opened=-1, offset=4),
        Case(offset=20), Case(cached=False, position=20, offset=100), Case(debug=True),
        Case(position=MASK - 1, offset=1), Case(position=MASK - 7, offset=MASK - 7),
        Case(offset=80, tail_offset=MASK - 3),
        Case(read_result=3), Case(read_result=0), Case(read_result=-1),
    ]
    for case in cases:
        for body in (original, candidate):
            exercise(body, epilogue, case)
    # Every serialized archive byte, with and without an existing ART handle.
    for archive in range(256):
        for old_handle in (-1, 11):
            case = Case(archive=archive, current=-1, handle=old_handle,
                        tile=4095 if archive & 1 else 0,
                        cached=bool(archive & 2), offset=archive * 13,
                        debug=bool(archive & 4))
            for body in (original, candidate):
                exercise(body, epilogue, case)
    print(f'PASS: {SIZE} exact bytes, {len(refs)} LE pointers, {len(cases)} ART/cache and 512 archive-byte cases for original and C')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
