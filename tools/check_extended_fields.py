"""Compare extended-field readers with the original square-root loads."""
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
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    image = args.executable.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference')
    blob = (args.build / 'extfld.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'extended_exponent_'), (1, 5, 'extended_high_'),
                   (1, 9, 'extended_low_'), (1, 12, 'extended_low_eax_'),
                   (1, 15, 'extended_exponent_si_')] or read_fixups(blob):
        raise ValueError('Unexpected field-reader object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x900e9:0x900f2])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    rng = random.Random(0x900e9)
    registers = (r.UC_X86_REG_ECX, r.UC_X86_REG_EDX, r.UC_X86_REG_EBX,
                 r.UC_X86_REG_EAX, r.UC_X86_REG_ESI)

    def run(entry, stop, initial):
        for reg, value in zip(registers, initial):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_EAX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.emu_start(entry, stop, count=10)
        if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
            raise AssertionError('Field reader did not exit')
        return tuple(cpu.reg_read(reg) for reg in registers)

    for _ in range(1000):
        cpu.mem_write(0x120000, rng.randbytes(10))
        initial = tuple(rng.getrandbits(32) for _ in registers)
        expected = run(0x100000, 0x100009, initial)
        for index, (_, offset, _) in enumerate(publics):
            actual = run(0x110000 + offset, 0x130000, initial)
            if index < 3:
                matches = actual[index] == expected[index]
            elif index == 3:
                matches = actual[3] == expected[2]
            else:
                matches = (actual[4] & 0xffff) == (expected[0] & 0xffff)
            if not matches:
                raise AssertionError('Extended field differs')
    print('PASS: 5000 extended-field comparisons')


if __name__ == '__main__':
    main()
