"""Exercise actor sight paths including their retained EBP scratch operations."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as reg

from actor_visibility import placements
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

STACK, SIGHT, ANGLE, ABS = 0x3ff000, 0x50d33, 0x4c94c, 0x6032c
MASK = 0xffffffff
# Original entry and continuation addresses paired by actor profile.
PROFILES = (
    (0x16b0c, 0x16b6e, 0x16c6f, 0x16cda, 3),
    (0x1717f, 0x171e2, 0x172ea, 0x1735b, 4),
    (0x177ca, 0x1782d, 0x17935, 0x179c6, 5),
    (0x17def, 0x17e52, 0x17f5a, 0x17feb, 5),
    (0x18432, 0x18495, 0x1859d, 0x1860e, 4),
    (0x18a9b, 0x18afd, 0x18bfe, 0x18c69, 3),
    (0x190f0, 0x19152, 0x19253, 0x192be, 6),
)


def exercise(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0, bytes(memory))
    cpu.mem_write(SIGHT, b'\xc2\x10\x00')
    cpu.mem_write(ANGLE, b'\xc3')
    read = cpu.reg_read
    write = cpu.reg_write
    ax, dx, bx, cx = reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX
    calls = []

    def record(machine, address, size, data):
        if address == SIGHT:
            source = tuple(read(r) for r in (ax, dx, bx, cx))
            target = unpack('<4I', cpu.mem_read(read(reg.UC_X86_REG_ESP) + 4, 16))
            calls.append((source, target))
            write(ax, visible)
        else:
            calls.append((read(ax), read(dx)))
            write(ax, 0xdead0000 | heading)

    for fn in (SIGHT, ANGLE):
        cpu.hook_add(UC_HOOK_CODE, record, begin=fn, end=fn)
    for num, (active, resume, scan, cone, mode) in enumerate(PROFILES):
        actor, sprite = 7 + num, 31 + num
        stacked = mode in (3, 6)
        frame = pack('<III', 0xf00d0000 | actor, 0xbeef0000 | (sprite if stacked else sprite + 1), 27)
        di = 0xcafe0000 | (sprite + 2 if stacked else sprite)
        origin = DS + 0x2040a0 + sprite * 44
        sx, sy, sz = 0x7ffffffd + num, 0x80000008, 0xabcdefab
        px, py, pz = 0x80000014, 0x7ffffff7 - num, 0x00fedcba
        cpu.mem_write(origin, pack('<III', sx, sy, sz))
        cpu.mem_write(origin + 24, pack('<h', -5))
        for address, value in ((0x5ad9c, px), (0x5ad5c, py), (0x5ad1c, pz)):
            cpu.mem_write(DS + address, pack('<I', value))
        cpu.mem_write(DS + 0x5acfc, pack('<h', -3))
        timer = DS + 0x7f48a + actor
        for scanning in (False, True):
            start, stop = (scan, cone) if scanning else (active, resume)
            for visible, clock, initial, heading, facing in (
                    (0xabcd0001, 1, 8, 0, 2047), (0, 0, 13, 1024, 0),
                    (2, 1, 0, 1025, 0), (0xffff, -1, 30, 0, 1023),
                    (1, 0, 255, 42, 42), (0, 1, 1, 2047, 1)):
                cpu.mem_write(STACK, frame)
                cpu.mem_write(origin + 28, pack('<h', facing))
                cpu.mem_write(DS + 0x229b, pack('<h', clock))
                cpu.mem_write(timer - 1, bytes([0xa5, initial, 0x5a]))
                write(reg.UC_X86_REG_ESP, STACK)
                write(reg.UC_X86_REG_ESI, actor)
                write(reg.UC_X86_REG_EDI, di)
                calls.clear()
                cpu.emu_start(start, stop, count=70)
                expected = [((sx, sy, sz, MASK - 4), (px, py, pz, MASK - 2))]
                result = initial
                if scanning:
                    expected.append(((px - sx) & MASK, (py - sy) & MASK))
                    assert read(cx if mode == 5 else bx) == visible
                    if stacked:
                        assert read(reg.UC_X86_REG_AX) == heading and read(reg.UC_X86_REG_DX) == facing
                    elif mode == 4:
                        assert read(ax) == (heading - facing) & MASK
                    else:
                        delta = abs(heading - facing)
                        assert read(ax) == (2047 - delta if delta > 1024 else delta)
                else:
                    if visible & 0xffff == 1:
                        result = 30
                    elif clock:
                        result = (initial - 1) & 255
                    assert read(reg.UC_X86_REG_ESI) == actor
                assert calls == expected, (hex(start), calls, expected)
                assert read(reg.UC_X86_REG_EIP) == stop
                assert read(reg.UC_X86_REG_ESP) == STACK and cpu.mem_read(STACK, len(frame)) == frame
                assert cpu.mem_read(timer - 1, 3) == bytes([0xa5, result, 0x5a])


def check(exe, build):
    original = image(exe)
    restored = bytearray(original)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}
    total = sites = 0
    for symbol, address, size, path, _ in placements():
        unit = f"avis{path}"
        blob = (build / (unit + '.obj')).read_bytes()
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert len(code) == size and code == exe[start:start + size]
        verify_leaf_relocations(code, refs, pointers, address)
        live, _ = bind_leaf_details(blob, symbol, loaded, address=address, functions=FUNCTION_ADDRESSES)
        restored[address:address + size] = live
        total += size
        sites += len(refs)
    assert (total, sites) == (1453, 158) and restored == original
    exercise(original)
    exercise(restored)
    print('PASS: 1453 exact bytes, 158 LE sites, 84 original and restored actor visibility cases')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
