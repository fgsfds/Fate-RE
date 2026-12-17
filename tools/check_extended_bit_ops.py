"""Verify the compiled extended-value word operations and register contracts."""
import argparse
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from match_objects import read_object
from omf_fixups import read_fixups


def check(path):
    blob = Path(path).read_bytes()
    segments, publics = read_object(blob)
    names = ('shift_word_high_', 'mask_word_low_', 'shift_signed_high_edi_',
             'shift_signed_high_ecx_', 'mask_signed_exponent_edi_', 'mask_signed_exponent_ecx_')
    if tuple(name for _, _, name in publics) != names or read_fixups(blob):
        raise ValueError('Unexpected extended bit operations object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = [getattr(r, 'UC_X86_REG_' + name) for name in
            ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP')]
    destinations = (4, 4, 5, 2, 5, 2)
    rng = random.Random(0x87)
    cases = [0, 1, 0x7fff, 0x8000, 0xffff, 0x7fffffff, 0x80000000, 0xffffffff]
    cases += [rng.getrandbits(32) for _ in range(1000)]
    for index, (_, offset, _) in enumerate(publics):
        for value in cases:
            values = [rng.getrandbits(32) for _ in regs]
            dest = destinations[index]
            values[dest] = value
            expected = values.copy()
            if index == 0:
                result = value << 16
            elif index == 1:
                result = value & 0xffff
            elif index in (2, 3):
                result = (value if value < 0x80000000 else value - 0x100000000) >> 16
            else:
                result = value & 0x80007fff
            expected[dest] = result & 0xffffffff
            for reg, val in zip(regs, values):
                cpu.reg_write(reg, val)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            cpu.emu_start(0x110000 + offset, 0x130000, count=10)
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                    or [cpu.reg_read(reg) for reg in regs] != expected):
                raise AssertionError(f'Incorrect {names[index]} for {value:#x}')
    return len(publics) * len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} extended bit operations')
