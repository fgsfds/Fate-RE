"""Compare extended integer rounding with the original across control and bit boundaries."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('operations', type=Path)
    args = parser.parse_args()
    image, blob = args.executable.read_bytes(), args.object.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, publics = read_object(blob)
    if ([p[2] for p in publics] != ['round_integer_model_', 'round_store_one_', 'round_clear_low_']
            or publics[0][1] != 0 or read_fixups(blob)):
        raise ValueError('Unexpected rounding object')
    ops_blob = args.operations.read_bytes()
    ops_segments, ops_publics = read_object(ops_blob)
    names = ['clear_low_fraction_', 'clear_high_fraction_', 'add_low_',
             'add_high_', 'low_word_', 'high_word_']
    if [p[2] for p in ops_publics] != names or read_fixups(ops_blob):
        raise ValueError('Unexpected rounding operations')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x59000, 0x1000)
    cpu.mem_map(0x100000, 0x40000)
    # The original addresses the mask table relative to its code segment.
    cpu.mem_write(0x59de3, image[0x8f3e3:0x8f463])
    cpu.mem_write(0x100000, image[0x8f463:0x8f463 + 307])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    cpu.mem_write(0x115000, bytes(ops_segments[1]['data']))
    preserved = (r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)
    rng = random.Random(0x69e63)

    def run(entry, number, mode, registers):
        cpu.mem_write(0x120000, number)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.reg_write(r.UC_X86_REG_EAX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_EDX, mode)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        for reg, value in zip(preserved, registers):
            cpu.reg_write(reg, value)
        cpu.emu_start(entry, 0x130000, count=500)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                or tuple(cpu.reg_read(reg) for reg in preserved) != registers):
            raise AssertionError('Rounding ABI changed')
        return bytes(cpu.mem_read(0x120000, 10))

    cases = []
    for bits in range(1, 64):
        for top in (0, 1, 2, 3, 4, 7):
            for delta in (-1, 0, 1):
                value = ((top << bits) + (1 << (bits - 1)) + delta) & ((1 << 64) - 1)
                for sign in (0, 0x8000):
                    for mode in (0, 0x400, 0x800, 0xc00):
                        cases.append((value & 0xffffffff, value >> 32, (0x403e - bits) | sign, mode))
    for _ in range(30000):
        low = rng.choice((0, 1, 0xffffffff, rng.getrandbits(32)))
        high = rng.choice((0, 0x80000000, 0xffffffff, rng.getrandbits(32)))
        exponent = rng.choice((rng.randrange(65536), rng.randrange(0x3ffb, 0x4042), 0x3ffe, 0x3fff))
        cases.append((low, high, exponent | rng.randrange(2) << 15, rng.choice((0, 0x400, 0x800, 0xc00))))
    for low, high, exponent, mode in cases:
        number = struct.pack('<IIH', low, high, exponent)
        registers = tuple(rng.getrandbits(32) for _ in preserved)
        if run(0x100000, number, mode, registers) != run(0x110000, number, mode, registers):
            raise AssertionError(f'Rounding differs for {number.hex()} in mode {mode:#x}')

    for _ in range(300):
        low, high, operand = (rng.getrandbits(32) for _ in range(3))
        number = struct.pack('<IIH', low, high, 0x3fff)
        expected = ((low ^ operand, high), (low, high ^ operand),
                    ((low + operand) & 0xffffffff, high),
                    (low, (high + operand) & 0xffffffff), (low, high), (low, high))
        for index, (_, offset, _) in enumerate(ops_publics):
            cpu.mem_write(0x120000, number)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            for reg, value in ((r.UC_X86_REG_EAX, operand), (r.UC_X86_REG_ECX, operand),
                               (r.UC_X86_REG_ESI, operand), (r.UC_X86_REG_EDI, 0x120000),
                               (r.UC_X86_REG_ESP, 0x13f000)):
                cpu.reg_write(reg, value)
            cpu.emu_start(0x115000 + offset, 0x130000, count=50)
            actual = struct.unpack('<IIH', cpu.mem_read(0x120000, 10))
            if actual != (*expected[index], 0x3fff):
                raise AssertionError(f'Rounding operation {names[index]} changed memory')
            if index in (4, 5):
                reg = r.UC_X86_REG_ECX if index == 4 else r.UC_X86_REG_ESI
                if cpu.reg_read(reg) != (low if index == 4 else high):
                    raise AssertionError(f'Rounding operation {names[index]} returned the wrong word')
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                    or cpu.reg_read(r.UC_X86_REG_EDI) != 0x120000):
                raise AssertionError(f'Rounding operation {names[index]} changed its ABI')
    print(f'PASS: {len(cases)} integer-rounding comparisons and 1800 word operations')


if __name__ == '__main__':
    main()
