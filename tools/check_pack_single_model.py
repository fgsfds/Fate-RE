"""Compare binary32 packing with the original, including rounding and exponent edges."""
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
    args = parser.parse_args()
    image, blob = args.executable.read_bytes(), args.object.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'pack_single_model_')] or read_fixups(blob):
        raise ValueError('Unexpected binary32-packing object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x8f258:0x8f258 + 127])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    preserved = (r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
                 r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)
    rng = random.Random(0x69c58)

    def run(entry, number, registers):
        cpu.mem_write(0x120000, number)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.reg_write(r.UC_X86_REG_EAX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        for reg, value in zip(preserved, registers):
            cpu.reg_write(reg, value)
        cpu.emu_start(entry, 0x130000, count=200)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                or tuple(cpu.reg_read(reg) for reg in preserved) != registers
                or bytes(cpu.mem_read(0x120000, 10)) != number):
            raise AssertionError('Binary32 packer ABI or input changed')
        return cpu.reg_read(r.UC_X86_REG_EAX)

    exponents = [e | sign << 15 for e in
                 (0, 1, 0x3f7f, 0x3f80, 0x3f81, 0x407d, 0x407e, 0x407f, 0x7ffe, 0x7fff)
                 for sign in (0, 1)]
    cases = [(low, high, exponent) for exponent in exponents
             for low in (0, 1, 0xffffffff)
             for high in (0, 0x80000000, 0x80000080, 0x80000180, 0xffffff80, 0xffffffff)]
    cases += [(rng.getrandbits(32), rng.getrandbits(32), rng.choice(
        (rng.randrange(65536), rng.randrange(0x3f70, 0x4090)))) for _ in range(30000)]
    for low, high, exponent in cases:
        number = struct.pack('<IIH', low, high, exponent)
        registers = tuple(rng.getrandbits(32) for _ in preserved)
        if run(0x100000, number, registers) != run(0x110000, number, registers):
            raise AssertionError(f'Binary32 packing differs for {number.hex()}')
    print(f'PASS: {len(cases)} binary32-packing comparisons')


if __name__ == '__main__':
    main()
