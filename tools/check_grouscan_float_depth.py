"""Replay sloped-plane depth conversion and the interleaved reciprocal bit steps."""

import argparse
import json
from pathlib import Path
from struct import pack

from check_start_hook import DS, image
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
    UC_X86_REG_FPCW, UC_X86_REG_FPSW,
)

DEPTH = DS + 0x286b20
CASES = (
    (0x5f5df, 12, -16777219, 0x80000001),
    (0x5fc1a, 16, 2147483647, 0x80000001),
    (0x5fc9b, 16, -2147483648, 0x7fffffff),
    (0x5fd9a, 16, 0, 0xffffffff),
    (0x5fe00, 16, 16777217, 1),
)
INTEGER_FLAGS = 0x8d5  # OF, SF, ZF, AF, PF, CF


def check(memory, start, size, depth, bit):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(DEPTH, pack("<i", depth))
    cpu.reg_write(UC_X86_REG_FPCW, 0x037f)
    cpu.reg_write(UC_X86_REG_FPSW, 0x1800)
    cpu.reg_write(UC_X86_REG_EAX, bit)
    cpu.reg_write(UC_X86_REG_EBX, 0x95acc794)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0x893)
    end = start + size
    cpu.emu_start(start, end, count=10)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_FPSW) & 0x3800 == 0x1800
    if size == 12:
        assert cpu.reg_read(UC_X86_REG_EAX) == bit
        assert cpu.reg_read(UC_X86_REG_EBX) == 0x95acc794
        assert cpu.reg_read(UC_X86_REG_EFLAGS) & INTEGER_FLAGS == 0x891
    else:
        carry = bit >> 31
        assert cpu.reg_read(UC_X86_REG_EAX) == (bit * 2) & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_EBX) == (-carry) & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_EFLAGS) & INTEGER_FLAGS == (0x95 if carry else 0x44)
    return cpu.mem_read(DEPTH, 4) == pack("<f", depth)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, *case), f"slope depth conversion failed at {case[0]:#x}"
    # Change FILD's data address to the next dword, leaving the FP stack balanced.
    altered = bytearray(memory)
    for index in (0, 4):
        address = CASES[index][0] + 2
        assert altered[address] == DEPTH & 0xff
        altered[address] += 4
        assert not check(bytes(altered), *CASES[index]), "accepted wrong depth source"
        altered[address] -= 4
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": 2}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} slope depth conversion cases and 2 mutation controls")


if __name__ == "__main__":
    main()
