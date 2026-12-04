"""Check the floor-sprite mode, signed tile offsets and projected first corner."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

ENTRY, CONTINUE, SKIP = 0x332c0, 0x333e6, 0x33752
SPRITE, TILE = DS + 0x2040a0 + 44 * 28, 143
PLAYER = 3
CENTER_X = 13861
CASES = (
    (1, 4, (104, -114), (-21, 20), (127, 215), (83, 42), 817, -10998, 16301),
    (1, 8, (-98, 103), (19, -6), (215, 17), (72, 104), 1873, 11998, -7338),
    (1, 12, (-37, 53), (4, -12), (7, 211), (66, 45), 0, 0, 16384),
    (0, 0, (0, 0), (0, 0), (1, 1), (30, 45), 0, 0, 16384),
)
MUTATIONS = ((0x33318, 4, 16, 0), (0x33370, 0x20, 0x22, 1))


def check(memory, case):
    mode, flags, animation, local, repeat, dimensions, angle, sine, cosine = case
    x, y = (a + b for a, b in zip(animation, local))
    if flags & 4:
        x = -x
    if flags & 8:
        y = -y
    run_x, run_y = ((dimension // 2 + offset) * rate
                    for dimension, offset, rate in zip(dimensions, (x, y), repeat))
    expected = CENTER_X + ((sine * run_x + cosine * run_y) >> 16)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.mem_write(SPRITE + 0xc, pack("<Hh", flags, TILE))
    cpu.mem_write(SPRITE + 0x14, pack("<BBbb", *repeat, *local))
    cpu.mem_write(SPRITE + 0x1c, pack("<h", angle))
    cpu.mem_write(DS + 0x1ed3a0 + 4 * TILE,
                  pack("<I", 0xbf000005 | ((animation[0] & 255) << 8) | ((animation[1] & 255) << 16)))
    cpu.mem_write(DS + 0x1f2020 + 2 * TILE, pack("<h", dimensions[0]))
    cpu.mem_write(DS + 0x1f4020 + 2 * TILE, pack("<h", dimensions[1]))
    cpu.mem_write(DS + 0x2300a0 + 2 * angle, pack("<h", sine))
    cpu.mem_write(DS + 0x2300a0 + 2 * ((angle + 512) & 2047), pack("<h", cosine))
    cpu.mem_write(DS + 0x3cfa, pack("<h", PLAYER))
    cpu.mem_write(DS + 0x62f1c + PLAYER, bytes([mode]))
    cpu.mem_write(STACK + 0x78, pack("<i", CENTER_X))
    cpu.mem_write(STACK + 0x9c, pack("<i", -1))
    stop = CONTINUE if mode == 1 else SKIP
    cpu.emu_start(ENTRY, stop, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    fields = ((0x24, run_y), (0x9c, expected)) if mode == 1 else ((0x9c, -1),)
    return all(unpack("<i", cpu.mem_read(STACK + off, 4))[0] == value for off, value in fields)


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
        altered = memory[:address] + bytes([new]) + memory[address+1:]
        assert not check(altered, CASES[index]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} floor-sprite setup cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
