"""Compare integer-packing C models with the original signed and unsigned entries."""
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
    if (len(publics) != 2 or [p[2] for p in publics] !=
            ['pack_signed_model_', 'pack_unsigned_model_'] or read_fixups(blob)):
        raise ValueError('Unexpected integer-packing object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x8f123:0x8f123 + 111])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    preserved = (r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
                 r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)
    rng = random.Random(0x69b23)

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
            raise AssertionError('Integer packer ABI or input changed')
        return cpu.reg_read(r.UC_X86_REG_EAX)

    exponents = [(0x3ffe + n) | sign << 15 for n in range(-4, 38) for sign in (0, 1)]
    exponents += [rng.randrange(65536) for _ in range(10000)]
    for exponent in exponents:
        high = rng.choice((0, 0x80000000, 0xffffffff, rng.getrandbits(32)))
        number = struct.pack('<IIH', rng.getrandbits(32), high, exponent)
        registers = tuple(rng.getrandbits(32) for _ in preserved)
        for original, public in zip((0, 5), publics):
            expected = run(0x100000 + original, number, registers)
            actual = run(0x110000 + public[1], number, registers)
            if expected != actual:
                raise AssertionError(f'Integer packing differs for exponent {exponent:#x}')
    print(f'PASS: {2 * len(exponents)} signed and unsigned integer-packing comparisons')


if __name__ == '__main__':
    main()
