"""Verify board visibility traversal and tile preloading with a two-sector board."""
import argparse
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, BASE = 0x34211, 723, 0x80000
SYMBOL = 'finalize_board_state_'
STACK, STOP, LOADTILE = 0x3e0000, 0x3ff000, 0x4bb0d
REGISTERS = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
             UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
OFFSETS = {
    '_numsectors': 0x289154, '_player_sprite': 0x62f2c, '_board_sector_queue': 0x1d12c,
    '_sector': 0x27c3a0, '_wall': 0x2310a0, '_waloff': 0x1ffca0, '_automapping': 0x2891d8,
    '_show2dsector': 0x1ec6a0, '_show2dwall': 0x1ec920, '_show2dsprite': 0x1ecfa0,
}
DATA = {name: BASE + offset for name, offset in OFFSETS.items()}
CALLS = {'loadtile_': LOADTILE}
MASKS = {'_show2dsector': 128, '_show2dwall': 1024, '_show2dsprite': 512}


def cases():
    for sector in (-32768, -1, 2, 32767):
        yield dict(sector=sector), []
    yield dict(sector=1), [12, 13, 20, 10, 21, 22]
    yield dict(cached=()), [10, 11, 20, 21, 12, 13, 22, 23]
    yield dict(cached=range(10, 24)), []
    yield dict(solid=True), [10, 20, 21, 22]
    yield dict(hidden=True, solid=True), [10, 20, 21]
    for overlay in (21, 0, 4095, 4096, 0x7fff, 0x8000, 0xffff):
        loads = [10, 20] + ([overlay] if overlay <= 4095 else []) + [12, 13]
        yield dict(overlay=overlay), loads + [22]
        yield dict(overlay=overlay, hidden=True), loads


def exercise(body, address, visited, *, sector=0, hidden=False, solid=False, overlay=21,
             cached=(11, 23)):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(address, body)

    def trace(machine, pc, size, data):
        visited.add(pc - address)

    cpu.hook_add(UC_HOOK_CODE, trace, begin=address, end=address + SIZE - 1)

    def put(field, fmt, value, offset=0):
        cpu.mem_write(DATA[field] + offset, pack(fmt, value))

    put('_numsectors', '<h', 2)
    put('_player_sprite', '<h', 17)
    put('_automapping', '<B', 0xff)
    cpu.mem_write(DATA['_board_sector_queue'], pack('<3h', -1, -1, -1))
    for field, length in MASKS.items():
        cpu.mem_write(DATA[field] - 1, b'\xa5' * (length + 2))
    for index, (start, count, ceiling, floor, lotag) in enumerate(
        ((5, 1 if hidden else 2, 10, 11, 99 if hidden else 0), (7, 1, 12, 13, 0))
    ):
        for offset, value in ((0, start), (2, count), (16, ceiling), (24, floor), (34, lotag)):
            put('_sector', '<h', value, 40 * index + offset)
    following = -1 if solid else 1
    for index, (neighbor, tile, over, lotag) in enumerate(
        ((following, 20, overlay, 0), (following, 22, 0xf002, 99), (-1 if hidden else 0, 20, 23, 0)), 5
    ):
        put('_wall', '<h', neighbor, 32 * index + 12)
        put('_wall', '<h', tile, 32 * index + 16)
        put('_wall', '<H', over, 32 * index + 18)
        put('_wall', '<h', lotag, 32 * index + 26)
    for tile in cached:
        put('_waloff', '<I', 1, 4 * tile)

    loads = []

    def load_tile(machine, _address, _size, _data):
        tile = machine.reg_read(UC_X86_REG_EAX)
        assert 0 <= tile < 4096
        loads.append(tile)
        machine.reg_write(UC_X86_REG_EAX, 0xabababab)
        put('_waloff', '<I', 1, 4 * tile)

    cpu.mem_write(LOADTILE, b'\xc3')
    cpu.hook_add(UC_HOOK_CODE, load_tile, begin=LOADTILE, end=LOADTILE)
    cpu.reg_write(UC_X86_REG_EAX, 0x66660000 | (sector & 0xffff))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xa5' * 16)
    for i, register in enumerate(REGISTERS, 1):
        cpu.reg_write(register, 0x88880000 | i)
    cpu.emu_start(address, STOP, count=10000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
    for i, register in enumerate(REGISTERS, 1):
        assert cpu.reg_read(register) == 0x88880000 | i

    queue = unpack('<3h', cpu.mem_read(DATA['_board_sector_queue'], 6))
    invalid = not 0 <= sector < 2
    expected_queue = (0, -1, -1) if solid else (sector, 1 - sector, -1)
    assert queue == ((-1, -1, -1) if invalid else expected_queue), queue
    assert cpu.mem_read(DATA['_automapping'], 1) == (b'\xff' if invalid else b'\0')
    sectors = 0 if hidden else (1 if solid else 3)
    walls = (0 if hidden else 0x20) | (0 if solid else 0x80)
    sprites = (0x40 if hidden else 0x80) | (0 if solid else 1)
    expected_masks = {'_show2dsector': (0, sectors), '_show2dwall': (0, walls),
                      '_show2dsprite': (17 // 8, sprites)}
    for field, length in MASKS.items():
        pointer = DATA[field]
        # The original clears sector bit -1 for a hidden solid wall.
        before = 0x25 if field == '_show2dsector' and hidden and solid else 0xa5
        assert cpu.mem_read(pointer - 1, 1) == bytes([before])
        assert cpu.mem_read(pointer + length, 1) == b'\xa5'
        if invalid:
            expected = b'\xa5' * length
        else:
            expected = bytearray(length)
            offset, value = expected_masks[field]
            expected[offset] = value
        assert cpu.mem_read(pointer, length) == expected, field
    return loads


def check(executable, obj):
    raw = ENTRY + 0x25600
    code, refs = bind_leaf_details(obj, SYMBOL, OFFSETS, address=ENTRY, functions=CALLS)
    assert len(refs) == 38 and len(code) == SIZE and code == executable[raw:raw + SIZE]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    original = bytes(image(executable)[ENTRY:ENTRY + SIZE])
    relocated, _ = bind_leaf_details(obj, SYMBOL, DATA, address=ENTRY, functions=CALLS)
    other = 0x70000
    moved, _ = bind_leaf_details(obj, SYMBOL, DATA, address=other, functions=CALLS)
    assert original == relocated
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(original, 0))
    offsets = {pc for pc, *_ in instructions}
    assert len(offsets) == 216 and sum(ins == 'call' for _, _, ins, _ in instructions) == 6
    scenarios = list(cases())
    for body, address in ((original, ENTRY), (relocated, ENTRY), (moved, other)):
        visited = set()
        for args, expected in scenarios:
            actual = exercise(body, address, visited, **args)
            assert actual == expected, (args, actual, expected)
        assert visited == offsets, sorted(hex(pc) for pc in visited ^ offsets)
    print(f'PASS: {SIZE} exact bytes, {len(refs)} LE relocations, {len(scenarios)} cases '
          f'and {len(offsets)} instructions on original and two C placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
