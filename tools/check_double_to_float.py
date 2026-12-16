"""Compare the compiled binary64 narrowing draft with the historical helper."""
import argparse
import hashlib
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
    image = args.executable.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = args.object.read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'double_to_float_')] or read_fixups(blob):
        raise ValueError('Unexpected narrowing object layout')
    compiled = bytes(segments[1]['data'])
    original = image[0x992ca:0x992ca + 76]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x200000)
    cpu.mem_write(0x100000, compiled)
    cpu.mem_write(0x110000, original)
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                 r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)

    def run(entry, low, high):
        values = (low, 0x12345678, 0x87654321, high, 0x1234, 0x5678, 0x9abc, 0x2ff000)
        for register, value in zip(registers, values):
            cpu.reg_write(register, value)
        cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
        cpu.mem_write(values[-1], struct.pack('<I', 0x120000))
        cpu.emu_start(entry, 0x120000, count=300)
        if cpu.reg_read(r.UC_X86_REG_EIP) != 0x120000:
            raise AssertionError('Narrowing helper did not return')
        result = tuple(cpu.reg_read(register) for register in registers)
        return result[:3] + result[4:]

    rng = random.Random(0x73cca)
    cases = [(low, high) for high in
             (0, 0x80000000, 0x00100000, 0x380fffff, 0x38100000, 0x3ff00000,
              0x47efffff, 0x47f00000, 0x7ff00000, 0xfff00000)
             for low in (0, 1, 0x7fffffff, 0x80000000, 0xffffffff)]
    cases.extend((rng.getrandbits(32), rng.getrandbits(32)) for _ in range(5000))
    for low, high in cases:
        if run(0x110000, low, high) != run(0x100000, low, high):
            raise AssertionError(f'Narrowing differs for {high:08x}{low:08x}')
    print(f'PASS: {len(cases)} narrowing comparisons')


if __name__ == '__main__':
    main()
