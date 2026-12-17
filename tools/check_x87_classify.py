"""Compare the C classification model's status and tag updates with the original."""
import argparse
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from check_start_hook import image
from match_objects import read_object
from omf_fixups import read_fixups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    memory = image(args.executable.read_bytes())
    blob = (args.build / 'x87class.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'classify_')] or read_fixups(blob):
        raise ValueError('Unexpected classification object')
    code = bytes(segments[1]['data'])
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0, memory)
    cpu.mem_write(0x300000, code)

    def run(entry, value, status, tags, slot):
        cpu.mem_write(0x350000, value)
        cpu.mem_write(0x351000, struct.pack('<IHHH', 0, status, 0, tags))
        registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                     r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                     r.UC_X86_REG_EBP)
        values = [0x350000, 0x11111111, 0x22222222, 0x33333333,
                  0x351000, 0x67aa0 + 10 * slot, 0x351000]
        if entry == 0x6a2ea:
            values[5] = 10 * slot
        else:
            values[1] = 0x350000
        for register, value in zip(registers, values):
            cpu.reg_write(register, value)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x3ff000)
        cpu.mem_write(0x3ff000, struct.pack('<I', 0x3fff00))
        cpu.emu_start(entry, 0x3fff00, count=500)
        if cpu.reg_read(r.UC_X86_REG_EIP) != 0x3fff00:
            raise AssertionError('Classification did not return')
        return bytes(cpu.mem_read(0x351000, 10))

    rng = random.Random(42)
    for i in range(10000):
        exponent = rng.choice([0, 1, 0x7ffe, 0x7fff, rng.randrange(32768)])
        exponent |= rng.randrange(2) << 15
        high = rng.choice([0, 0x80000000, rng.getrandbits(32)])
        low = rng.choice([0, rng.getrandbits(32)])
        value = struct.pack('<IIH', low, high, exponent)
        status, tags, slot = rng.randrange(65536), rng.randrange(65536), rng.randrange(8)
        if run(0x6a2ea, value, status, tags, slot) != run(0x300000, value, status, tags, slot):
            raise AssertionError(f'Classification differs in case {i}')
    print('PASS: 10000 classification state comparisons')


if __name__ == '__main__':
    main()
