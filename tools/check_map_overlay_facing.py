"""Check the face-sprite center and first-person arrow before viewport scaling."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

START, ARROW, SPRITE_OUTLINE = 0x32d31, 0x32e77, 0x32f92
PLAYER, ITEM = 2, 67
SPRITE, SINE = DS + 0x2040a0 + 44 * ITEM, DS + 0x2300a0
BASES = (58001, 19704, -28633, 72115)
CAMERA, WORLD = (-5130, 3988), (14880, -22109)
CASES = ((0, False, 573), (1, False, -229), (1, True, 1909))
MUTATIONS = ((0x32dc1, 2, 3, 1), (0x32e5b, 5, 4, 2))


def check(memory, case):
    mode, listener_sprite, angle = case
    sine, cosine, zoom = -12033, 8837, 320
    y0, y1, x0, x1 = BASES
    dx, dy = (coordinate - origin for coordinate, origin in zip(WORLD, CAMERA))
    expected_x = (dx*x1 - dy*x0) >> 16
    expected_y = (dy*y1 + dx*y0) >> 16
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(SPRITE + 0x1c, pack("<h", angle))
    cpu.mem_write(SINE + 2 * (angle & 2047), pack("<h", sine))
    cpu.mem_write(SINE + 2 * ((angle + 512) & 2047), pack("<h", cosine))
    cpu.mem_write(DS + 0x3cfa, pack("<h", PLAYER))
    cpu.mem_write(DS + 0x62f1c + PLAYER, bytes([mode]))
    cpu.mem_write(DS + 0x62f2c + 2 * PLAYER, pack("<h", ITEM if listener_sprite else ITEM + 1))
    for offset, value in ((4, zoom), (8, CAMERA[1]), (12, CAMERA[0]), (0x28, ITEM),
                          (0x78, WORLD[0]), (0x7c, WORLD[1])):
        cpu.mem_write(STACK + offset, pack("<i", value))
    cpu.mem_write(STACK + 0x80, pack("<4i", *BASES))
    stop = ARROW if mode == 1 else SPRITE_OUTLINE
    cpu.emu_start(START, stop, count=150)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    if unpack("<ii", cpu.mem_read(STACK + 0x9c, 8)) != (expected_x, expected_y):
        return False
    if mode == 1:
        s, c = sine >> 7, cosine >> 7
        arrow_x = 0 if listener_sprite else (c*x1 - s*x0) >> 16
        arrow_y = -(zoom << 5) if listener_sprite else (s*x1 + c*x0) >> 16
        return unpack("<ii", cpu.mem_read(STACK + 0x90, 8)) == (arrow_y, arrow_x)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), case
    for address, old, new, index in MUTATIONS:
        assert memory[address] == old
        changed = memory[:address] + bytes([new]) + memory[address + 1:]
        assert not check(changed, CASES[index]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} facing-sprite cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
