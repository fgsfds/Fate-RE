"""Verify all four projected floor edges and the shared drawline ABI."""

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

ENTRY, RASTER, END = 0x3368b, 0x5446b, 0x33752
RETURNS = (0x336c9, 0x336fb, 0x33727, END)
CASES = (
    (((-2516, 4535), (459, 2104), (1102, 4104), (-5421, -51)), (320, 200), 0x95),
    (((-189, -280), (-5512, -17313), (341, 1193), (3367, 3182)), (640, 480), 0xff),
    (((-5, 8), (-5, 8), (-5, 8), (-5, 8)), (1024, 768), 0x0c),
)
MUTATIONS = ((0x336a0, 11, 10), (0x3373e, 0x68, 0x6c))


def check(memory, case):
    points, (width, height), color = case
    view_x, view_y = width << 11, height << 11
    centered = tuple((x+view_x, y+view_y) for x, y in points)
    expected = [(*point, *centered[(i+1) % 4], color, RETURNS[i])
                for i, point in enumerate(centered)]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(DS + 0x287e90, pack("<I", width))
    cpu.mem_write(DS + 0x287e8c, pack("<I", height))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, points[1][1] & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EAX, points[3][1] & 0xffffffff)
    for off, value in ((0x60, points[0][1]), (0x68, points[0][0]),
                       (0x70, points[1][0]), (0x5c, points[2][0]),
                       (0x6c, points[2][1]), (0x64, points[3][0])):
        cpu.mem_write(STACK + off, pack("<i", value))
    cpu.mem_write(STACK + 0xac, bytes([color]))
    calls = []

    def draw(emu, _, __, ___):
        regs = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        sp = emu.reg_read(UC_X86_REG_ESP)
        assert sp == STACK - 8
        ip, tone = unpack("<II", emu.mem_read(sp, 8))
        calls.append(tuple(emu.reg_read(reg) for reg in regs) + (tone, ip))
        emu.reg_write(UC_X86_REG_EIP, ip)
        emu.reg_write(UC_X86_REG_ESP, sp + 8)

    cpu.hook_add(UC_HOOK_CODE, draw, begin=RASTER, end=RASTER)
    cpu.emu_start(ENTRY, END, count=145)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    return calls == [tuple(v & 0xffffffff for v in call) for call in expected]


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
    print(f"PASS: {len(CASES)} floor-outline cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
