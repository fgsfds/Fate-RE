"""Check hitscan wall facing, hit publication and portal queueing."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ENTRY, EXIT, RINTERSECT, SLOPES = 0x5154a, 0x5175d, 0x5272c, 0x5e07a
FRAME, OUTPUTS = STACK - 0x8c, 0x3e0000
SECTORS, WALLS, LIST = (DS + off for off in (0x27c3a0, 0x2310a0, 0x195f50))
SECTOR, WALL, NEXT = 9, 31, 34
ORIGIN, RAY = (0, 0, 725), (70, -13, 65)
HIT, BEST, NEARER = (12, 8, 830), (800, -850), (3, -4)
PORTAL, CEILING, FLOOR = 21, 830, 1000

# Reverse edge, intersection result, best hit, neighbor, wall flags, hit Z, queue.
CASES = (
    (True, True, BEST, -1, 0, 830, (SECTOR,)),
    (False, False, BEST, -1, 0, 830, (SECTOR,)),
    (False, True, NEARER, -1, 0, 830, (SECTOR,)),
    (False, True, BEST, -1, 0, 830, (SECTOR,)),
    (False, True, BEST, PORTAL, 0x40, 830, (SECTOR,)),
    (False, True, BEST, PORTAL, 0, 830, (SECTOR,)),
    (False, True, BEST, PORTAL, 0, 890, (SECTOR, PORTAL)),
    (False, True, BEST, PORTAL, 0, 890, (SECTOR,)),
)
MUTATIONS = (
    (0x5156b, 4, 3), (0x515d2, 0x8d, 0), (0x5168a, 0x20, 4),
    (0x516bb, 0xac, 3), (0x51702, 0x7c, 5), (0x5172d, 0x4b, 7),
)


def check(memory, reverse, intersected, best, neighbor, flags, z, queue):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xb4)
    sector = SECTORS + 40 * SECTOR
    for offset, value in ((0, ORIGIN[2]), (4, ORIGIN[1]), (8, ORIGIN[0]),
                          (0x40, sector), (0x74, SECTOR), (0x78, len(queue)),
                          (0x90, RAY[0]), (0x94, RAY[1]), (0x98, RAY[2])):
        pack_into("<i", frame, offset, value)
    for i in range(6):
        pack_into("<I", frame, 0x9c + i * 4, OUTPUTS + i * 4)
    before = (-1, -1, 44, *best, -77)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(OUTPUTS, pack("<6i", *before))
    cpu.mem_write(sector, pack("<2h", WALL, 1))
    a, b = ((12, -4), (12, 8))
    if reverse:
        a, b = b, a
    cpu.mem_write(WALLS + 32 * WALL, pack("<2ihhhh", *a, NEXT, -1, neighbor, flags))
    cpu.mem_write(WALLS + 32 * NEXT, pack("<2i", *b))
    cpu.mem_write(LIST, pack("<" + "h" * len(queue), *queue))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []
    hit = (*HIT[:2], z)

    def register_args(emu):
        return tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))

    def finish(emu, stack, return_address, size, result):
        emu.reg_write(UC_X86_REG_ESP, stack + size + 4)
        emu.reg_write(UC_X86_REG_EIP, return_address)
        emu.reg_write(UC_X86_REG_EAX, result)

    def ray_segment(emu, _address, _size, _data):
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, vy, vz, ax, ay, bx, by, xp, yp, zp = unpack("<I6i3I", emu.mem_read(stack, 40))
        assert register_args(emu) == (*ORIGIN, RAY[0])
        assert (vy, vz, ax, ay, bx, by) == (*RAY[1:], *a, *b)
        assert (xp, yp, zp) == (FRAME + 0x30, FRAME + 0x2c, FRAME + 0x28)
        for address, value in zip((xp, yp, zp), hit):
            emu.mem_write(address, pack("<i", value))
        calls.append("intersection")
        finish(emu, stack, ret, 36, int(intersected))

    def slopes(emu, _address, _size, _data):
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, fp = unpack("<2I", emu.mem_read(stack, 8))
        assert register_args(emu) == (neighbor, hit[0], hit[1], FRAME + 0x24)
        assert fp == FRAME + 0x20
        emu.mem_write(FRAME + 0x24, pack("<i", CEILING))
        emu.mem_write(fp, pack("<i", FLOOR))
        calls.append("slopes")
        finish(emu, stack, ret, 4, 0)

    for address, hook in ((RINTERSECT, ray_segment), (SLOPES, slopes)):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(ENTRY, EXIT, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == EXIT and cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<I", cpu.mem_read(FRAME + 0x64, 4)) == (WALL + 1,)
    assert unpack("<I", cpu.mem_read(FRAME + 0x58, 4)) == (WALLS + 32 * (WALL + 1),)
    reaches_wall = not reverse and intersected and sum(abs(v) for v in hit[:2]) < sum(abs(v) for v in best)
    portal = reaches_wall and neighbor >= 0 and not flags & 0x40
    occluded = reaches_wall and (not portal or not CEILING < z < FLOOR)
    expected = (SECTOR, WALL, -1, *hit) if occluded else before
    assert unpack("<h2xh2xh2x3i", cpu.mem_read(OUTPUTS, 24)) == expected
    expect_queue = (*queue, neighbor) if portal and not occluded and neighbor not in queue else queue
    assert unpack("<I", cpu.mem_read(FRAME + 0x78, 4)) == (len(expect_queue),)
    assert unpack("<" + "h" * len(expect_queue), cpu.mem_read(LIST, len(expect_queue) * 2)) == expect_queue
    assert calls == ([] if reverse else ["intersection", "slopes"] if portal else ["intersection"])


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
