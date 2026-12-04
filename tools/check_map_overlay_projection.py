"""Check overhead-map projection and the line-call register and stack ABI."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, DRAW_LINE, CONTINUE = 0x329f1, 0x5446b, 0x32b33
WALLS = DS + 0x2310a0
WIDTH, HEIGHT = DS + 0x287e90, DS + 0x287e8c
CASES = (
    ((3920, 1800), (-1200, 451), (500, -1000), (83820, 41961, -20713, 129004), (320, 200), 0x98),
    ((-31177, -9000), (80, 701), (-1700, 3000), (-98301, 9922, 16277, -50906), (640, 480), 0x0c),
    ((41, -93), (41, -93), (41, -93), (4137, 2100, 32711, 65255), (1024, 768), 0xff),
)
MUTATIONS = ((0x32a3c, 0xb, 0xa), (0x32b14, 0xac, 0xa4))


def check(memory, case):
    first, second, (camera_x, camera_y), basis, (width, height), color = case
    y0, y1, x0, x1 = basis

    def project(point):
        dx, dy = point[0] - camera_x, point[1] - camera_y
        x = ((dx*x1 - dy*x0) >> 16) + (width << 11)
        y = ((dy*y1 + dx*y0) >> 16) + (height << 11)
        return x, y

    p1x, p1y = project(first)
    p2x, p2y = project(second)
    expected = (p1x, p1y, p2x, p2y, color, CONTINUE)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    wall = WALLS + 32 * 12
    cpu.mem_write(wall, pack("<iih", *first, 89))
    cpu.mem_write(WALLS + 32 * 89, pack("<ii", *second))
    cpu.mem_write(WIDTH, pack("<I", width))
    cpu.mem_write(HEIGHT, pack("<I", height))
    cpu.mem_write(STACK + 8, pack("<ii", camera_y, camera_x))
    cpu.mem_write(STACK + 0x80, pack("<iiii", *basis))
    cpu.mem_write(STACK + 0xac, bytes([color]))
    cpu.reg_write(UC_X86_REG_EBP, wall)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    calls = []

    def record(emu, _, __, ___):
        registers = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        sp = emu.reg_read(UC_X86_REG_ESP)
        assert sp == STACK - 8
        address, shade = unpack("<II", emu.mem_read(sp, 8))
        calls.append(tuple(emu.reg_read(reg) for reg in registers) + (shade, address))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, address)

    cpu.hook_add(UC_HOOK_CODE, record, begin=DRAW_LINE, end=DRAW_LINE)
    cpu.emu_start(START, CONTINUE, count=180)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    fields = ((0x90, p2y), (0x94, p2x), (0x9c, p1x), (0xa0, p1y))
    return (calls == [tuple(value & 0xffffffff for value in expected)]
            and all(cpu.mem_read(STACK + offset, 4) == pack("<i", value)
                    for offset, value in fields))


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
        altered = memory[:address] + bytes([new]) + memory[address + 1:]
        assert not check(altered, CASES[0]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} wall projection cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
