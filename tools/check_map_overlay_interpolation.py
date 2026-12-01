"""Check overhead-map sprite interpolation across all five phase modes."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP

START, END = 0x32c3b, 0x32d05
PREVIOUS_POSITIONS, VIEW_WEIGHT = DS + 0x20a2c, DS + 0x770bc
ITEM, PREVIOUS, CURRENT = 17, (-2108, 5709), (11550, -3120)
CASES = ((0, 21, 38061), (1, -17, 62779), (3, -6, 39703),
         (7, 25, 47191), (15, 113, 33717))
MUTATIONS = ((0x32cc6, 0x8d, 0x4d, 2), (0x32c8a, 2, 3, 2))


def check(memory, case):
    mode, phase, base = case
    shift = mode.bit_length()
    weight = (base >> shift) + ((phase & mode) << (16 - shift))
    expected = tuple(old + ((new - old) * weight >> 16)
                     for old, new in zip(PREVIOUS, CURRENT))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(VIEW_WEIGHT, pack("<i", base))
    cpu.mem_write(PREVIOUS_POSITIONS + 12 * ITEM, pack("<ii", *PREVIOUS))
    cpu.mem_write(STACK + 0x28, pack("<I", ITEM))
    cpu.mem_write(STACK + 0x78, pack("<ii", *CURRENT))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, phase & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ECX, mode)
    cpu.emu_start(START, END, count=96)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    return (unpack("<ii", cpu.mem_read(STACK + 0x78, 8)) == expected
            and unpack("<i", cpu.mem_read(STACK + 0x98, 4)) == (weight,))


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
        altered = memory[:address] + bytes([new]) + memory[address + 1:]
        assert not check(altered, CASES[index]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} sprite interpolation cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
