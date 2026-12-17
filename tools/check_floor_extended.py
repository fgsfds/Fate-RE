"""Compare the extended-number floor model with the original runtime helper."""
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

REGISTERS = tuple(getattr(r, 'UC_X86_REG_' + name)
                  for name in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP'))


def check(executable, obj):
    image = Path(executable).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference')
    blob = Path(obj).read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'floor_extended_')] or read_fixups(blob):
        raise ValueError('Unexpected floor object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x8f0d3:0x8f0d3 + 80])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    rng = random.Random(0x69ad3)

    def run(entry, initial):
        for reg, value in zip(REGISTERS, initial):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.emu_start(entry, 0x130000, count=200)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004):
            raise AssertionError('Unexpected floor return')
        return tuple(cpu.reg_read(reg) for reg in REGISTERS)

    exponents = (0, 1, 0x3ffd, 0x3ffe, 0x3fff, 0x4000,
                 0x401c, 0x401d, 0x401e, 0x7ffe, 0x7fff)
    cases = [(lo, hi, exp | sign) for lo in (0, 1, 0xffffffff)
             for hi in (0, 1, 0x80000000, 0xffffffff)
             for exp in exponents for sign in (0, 0x8000)]
    cases.extend((rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(16))
                 for _ in range(20000))
    for lo, hi, exp in cases:
        cpu.mem_write(0x120000, struct.pack('<IIH', lo, hi, exp))
        initial = [0x120000] + [rng.getrandbits(32) for _ in REGISTERS[1:]]
        if run(0x100000, initial) != run(0x110000, initial):
            raise AssertionError(f'Floor differs for {hi:08x}:{lo:08x} exponent {exp:04x}')
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable, args.object)} floor conversion comparisons')
