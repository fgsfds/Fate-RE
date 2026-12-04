"""Verify the floor sprite's four corners and first projected point."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, CONTINUE = 0x333f5, 0x3356e
CASES = (
    ((17841, -851), 316, (72, 53), (112, 73), (-12051, 9861), (-1730, 693),
     (61621, 43108, -21702, 61080)),
    ((3141, 5927), -3707, (91, 42), (15, 129), (12052, -9863), (-24301, 7181),
     (-42861, 34212, -8195, -43812)),
    ((-705, 638), 0, (15, 42), (2, 2), (0, 16384), (-705, 638), (4096, 8192, 16384, 32768)),
)
MUTATIONS = ((0x33402, 0x1c, 0x18), (0x33425, 0x29, 0x01))


def check(memory, case):
    (x0, anchor_y), y_offset, (width, height), (repeat_x, repeat_y), (sine, cosine), camera, basis = case
    y_basis0, y_basis1, x_basis0, x_basis1 = basis
    x_edge = width * repeat_x
    y_edge = height * repeat_y
    y0 = anchor_y + y_offset
    x1 = x0 - (sine * x_edge >> 16)
    y1 = y0 + (cosine * x_edge >> 16)
    offset_x, offset_y = cosine * y_edge >> 16, sine * y_edge >> 16
    dx, dy = x0 - camera[0], y0 - camera[1]
    display_x = (dx*x_basis1 - dy*x_basis0) >> 16
    display_y = (dy*y_basis1 + dx*y_basis0) >> 16
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, y_offset & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ECX, sine & 0xffffffff)
    for off, value in ((8, camera[1]), (12, camera[0]), (0x10, repeat_y), (0x14, repeat_x),
                       (0x18, height), (0x1c, width), (0x20, cosine), (0x7c, anchor_y), (0x9c, x0)):
        cpu.mem_write(STACK + off, pack("<i", value))
    cpu.mem_write(STACK + 0x80, pack("<4i", *basis))
    cpu.emu_start(ENTRY, CONTINUE, count=155)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    fields = ((0x90, y1), (0x94, x1), (0x9c, x0), (0xa0, y0),
              (0x4c, x1-offset_x), (0x50, x0-offset_x),
              (0x44, y1-offset_y), (0x54, y0-offset_y),
              (0x68, display_x), (0x60, display_y), (0xa8, y1-camera[1]))
    regs = (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EBP, UC_X86_REG_ESI)
    raw_expected = (x1-camera[0], x1-camera[0], camera[0], camera[1]-y1)
    return (all(unpack("<i", cpu.mem_read(STACK + off, 4))[0] == value for off, value in fields)
            and tuple(cpu.reg_read(reg) for reg in regs) == tuple(v & 0xffffffff for v in raw_expected))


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
    print(f"PASS: {len(CASES)} floor-corner cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
