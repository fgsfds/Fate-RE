"""Check compiled floating-point word operations and preserved registers."""
import argparse
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from fp_immediate_placements import OPERATIONS
from match_objects import read_object
from omf_fixups import read_fixups


def check(path):
    blob = Path(path).read_bytes()
    segments, publics = read_object(blob)
    names = [f'fp_{op}_{reg}_{operand:x}_' for op, reg, operand, *_ in OPERATIONS]
    if [name for _, _, name in publics] != names or read_fixups(blob):
        raise ValueError('Unexpected floating-point word operations object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regnames = ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp')
    regs = [getattr(r, 'UC_X86_REG_' + name.upper()) for name in regnames]
    rng = random.Random(0x87)
    cases = [0, 1, 0x7fff, 0x8000, 0xffff, 0x7fffffff, 0x80000000, 0xffffffff]
    cases += [rng.getrandbits(32) for _ in range(100)]
    for (_, offset, name), (op, reg, operand, *_) in zip(publics, OPERATIONS):
        dest = regnames.index(reg)
        for value in cases:
            values = [rng.getrandbits(32) for _ in regs]
            values[dest] = value
            signed = value if value < 0x80000000 else value - 0x100000000
            result = {'add': lambda: value + operand, 'sub': lambda: value - operand,
                      'and': lambda: value & operand, 'or': lambda: value | operand,
                      'xor': lambda: value ^ operand, 'shl': lambda: value << operand,
                      'shr': lambda: value >> operand, 'sar': lambda: signed >> operand}[op]()
            expected = values.copy()
            expected[dest] = result & 0xffffffff
            for register, initial in zip(regs, values):
                cpu.reg_write(register, initial)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            cpu.emu_start(0x110000 + offset, 0x130000, count=10)
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                    or [cpu.reg_read(register) for register in regs] != expected):
                raise AssertionError(f'Incorrect {name} for {value:#x}')
    return len(publics) * len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} floating-point word operations')
