"""Check hitscan floor slope setup and the prepared projection inputs."""

import argparse
import json
from pathlib import Path
from struct import calcsize, pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, RETURN = 0x50f15, 0x3fff00
FLAT, SHORT_EDGE, SCALED, ZERO_DENOM = 0x5142d, 0x51fa4, 0x513aa, 0x5149c
FRAME, OUTPUTS = STACK - 0x8c, 0x3e0000
SECTORS, WALLS, LIST, ROOT_TABLE = (
    DS + offset for offset in (0x27c3a0, 0x2310a0, 0x195f50, 0x1dfa60)
)
SENTINEL = 0x12345678
RAY = (41, -29, 12)
START = (100, 200, 300)
FLOOR_Z = 1872
FIRST, NEXT = 29, 31

# Sector, floor flags, signed slope, edge displacement, and seeded square-root word.
CASES = (
    (-1, 0, 0, (5, 12), 3072),
    (3, 32, 0, (5, 12), 3072),
    (7, 2, 350, (5, 12), 3072),
    (9, 0x102, -301, (-64, 32), 2048),
    (11, 2, 120, (3, 4), 1019),
    (13, 2, -47, (50000, 0), 16),
    (15, 2, 0, (5, 12), 3072, (41, -29, 0)),
)
MUTATIONS = (
    (0x51279, 4, 2),
    (0x512b0, 1, 2),
    (0x5131a, 14, 3),
    (0x51386, 7, 2),
    (0x513a1, 0xdf, 2),
    (0x51373, 0x85, 6),
)


def signed_dword(value):
    return ((value + (1 << 31)) & 0xffffffff) - (1 << 31)


def check(memory, index, flags, slope, edge, root_word, ray=RAY):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)

    def write(address, fmt, *values):
        cpu.mem_write(address, pack(fmt, *values))

    def read(address, fmt):
        return unpack(fmt, cpu.mem_read(address, calcsize(fmt)))[0]

    def local(offset, fmt="<I"):
        return read(FRAME + offset, fmt)

    destinations = tuple(OUTPUTS + i * 4 for i in range(6))
    write(OUTPUTS, "<6I", *(SENTINEL,) * 6)
    write(STACK, "<I3i6I", RETURN, *ray, *destinations)
    write(LIST, "<h", -9)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 100)
    cpu.reg_write(UC_X86_REG_EDX, 200)
    cpu.reg_write(UC_X86_REG_EBX, 300)
    cpu.reg_write(UC_X86_REG_ECX, 0x13570000 | (index & 0xffff))

    sqrt_length = 0
    if index >= 0:
        sector_address = SECTORS + 40 * index
        write(sector_address, "<h", FIRST)
        write(sector_address + 8, "<i", FLOOR_Z)
        write(sector_address + 0xc, "<H", 0)
        write(sector_address + 0xe, "<H", flags)
        write(sector_address + 0x1a, "<h", slope)
        dx, dy = edge
        write(WALLS + FIRST * 32, "<2ih", -15, 25, NEXT)
        write(WALLS + NEXT * 32, "<2i", -15 + dx, 25 + dy)
        squared = signed_dword(dx * dx + dy * dy)
        magnitude = abs(squared)
        bit = magnitude.bit_length() - 1
        shift = (bit - 9) & ~1 if bit >= 11 else 0
        write(ROOT_TABLE + 2 * (magnitude >> shift), "<H", root_word)
        sqrt_length = (root_word << (shift // 2)) >> 10

    def stop(emu, _addr, _size, _data):
        emu.emu_stop()

    for address in (FLAT, SHORT_EDGE, SCALED, ZERO_DENOM):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)

    cpu.emu_start(ENTRY, RETURN, count=200)
    ending = RETURN if index < 0 else FLAT if not flags & 2 else SCALED if sqrt_length else SHORT_EDGE
    if ending == SCALED:
        dividend = slope * (1 << 15)
        scale = (abs(dividend) // sqrt_length) * (-1 if dividend < 0 else 1)
        scaled = tuple(signed_dword(v * scale) for v in edge)
        vx, vy, vz = ray
        denominator = (vz << 8) - ((scaled[0] * vy + signed_dword(-scaled[1]) * vx) >> 15)
        ending = SCALED if denominator else ZERO_DENOM
    assert cpu.reg_read(UC_X86_REG_EIP) == ending, "wrong floor continuation"
    assert read(OUTPUTS, "<I") == ((SENTINEL & 0xffff0000) | 0xffff)
    assert tuple(read(address, "<I") for address in (destinations[1], destinations[2], destinations[5])) == (
        SENTINEL, SENTINEL, SENTINEL
    )
    if index < 0:
        assert cpu.reg_read(UC_X86_REG_EAX) == 0xffffffff
        assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 0x28
        assert read(LIST, "<h") == -9
        assert tuple(read(address, "<I") for address in destinations[3:5]) == (SENTINEL, SENTINEL)
        return

    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert tuple(read(address, "<I") for address in destinations[3:5]) == (0x1fffffff, 0x1fffffff)
    assert (read(LIST, "<h"), local(0x74, "<h"), local(0x78), local(0x7c)) == (index, index, 1, 0)
    assert local(0x40) == sector_address and local(0x6c) == 0x3fffffff
    if ending in (SHORT_EDGE, SCALED, ZERO_DENOM):
        assert local(0x58) == WALLS + FIRST * 32
        if ending == SHORT_EDGE:
            assert (local(0x54, "<i"), local(0x50, "<i")) == edge
            return
        assert (local(0x54, "<i"), local(0x50, "<i")) == scaled
        assert local(0x3c) == (denominator & 0xffffffff)
        if ending == ZERO_DENOM:
            return
        z_projection = (FLOOR_Z - START[2]) << 8
        assert local(0x34, "<i") == z_projection
        for register, value in (
            (UC_X86_REG_EAX, scaled[0]), (UC_X86_REG_EDX, -15),
            (UC_X86_REG_EBX, START[1] - 25), (UC_X86_REG_EDI, START[0] + 15),
            (UC_X86_REG_ECX, z_projection), (UC_X86_REG_ESI, -scaled[1]),
        ):
            assert cpu.reg_read(register) == (value & 0xffffffff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement, witness in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
