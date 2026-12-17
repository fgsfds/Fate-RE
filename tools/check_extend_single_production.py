"""Compare binary32 expansion against the original emulator routine."""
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


def check(executable, obj):
    image = Path(executable).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = Path(obj).read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'extend_single_model_')] or read_fixups(blob):
        raise ValueError('Unexpected expansion object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x50000)
    cpu.mem_write(0x100000, image[0x8f39e:0x8f3e3])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    preserved = [getattr(r, 'UC_X86_REG_' + n) for n in ('EBX', 'ECX', 'ESI', 'EDI', 'EBP')]

    def run(entry, bits, seed):
        values = [(seed ^ (i * 0x1234567)) & 0xffffffff for i in range(len(preserved))]
        for reg, value in zip(preserved, values):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_EAX, bits)
        cpu.reg_write(r.UC_X86_REG_EDX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x14f000)
        cpu.mem_write(0x14f000, struct.pack('<I', 0x140000))
        cpu.mem_write(0x120000, b'\xa5' * 16)
        cpu.emu_start(entry, 0x140000, count=1000)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x140000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x14f004
                or [cpu.reg_read(reg) for reg in preserved] != values):
            raise AssertionError('Expansion changed the preserved frame')
        data = bytes(cpu.mem_read(0x120000, 16))
        if data[10:] != b'\xa5' * 6:
            raise AssertionError('Expansion wrote past the extended number')
        return data[:10], cpu.reg_read(r.UC_X86_REG_EAX), cpu.reg_read(r.UC_X86_REG_EDX)

    rng = random.Random(0x8f39e)
    cases = [sign | (exp << 23) | frac for sign in (0, 0x80000000)
             for exp in range(256) for frac in (0, 1, 0x3fffff, 0x400000, 0x7fffff)]
    cases.extend(rng.getrandbits(32) for _ in range(20000))
    for bits in cases:
        seed = rng.getrandbits(32)
        if run(0x100000, bits, seed) != run(0x110000, bits, seed):
            raise AssertionError(f'Expansion differs for {bits:08x}')
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable, args.object)} binary32 expansion comparisons')
