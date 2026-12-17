"""Compare the C rounding model's stored value and mask with the original."""
import argparse
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from hashlib import sha256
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
    blob = (args.build / 'rndmodel.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'round_model_')] or read_fixups(blob):
        raise ValueError('Unexpected rounding object')
    code = bytes(segments[1]['data'])
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x30000)
    cpu.mem_write(0x100000, image[0x8d584:0x8d584+60])
    cpu.mem_write(0x110000, code)

    def run(entry, low, high, exponent):
        cpu.mem_write(0x130000 - 0x100, struct.pack('<IIH', low, high, exponent))
        cpu.reg_write(r.UC_X86_REG_EBX, 0x12ff00)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x12f000)
        cpu.mem_write(0x12f000, struct.pack('<I', 0x120000))
        stop = 0x100037 if entry == 0x100004 else 0x120000
        cpu.emu_start(entry, stop, count=200)
        if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
            raise AssertionError('Rounding did not return')
        return bytes(cpu.mem_read(0x12ff00, 10)), cpu.reg_read(r.UC_X86_REG_EDX)

    rng = random.Random(0x8d584)
    for i in range(20000):
        low = rng.choice((0, 1, rng.getrandbits(32)))
        high = rng.choice((0, 0x80, 0x180, 0xffffff7f, 0xffffff80,
                           0xffffffff, rng.getrandbits(32)))
        exponent = rng.getrandbits(16)
        if run(0x100004, low, high, exponent) != run(0x110000, low, high, exponent):
            raise AssertionError(f'Rounding differs in case {i}')
    print('PASS: 20000 rounding value and mask comparisons')


if __name__ == '__main__':
    main()
