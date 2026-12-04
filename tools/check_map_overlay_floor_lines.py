"""Verify the remaining three floor-sprite corner projections."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EBP,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ENTRY, CONTINUE = 0x3356e, 0x3368b
CASES = (
    (((19203, -302), (-11388, 15527), (-4694, 9188)), (47, 631), (34521, 64632, -91303, 72551)),
    (((-5134, 44), (399, -18461), (63219, -11205)), (-19034, 12865), (-44879, 78029, 51512, -30019)),
    (((-705, 638), (-705, 638), (-705, 638)), (-705, 638), (4096, 8192, 16384, 32768)),
)
MUTATIONS = ((0x335a2, 0x4c, 0x50), (0x335cd, 0x44, 0x54))


def check(memory, case):
    (second, third, fourth), (camera_x, camera_y), basis = case
    y0, y1, x0, x1 = basis

    def project(point):
        dx, dy = point[0] - camera_x, point[1] - camera_y
        return (dx*x1 - dy*x0) >> 16, (dy*y1 + dx*y0) >> 16

    p1, p2, p3 = (project(point) for point in (second, third, fourth))
    dx, dy = second[0] - camera_x, second[1] - camera_y
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for register, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, dx), (UC_X86_REG_ECX, dx),
                            (UC_X86_REG_ESI, -dy), (UC_X86_REG_EBX, x1), (UC_X86_REG_EDI, x0)):
        cpu.reg_write(register, value & 0xffffffff)
    for offset, value in ((8, camera_y), (0xc, camera_x), (0x44, third[1]), (0x4c, third[0]),
                          (0x50, fourth[0]), (0x54, fourth[1]), (0xa8, dy)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    cpu.mem_write(STACK + 0x80, pack("<4i", *basis))
    cpu.emu_start(ENTRY, CONTINUE, count=135)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    fields = ((0x70, p1[0]), (0x94, p1[0]), (0x90, p1[1]),
              (0x5c, p2[0]), (0x6c, p2[1]), (0x64, p3[0]))
    return (all(unpack("<i", cpu.mem_read(STACK + off, 4))[0] == v for off, v in fields)
            and cpu.reg_read(UC_X86_REG_EBP) == p1[1] & 0xffffffff
            and cpu.reg_read(UC_X86_REG_EAX) == p3[1] & 0xffffffff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), case
    for address, old, new in MUTATIONS:
        assert memory[address] == old
        changed = memory[:address] + bytes([new]) + memory[address+1:]
        assert not check(changed, CASES[0]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} remaining-corner cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
