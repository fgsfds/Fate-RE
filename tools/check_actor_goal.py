"""Check route reset, destination selection and movement call arguments."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as reg

from actor_goal import placements
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

STACK, SECTOR, MOVE = 0x3ff000, 0x542c4, 0x196b2
# The continuation is the original scan path. Direct goals use two stack layouts.
PATHS = (
    (0x16bc5, 0x16c6f, 0), (0x17239, 0x172ea, 1),
    (0x17884, 0x17935, 2), (0x17ea9, 0x17f5a, 2),
    (0x184ec, 0x1859d, 1), (0x18b54, 0x18bfe, 0),
    (0x191a9, 0x19253, 0),
)


def exercise(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0, bytes(memory))
    cpu.mem_write(SECTOR, b'\xc3')
    cpu.mem_write(MOVE, b'\xc2\x08\x00')
    ax, dx, bx, sp = reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ESP
    read, write = cpu.reg_read, cpu.reg_write
    calls = []

    def record(machine, address, size, data):
        args = (read(ax), read(dx), read(bx))
        if address == SECTOR:
            calls.append(args)
            cpu.mem_write(read(bx), pack('<h', sector))
        else:
            calls.append(args + unpack('<II', cpu.mem_read(read(sp) + 4, 8)))
            cpu.mem_write(kind_ptr, bytes([after]))

    for fn in (SECTOR, MOVE):
        cpu.hook_add(UC_HOOK_CODE, record, begin=fn, end=fn)
    for i, (start, stop, layout) in enumerate(PATHS):
        actor, sprite = 13 + i, 42 + i
        tile_ptr = DS + 0x2040ae + sprite * 44
        route = DS + 0x78a40 + actor * 4
        sector_ptr = DS + 0x7d2e4 + actor * 2
        kind_ptr = DS + 0x7f0a0 + actor
        x, y = 0x80000001 + i, 0x7fffffff - i
        args = (0xabcdef01, 0x12345678) if layout else (0, 0)
        for kind, sector, reset, after in (
                (0, 5, False, 0), (1, -1, True, 0), (4, 6, False, 4),
                (2, 0, True, 0), (0, 4, True, 2), (255, -2, False, 255)):
            cpu.mem_write(kind_ptr, bytes([kind]))
            cpu.mem_write(sector_ptr, pack('<h', 19))
            cpu.mem_write(route, pack('<HH', 3, 7))
            cpu.mem_write(DS + 0x229d + 7 * 8, pack('<II', 0xffffffff if reset else x, y))
            cpu.mem_write(DS + 0x229d + 3 * 8, pack('<II', x, y))
            cpu.mem_write(DS + 0x729fc + actor * 16, pack('<IIII', x, y, *args))
            frame = pack('<III', 0xdead0000 | actor, 0xcafe0000 | sprite, 0x33333333)
            cpu.mem_write(STACK, frame)
            cpu.mem_write(tile_ptr, b'\x00\x00')
            for dest in (0x799e8, 0x7a1bc):
                cpu.mem_write(DS + dest + actor * 4, bytes(4))
            write(sp, STACK)
            write(reg.UC_X86_REG_EDI, 0xbeef0000 | sprite)
            write(reg.UC_X86_REG_EBP, 0xabab)
            write(ax, 65534)
            write(dx, (0xab00 | kind) if layout else 65534)
            calls.clear()
            cpu.emu_start(start, stop, count=100)
            assert read(sp) == STACK and read(reg.UC_X86_REG_EIP) == stop
            expected = [(x, y, sector_ptr)]
            index = 3 if reset and not layout else 7
            if sector != -1 and kind != 4:
                expected.append((actor, x, y, *args))
                if not layout and not after:
                    index += 1
            assert calls == expected, (hex(start), calls, expected)
            assert cpu.mem_read(route, 4) == pack('<HH', 3, index)
            tile = 65534 if layout and not kind else 3
            assert cpu.mem_read(tile_ptr, 2) == pack('<H', tile)
            if layout:
                frame = frame[:4] + pack('<II', *(args if layout == 1 else args[::-1]))
            assert cpu.mem_read(STACK, 12) == frame

def check(exe, build):
    original = image(exe)
    restored = bytearray(original)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}
    total = sites = 0
    for symbol, address, size, path, _ in placements():
        unit = f"agoal{path}"
        blob = (build / (unit + '.obj')).read_bytes()
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert len(code) == size and code == exe[start:start + size]
        verify_leaf_relocations(code, refs, pointers, address)
        live, _ = bind_leaf_details(blob, symbol, loaded, address=address, functions=FUNCTION_ADDRESSES)
        restored[address:address + size] = live
        total += size
        sites += len(refs)
    assert (total, sites) == (1202, 108) and restored == original
    exercise(original)
    exercise(restored)
    print('PASS: 1202 exact bytes, 108 LE sites, 42 original and restored actor movement cases')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
