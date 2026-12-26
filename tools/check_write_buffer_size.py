"""Check the text-write selector and byte operations in the complete writer."""
import argparse
from pathlib import Path
import random

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from check_dos_write import WRITE

REGS = tuple(getattr(r, 'UC_X86_REG_' + name)
             for name in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP'))
BUFFER, STACK = 0x120000, 0x13f000


def check(image, obj):
    compiled = WRITE.bind(image, obj)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x60000, 0x10000)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(WRITE.base, compiled)
    rng = random.Random(0x230)
    cases = [0, 0x22f, 0x230, 0x231, 0xffffffff]
    cases.extend(rng.getrandbits(32) for _ in range(1000))

    def run(start, end, initial, expected):
        for reg, value in zip(REGS, initial):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_ESP, STACK)
        cpu.emu_start(WRITE.base + start, WRITE.base + end, count=20)
        assert cpu.reg_read(r.UC_X86_REG_EIP) == WRITE.base + end
        assert cpu.reg_read(r.UC_X86_REG_ESP) == STACK
        assert [cpu.reg_read(reg) for reg in REGS] == expected, (start, initial)

    for value in cases:
        initial = [rng.getrandbits(32) for _ in REGS]
        initial[3] = initial[5] = value
        expected = initial.copy()
        expected[5] = 512 if value >= 560 else 128
        run(0xbe, 0xd0, initial, expected)

        # Buffer rounding and both zero initializations are interleaved.
        expected = initial.copy()
        expected[0] = ((value + 3) & 0xffffffff) & ~3
        expected[3] = expected[4] = 0
        run(0xd0, 0xd9, initial, expected)

        initial[0], initial[4] = BUFFER, value & 255
        for start, end in ((0xf9, 0xfc), (0x101, 0x106), (0x159, 0x15d)):
            memory = bytearray(b'\xa5' * 258)
            memory[0] = value & 255
            cpu.mem_write(BUFFER, bytes(memory))
            expected = initial.copy()
            if start != 0xf9:
                memory[initial[4]] = 13 if start == 0x101 else initial[3] & 255
                expected[4] += 1
            run(start, end, initial, expected)
            if start == 0xf9:
                assert bool(cpu.reg_read(r.UC_X86_REG_EFLAGS) & 0x40) == (memory[0] == 10)
            assert cpu.mem_read(BUFFER, len(memory)) == memory, (start, value)
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    n = check(args.executable.read_bytes(), args.object.read_bytes())
    print(f'PASS: {n} buffer inputs each checked for seven selector, alignment, cursor and byte operations')
