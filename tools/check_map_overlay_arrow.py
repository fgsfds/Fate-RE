"""Check the two face-sprite arrow edges sent to the line rasterizer."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, DRAW_LINE, END = 0x32e8a, 0x5446b, 0x32f53
WIDTH, HEIGHT, ASPECT = DS + 0x287e90, DS + 0x287e8c, DS + 0x287e7c
CASES = ((41, -208, 173, -112, 320, 200, 55987, 0x98),
         (-510, 93, -141, 133, 640, 480, 89932, 0x0c),
         (0, 0, 0, 0, 1024, 768, 65536, 0xff))
MUTATIONS = ((0x32eae, 11, 10), (0x32f43, 0x90, 0x94))


def check(memory, case):
    x, y, dx, dy, width, height, aspect, color = case
    sx, sy = dx * aspect >> 16, dy * aspect >> 16
    cx, cy = x + (width << 11), y + (height << 11)
    point = (cx + dx, cy + sy)
    expected = [(cx - dx, cy - sy, *point, color, 0x32f10),
                (cx - dy, cy + sx, *point, color, END)]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(WIDTH, pack("<I", width))
    cpu.mem_write(HEIGHT, pack("<I", height))
    cpu.mem_write(ASPECT, pack("<I", aspect))
    cpu.reg_write(UC_X86_REG_EAX, sx & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    for offset, value in ((0x90, dy), (0x94, dx), (0x9c, x), (0xa0, y)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    cpu.mem_write(STACK + 0xac, bytes([color]))
    calls = []

    def record(emu, _, __, ___):
        regs = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        sp = emu.reg_read(UC_X86_REG_ESP)
        assert sp == STACK - 8
        ip, shade = unpack("<II", emu.mem_read(sp, 8))
        calls.append(tuple(emu.reg_read(reg) for reg in regs) + (shade, ip))
        emu.reg_write(UC_X86_REG_EIP, ip)
        emu.reg_write(UC_X86_REG_ESP, sp + 8)

    cpu.hook_add(UC_HOOK_CODE, record, begin=DRAW_LINE, end=DRAW_LINE)
    cpu.emu_start(START, END, count=150)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    return calls == [tuple(value & 0xffffffff for value in call) for call in expected]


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
    print(f"PASS: {len(CASES)} arrow edge cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
