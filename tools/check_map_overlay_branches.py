"""Verify the branch destinations at overhead-map stage boundaries."""

import argparse
from pathlib import Path

from check_map_overlay_traversal import engine, image
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

JUMPS = (
    (0x32825, 0x32b51), (0x3286c, 0x32b3f), (0x32b80, 0x33772),
    (0x32b8d, 0x3375e), (0x32d23, 0x33752), (0x32f8d, 0x3374d),
    (0x33079, 0x33752), (0x332bb, 0x3374d), (0x3378b, 0x3399c),
    (0x337c8, 0x3398a), (0x3383d, 0x338c1),
)
GUARDS = (
    (0x33766, 3, 0, 0x32b92), (0x33766, 0, 0x7fffffff, 0x32b92),
    (0x33766, -1, 0, 0x3376e),
    (0x339a7, 2, 3, 0x33790), (0x339a7, 2, 2, 0x339af),
    (0x339a7, 1, -1, 0x339af),
)


def reaches(memory, start, dest, bp=0, ax=0, count=1):
    cpu = engine(memory)
    eax, ebp = ax & 0xffffffff, bp & 0xffffffff
    cpu.reg_write(UC_X86_REG_EAX, eax)
    cpu.reg_write(UC_X86_REG_EBP, ebp)
    sp = cpu.reg_read(UC_X86_REG_ESP)
    cpu.emu_start(start, dest, count=count)
    return (cpu.reg_read(UC_X86_REG_EIP) == dest
            and cpu.reg_read(UC_X86_REG_ESP) == sp
            and cpu.reg_read(UC_X86_REG_EAX) == eax
            and cpu.reg_read(UC_X86_REG_EBP) == ebp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for start, dest in JUMPS:
        assert reaches(memory, start, dest), (hex(start), hex(dest))
    for start, bp, ax, dest in GUARDS:
        assert reaches(memory, start, dest, bp, ax, count=2), (hex(start), bp, ax)

    assert memory[0x33769] == 0x8d
    strict = memory[:0x33769] + bytes([0x8f]) + memory[0x3376a:]
    assert not reaches(strict, 0x33766, 0x32b92, count=2)
    misdirected = memory[:0x32826] + bytes([0x28]) + memory[0x32827:]
    assert not reaches(misdirected, *JUMPS[0])
    print(f"PASS: {len(JUMPS)+len(GUARDS)} map-branch cases and two mutation controls")


if __name__ == "__main__":
    main()
