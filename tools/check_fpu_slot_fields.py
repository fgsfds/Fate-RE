"""Check indexed x87 slot reads, writes and register preservation."""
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
    names = [f'{operation}_x87_{kind}_{field}_'
             for operation in ('read', 'write')
             for kind in ('slot', 'source') for field in ('low', 'high', 'exponent')]
    names += [f'{operation}_x87_indirect_{field}_'
              for operation in ('read', 'write') for field in ('low', 'high', 'exponent')]
    if [name for _, _, name in publics] != names or read_fixups(blob):
        raise ValueError('Unexpected x87 slot object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = tuple(getattr(r, 'UC_X86_REG_' + n)
                 for n in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP'))
    rng = random.Random(0x87)
    cases = 0
    for _ in range(100):
        frame = rng.randbytes(0x80)
        for slot in range(8):
            for index, (_, offset, _) in enumerate(publics[:12]):
                field, writing = index % 3, index >= 6
                values = [rng.getrandbits(32) for _ in regs]
                values[5 if index % 6 < 3 else 4] = slot * 10
                values[6] = 0x120000
                expected = values.copy()
                memory = bytearray(frame)
                pos = 0x1c + slot * 10 + (0, 4, 8)[field]
                width = 2 if field == 2 else 4
                if writing:
                    memory[pos:pos+width] = values[0].to_bytes(4, 'little')[:width]
                elif field == 2:
                    expected[0] = (values[0] & 0xffff0000) | int.from_bytes(frame[pos:pos+2], 'little')
                else:
                    expected[0] = int.from_bytes(frame[pos:pos+4], 'little')
                cpu.mem_write(0x120000, frame)
                for reg, value in zip(regs, values):
                    cpu.reg_write(reg, value)
                cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
                cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
                cpu.emu_start(0x110000 + offset, 0x130000, count=10)
                if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                        or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                        or [cpu.reg_read(reg) for reg in regs] != expected
                        or bytes(cpu.mem_read(0x120000, len(frame))) != bytes(memory)):
                    raise AssertionError(f'Incorrect slot {slot}, public {names[index]}')
                cases += 1
    for _ in range(100):
        frame = rng.randbytes(0x100)
        for slot in range(8):
            for index, (_, offset, _) in enumerate(publics[12:]):
                field, writing = index % 3, index >= 3
                values = [rng.getrandbits(32) for _ in regs]
                values[4] = 0x120000 + slot * 12
                expected, memory = values.copy(), bytearray(frame)
                pos, width = slot * 12 + (0, 4, 8)[field], (4, 4, 2)[field]
                if writing:
                    memory[pos:pos+width] = values[0].to_bytes(4, 'little')[:width]
                else:
                    result = int.from_bytes(frame[pos:pos+width], 'little')
                    expected[0] = result if width == 4 else (values[0] & 0xffff0000) | result
                cpu.mem_write(0x120000, frame)
                for reg, value in zip(regs, values):
                    cpu.reg_write(reg, value)
                cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
                cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
                cpu.emu_start(0x110000 + offset, 0x130000, count=10)
                if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                        or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                        or [cpu.reg_read(reg) for reg in regs] != expected
                        or bytes(cpu.mem_read(0x120000, len(frame))) != bytes(memory)):
                    raise AssertionError(f'Incorrect indirect slot {slot}, public {names[12+index]}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} x87 slot accesses')
