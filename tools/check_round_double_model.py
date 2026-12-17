"""Compare double-precision rounding values and masks with the original."""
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
    blob = (args.build / 'rnddbl.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'round_double_model_')] or read_fixups(blob):
        raise ValueError('Unexpected rounding object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x8d5c4:0x8d5ed])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))

    def run(entry, stop, number):
        cpu.mem_write(0x120000, number)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.reg_write(r.UC_X86_REG_EBX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.emu_start(entry, stop, count=100)
        if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
            raise AssertionError('Rounding did not reach its exit')
        return bytes(cpu.mem_read(0x120000, 10)), cpu.reg_read(r.UC_X86_REG_EDX)

    rng = random.Random(0x8d5c4)
    lows = [0, 1, 0x3ff, 0x400, 0x401, 0x7ff, 0x800, 0xfffff7ff,
            0xfffff800, 0xfffffbff, 0xfffffc00, 0xffffffff]
    highs = [0, 1, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff]
    cases = [(lo, hi, exp) for lo in lows for hi in highs for exp in (0, 0x3fff, 0xffff)]
    cases.extend((rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(16))
                 for _ in range(20000))
    for values in cases:
        number = struct.pack('<IIH', *values)
        if run(0x100000, 0x100029, number) != run(0x110000, 0x130000, number):
            raise AssertionError(f'Rounding differs for {values}')
    print(f'PASS: {len(cases)} double rounding value and mask comparisons')


if __name__ == '__main__':
    main()
