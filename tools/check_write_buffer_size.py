"""Check the DOS text buffer selector's register contract."""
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


def check(obj):
    blob = Path(obj).read_bytes()
    segments, publics = read_object(blob)
    names = ('text_write_buffer_size_', 'align_write_buffer_', 'clear_write_count_', 'clear_write_cursor_',
             'append_write_carriage_return_', 'is_write_line_feed_', 'append_write_byte_')
    if [name for _, _, name in publics] != list(names) or read_fixups(blob):
        raise ValueError('Unexpected buffer selector object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    rng = random.Random(0x230)
    cases = [0, 0x22f, 0x230, 0x231, 0xffffffff]
    cases.extend(rng.getrandbits(32) for _ in range(1000))
    for _, offset, name in publics[:4]:
        for available in cases:
            initial = [rng.getrandbits(32) for _ in REGS]
            initial[3] = available
            initial[5] = available
            expected = initial.copy()
            if name == names[0]:
                expected[5] = 0x200 if available >= 0x230 else 0x80
            elif name == names[1]:
                expected[0] = ((available + 3) & 0xffffffff) & ~3
            elif name == names[2]:
                expected[3] = 0
            else:
                expected[4] = 0
            for reg, value in zip(REGS, initial):
                cpu.reg_write(reg, value)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            cpu.emu_start(0x110000 + offset, 0x130000, count=20)
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                    or [cpu.reg_read(reg) for reg in REGS] != expected):
                raise AssertionError(f'Incorrect buffer contract for {name} at {available:#x}')

    for _, offset, name in publics[4:]:
        for value in cases:
            initial = [rng.getrandbits(32) for _ in REGS]
            initial[0] = 0x120000
            initial[4] = value & 255
            expected = initial.copy()
            memory = bytearray(b'\xA5' * 258)
            memory[0] = value & 255
            cpu.mem_write(0x120000, bytes(memory))
            if name == names[4]:
                memory[initial[4]] = 13
                expected[4] += 1
            elif name == names[5]:
                expected[0] = int(memory[0] == 10)
            else:
                memory[initial[4]] = initial[3] & 255
                expected[4] += 1
            for reg, reg_value in zip(REGS, initial):
                cpu.reg_write(reg, reg_value)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
            cpu.emu_start(0x110000 + offset, 0x130000, count=20)
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                    or [cpu.reg_read(reg) for reg in REGS] != expected
                    or bytes(cpu.mem_read(0x120000, len(memory))) != bytes(memory)):
                raise AssertionError(f'Incorrect newline contract for {name} at {value:#x}')
    return len(cases) * len(publics)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.object)} buffer selection cases')
