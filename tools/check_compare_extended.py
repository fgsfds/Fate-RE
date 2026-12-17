"""Compare the extended-number C model with the original x87 comparison."""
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


def check(executable, build):
    image = Path(executable).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = (Path(build) / 'cmpext.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'compare_extended_model_')] or read_fixups(blob):
        raise ValueError('Unexpected comparison object')

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x50000)
    cpu.mem_write(0x100000, image[0x8ed3a:0x8edd3])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))

    def run(entry, left, right):
        cpu.mem_write(0x120000, left)
        cpu.mem_write(0x120020, right)
        cpu.mem_write(0x14f000, struct.pack('<I', 0x140000))
        cpu.reg_write(r.UC_X86_REG_ESP, 0x14f000)
        cpu.reg_write(r.UC_X86_REG_EAX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_EDX, 0x120020)
        cpu.emu_start(entry, 0x140000, count=1000)
        if cpu.reg_read(r.UC_X86_REG_EIP) != 0x140000:
            raise AssertionError('Comparison did not return')
        return cpu.reg_read(r.UC_X86_REG_EAX)

    values = [struct.pack('<IIH', lo, hi, exponent)
              for lo in (0, 1, 0xffffffff)
              for hi in (0, 1, 0x80000000, 0xffffffff)
              for exponent in (0, 0x8000, 0x3fff, 0xbfff, 0x7fff, 0xffff)]
    cases = [(left, right) for left in values for right in values]
    rng = random.Random(87)
    def number():
        return struct.pack('<IIH', rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(16))
    cases.extend((number(), number()) for _ in range(10000))
    for left, right in cases:
        if run(0x100000, left, right) != run(0x110000, left, right):
            raise AssertionError(f'Comparison differs for {left.hex()}, {right.hex()}')
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable, args.build)} extended comparisons')
