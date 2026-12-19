"""Verify the protected-mode DOS interrupt register save helper."""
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
    if publics != [(1, 0, 'save_interrupt_registers_'),
                   (1, 15, 'load_saved_interrupt_registers_')] or read_fixups(blob):
        raise ValueError('Unexpected interrupt register helper')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = [getattr(r, 'UC_X86_REG_' + name) for name in
            ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP')]
    rng = random.Random(0xd031)
    for _ in range(500):
        values = [rng.getrandbits(32) for _ in regs]
        values[5] = 0x120000
        for reg, value in zip(regs, values):
            cpu.reg_write(reg, value)
        cpu.mem_write(0x120000, b'\xa5' * 28)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.emu_start(0x110000, 0x130000, count=20)
        expected = struct.pack('<5I', *values[:5]) + b'\xa5' * 8
        if (bytes(cpu.mem_read(0x120000, 28)) != expected
                or [cpu.reg_read(reg) for reg in regs] != values
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                or cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000):
            raise AssertionError('Incorrect interrupt register save')
    for _ in range(500):
        values = [rng.getrandbits(32) for _ in regs]
        values[5] = 0x120000
        for reg, value in zip(regs, values):
            cpu.reg_write(reg, value)
        data = struct.pack('<6I', *(rng.getrandbits(32) for _ in range(6)))
        cpu.mem_write(0x120000, data)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.emu_start(0x11000f, 0x130000, count=20)
        if (bytes(cpu.mem_read(0x120000, 24)) != data
                or [cpu.reg_read(reg) for reg in regs] != [*struct.unpack('<6I', data), values[6]]
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                or cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000):
            raise AssertionError('Incorrect interrupt register load')
    return 1000


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} interrupt register saves')
