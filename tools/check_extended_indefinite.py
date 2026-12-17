"""Check extended indefinite-value construction against the original zero-store sequence."""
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
    blob = (args.build / 'setindef.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'set_extended_indefinite_')] or read_fixups(blob):
        raise ValueError('Unexpected clearing object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x90103:0x9011a])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    rng = random.Random(0x8f619)
    for _ in range(1000):
        initial = rng.randbytes(14)
        results = []
        for entry, stop in ((0x100000, 0x100017), (0x110000, 0x130000)):
            cpu.mem_write(0x120000, initial)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            cpu.reg_write(r.UC_X86_REG_EAX, 0x120000)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.emu_start(entry, stop, count=10)
            if cpu.reg_read(r.UC_X86_REG_EIP) != stop or cpu.reg_read(r.UC_X86_REG_EAX) != 0x120000:
                raise AssertionError('Unexpected clearing ABI')
            results.append(bytes(cpu.mem_read(0x120000, 14)))
        if results[0] != results[1] or results[0] != struct.pack('<IIH', 0, 0xc0000000, 0xffff) + initial[10:]:
            raise AssertionError('Extended indefinite-value construction differs')
    print('PASS: 1000 extended indefinite-value construction comparisons')


if __name__ == '__main__':
    main()
