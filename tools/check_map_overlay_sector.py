"""Check wall-range setup for overhead-map sector traversal."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ENTRY, CONTINUE = 0x3282a, 0x32b3f
SECTORS, WALLS = DS + 0x27c3a0, DS + 0x2310a0
CASES = ((0, 0, 0, -18272, 3827),
         (19, 71, 13, -85121, 197201),
         (309, -3, -5, -0x7fffffff, 0x7fffffff))
MUTATIONS = ((0x32832, 0xbf, 0xb7, 2), (0x3283d, 0xa2, 0xa0, 1))


def check(memory, case):
    index, first, count, ceiling, floor = case
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(SECTORS + 40 * index, pack("<hhii", first, count, ceiling, floor))
    cpu.reg_write(UC_X86_REG_EBX, index)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.emu_start(ENTRY, CONTINUE, count=25)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    registers = {
        UC_X86_REG_EAX: floor, UC_X86_REG_EBX: ceiling, UC_X86_REG_ECX: first + count,
        UC_X86_REG_EDX: first * 32, UC_X86_REG_EBP: WALLS + first * 32,
    }
    fields = {0x28: first, 0x38: ceiling, 0x3c: floor, 0x58: first + count}
    return (all(cpu.reg_read(reg) == value & 0xffffffff for reg, value in registers.items())
            and all(unpack("<i", cpu.mem_read(STACK + offset, 4))[0] == value
                    for offset, value in fields.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), f"incorrect sector selection for {case}"
    for address, old, new, index in MUTATIONS:
        assert memory[address] == old
        changed = memory[:address] + bytes([new]) + memory[address + 1:]
        assert not check(changed, CASES[index]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} overhead-map sector cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
