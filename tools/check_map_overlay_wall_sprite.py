"""Check the overhead-map wall sprite's offset, angle and tile-width setup."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ENTRY, CONTINUE = 0x3307e, 0x33148
SPRITE, TILE = DS + 0x2040a0 + 44 * 44, 78
POS = (15128, -882)
BASIS = 42889
CASES = ((0x8004, 116, -27, 213, -47, -10998, 16289, 83),
         (0x8000, -106, 19, 47, 1977, 12900, -8133, 96),
         (0, 0, 0, 1, 0, 0, -16384, 43))
MUTATIONS = ((0x330b8, 4, 0x10), (0x3311c, 0x20, 0x22))


def check(memory, case):
    flags, tile_offset, sprite_offset, repeat, angle, sine, sine_perpendicular, width = case
    x_offset = tile_offset + sprite_offset
    if flags & 4:
        x_offset = -x_offset
    side = width // 2 + x_offset
    sx, sy = sine * repeat, sine_perpendicular * repeat
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.mem_write(SPRITE + 0xc, pack("<Hh", flags, TILE))
    cpu.mem_write(SPRITE + 0x14, bytes([repeat]))
    cpu.mem_write(SPRITE + 0x16, pack("<b", sprite_offset))
    cpu.mem_write(SPRITE + 0x1c, pack("<h", angle))
    cpu.mem_write(DS + 0x1ed3a0 + 4 * TILE, pack("<I", 0xc7010002 | ((tile_offset & 255) << 8)))
    cpu.mem_write(DS + 0x1f2020 + 2 * TILE, pack("<h", width))
    cpu.mem_write(DS + 0x2300a0 + 2 * (angle & 2047), pack("<h", sine))
    cpu.mem_write(DS + 0x2300a0 + 2 * ((angle + 0x600) & 2047), pack("<h", sine_perpendicular))
    cpu.mem_write(STACK + 0x78, pack("<ii", *POS))
    cpu.mem_write(STACK + 0x88, pack("<i", BASIS))
    cpu.emu_start(ENTRY, CONTINUE, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
            UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
    want = (sx, side, sx, side, sy, BASIS, POS[0])
    fields = ((0x24, sy), (0x98, width), (0x9c, POS[0]), (0xa0, POS[1]), (0xa4, side))
    return (tuple(cpu.reg_read(reg) for reg in regs) == tuple(v & 0xffffffff for v in want)
            and all(unpack("<i", cpu.mem_read(STACK + off, 4))[0] == v for off, v in fields))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), case
    for addr, old, new in MUTATIONS:
        assert memory[addr] == old
        altered = memory[:addr] + bytes([new]) + memory[addr+1:]
        assert not check(altered, CASES[0]), f"accepted mutation at {addr:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} wall-sprite cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
