"""Verify register-bound unsigned word operations against x86 instructions."""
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
    names = ['negate_word_eax_', 'negate_word_edx_', 'negate_word_ebx_',
             'shift_word_left_eax_', 'shift_word_left_edx_',
             'exponent_special_', 'word_is_boundary_']
    if [name for _, _, name in publics] != names or read_fixups(blob):
        raise ValueError('Unexpected word operations object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = [getattr(r, 'UC_X86_REG_' + name) for name in
            ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP')]
    rng = random.Random(0x87)
    cases = 0
    for index, (_, offset, _) in enumerate(publics):
        register = (0, 3, 1, 0, 3, 2, 3)[index]
        for count in range(32):
            for _ in range(50):
                values = [rng.getrandbits(32) for _ in regs]
                if 3 <= index < 5:
                    values[2] = count
                if index >= 5:
                    values[register] = (values[register] & 0xffff0000) | (
                        (0x7fff if index == 5 else 0x400) if count == 0 else rng.getrandbits(16))
                expected = values.copy()
                value = values[register]
                if index >= 5:
                    expected[0] = int((value & 0xffff) == (0x7fff if index == 5 else 0x400))
                else:
                    expected[register] = ((-value) if index < 3 else (value << count)) & 0xffffffff
                for reg, val in zip(regs, values):
                    cpu.reg_write(reg, val)
                cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
                cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
                cpu.emu_start(0x110000 + offset, 0x130000, count=10)
                if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                        or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                        or [cpu.reg_read(reg) for reg in regs] != expected):
                    raise AssertionError(f'Incorrect {names[index]} for {value:#x}, {count}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} word operations')
