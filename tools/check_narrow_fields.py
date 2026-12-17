"""Check the register contracts of the narrowing helpers."""
import argparse
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from match_objects import read_object
from omf_fixups import read_fixups

REGS = tuple(getattr(r, 'UC_X86_REG_' + name)
             for name in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP'))
PUBLICS = ('rebase_double_high_', 'infinity_pattern_', 'merge_infinity_sign_',
           'merge_float_sign_', 'float_result_')


def check(obj):
    blob = Path(obj).read_bytes()
    segments, publics = read_object(blob)
    if [name for _, _, name in publics] != list(PUBLICS) or read_fixups(blob):
        raise ValueError('Unexpected narrowing object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    rng = random.Random(0x992f5)
    for _, offset, name in publics:
        for _ in range(1000):
            initial = [rng.getrandbits(32) for _ in REGS]
            expected = initial.copy()
            eax, ebx, _, edx, *_ = initial
            if name == 'rebase_double_high_':
                expected[3] = (edx - 0x70000000) & 0xffffffff
            elif name == 'infinity_pattern_':
                expected[0] = 0x7f800000
            elif name == 'merge_infinity_sign_':
                expected[0] = eax | ebx
            elif name == 'merge_float_sign_':
                expected[3] = edx | ebx
            else:
                expected[0] = edx
            for reg, value in zip(REGS, initial):
                cpu.reg_write(reg, value)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            cpu.emu_start(0x110000 + offset, 0x130000, count=20)
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                    or [cpu.reg_read(reg) for reg in REGS] != expected):
                raise AssertionError(f'Incorrect register contract for {name}')
    return len(publics) * 1000


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.object)} narrowing register comparisons')
