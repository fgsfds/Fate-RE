"""Verify x87 slot address calculations and preserved registers."""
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
    names = [f'{kind}_address_{reg}_' for kind in ('slot', 'source')
             for reg in ('eax', 'edx', 'ebx')]
    names.append('temporary_address_eax_')
    names.append('slot_address_esi_')
    if [name for _, _, name in publics] != names or read_fixups(blob):
        raise ValueError('Unexpected x87 address object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = [getattr(r, 'UC_X86_REG_' + name) for name in
            ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP')]
    rng = random.Random(0x87add)
    cases = 0
    for _ in range(100):
        for index, (_, offset, _) in enumerate(publics):
            for slot in range(8):
                values = [rng.getrandbits(32) for _ in regs]
                expected = values.copy()
                if index == 7:
                    values[5] = slot * 10
                    expected = values.copy()
                    expected[4] = (values[6] + slot * 10 + 0x1c) & 0xffffffff
                elif index < 6:
                    values[5 if index < 3 else 4] = slot * 10
                    expected = values.copy()
                    expected[(0, 3, 1)[index % 3]] = (values[6] + slot * 10 + 0x1c) & 0xffffffff
                else:
                    expected[0] = (values[6] + 0x6c) & 0xffffffff
                for reg, value in zip(regs, values):
                    cpu.reg_write(reg, value)
                cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
                cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
                cpu.emu_start(0x110000 + offset, 0x130000, count=10)
                if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                        or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                        or [cpu.reg_read(reg) for reg in regs] != expected):
                    raise AssertionError(f'Incorrect address for {names[index]}, slot {slot}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} x87 slot addresses')
