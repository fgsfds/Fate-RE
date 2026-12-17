"""Compare extended-field readers with the original register loads."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from extended_field_placements import placements
from match_objects import read_object
from omf_fixups import read_fixups

# Field, compiler public, pointer register, and an original instruction location.
READERS = (
    ('exponent', 'extended_exponent_', 'eax', 0x900e9),
    ('high', 'extended_high_', 'eax', 0x900ed),
    ('low_ebx', 'extended_low_', 'eax', 0x900f0),
    ('low_eax', 'extended_low_eax_', 'eax', None),
    ('exponent_si', 'extended_exponent_si_', 'eax', None),
    ('exponent_edx', 'extended_exponent_from_edx_', 'edx', None),
    ('high_edx', 'extended_high_from_edx_', 'edx', None),
    ('low_edx', 'extended_low_from_edx_', 'edx', None),
    ('exponent_di_edx', 'extended_exponent_di_from_edx_', 'edx', None),
    ('exponent_edi', 'extended_exponent_from_edi_', 'edi', None),
    ('exponent_ax_edi', 'extended_exponent_ax_from_edi_', 'edi', None),
    ('high_edi', 'extended_high_from_edi_', 'edi', None),
    ('low_edi', 'extended_low_from_edi_', 'edi', None),
)
SIZES = {'exponent': 4, 'high': 3, 'low_ebx': 2, 'low_eax': 2,
         'exponent_si': 4, 'exponent_edx': 4, 'high_edx': 3, 'low_edx': 2,
         'exponent_di_edx': 4, 'exponent_edi': 4, 'exponent_ax_edi': 4,
         'high_edi': 3, 'low_edi': 2}
REGISTERS = tuple(getattr(r, 'UC_X86_REG_' + name.upper())
                  for name in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    image = args.executable.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference')
    blob = (args.build / 'extfld.obj').read_bytes()
    segments, publics = read_object(blob)
    if read_fixups(blob) or [name for _, _, name in publics] != [row[1] for row in READERS]:
        raise ValueError('Unexpected field-reader object')
    offsets = {name: offset for _, offset, name in publics}
    locations = {}
    for raw, field, size in placements():
        locations.setdefault(field, (raw, size))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    rng = random.Random(0x900e9)
    comparisons = 0

    def run(entry, stop, initial, returning):
        for reg, value in zip(REGISTERS, initial):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.emu_start(entry, stop, count=10)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != stop
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f000 + (4 if returning else 0)):
            raise AssertionError('Unexpected field-reader exit')
        return tuple(cpu.reg_read(reg) for reg in REGISTERS) + (cpu.reg_read(r.UC_X86_REG_EFLAGS),)

    for field, public, pointer, raw in READERS:
        raw, size = (raw, SIZES[field]) if raw is not None else locations[field]
        cpu.mem_write(0x100000, image[raw:raw + size])
        cpu.ctl_remove_cache(0x100000, 0x100100)
        for _ in range(1000):
            cpu.mem_write(0x120000, rng.randbytes(10))
            initial = [rng.getrandbits(32) for _ in REGISTERS]
            initial[('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp').index(pointer)] = 0x120000
            expected = run(0x100000, 0x100000 + size, initial, False)
            actual = run(0x110000 + offsets[public], 0x130000, initial, True)
            if actual != expected:
                raise AssertionError(f'Field reader differs: {public}')
            comparisons += 1
    print(f'PASS: {comparisons} extended-field comparisons')


if __name__ == '__main__':
    main()
