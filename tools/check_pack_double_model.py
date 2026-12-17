"""Compare binary64 packing and overflow notifications against the original."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image, blob = args.executable.read_bytes(), args.object.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'pack_double_model_')] or read_fixups(blob):
        raise ValueError('Unexpected binary64-packing object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x8f2d7:0x8f2d7 + 199])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    events = []

    def signal_hook(machine, address, size, unused):
        if address == 0x1000bd:
            # Observe the notification and skip the external exception handler.
            events.append(machine.reg_read(r.UC_X86_REG_EAX) & 0xffff)
            machine.reg_write(r.UC_X86_REG_EIP, 0x1000c2)

    cpu.hook_add(UC_HOOK_CODE, signal_hook)
    preserved = (r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_ESI,
                 r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)
    rng = random.Random(0x69cd7)

    def run(entry, number, registers, model):
        events.clear()
        cpu.mem_write(0x120000, number)
        cpu.mem_write(0x121000, bytes(8))
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.reg_write(r.UC_X86_REG_EAX, 0x120000)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        for reg, value in zip(preserved, registers):
            cpu.reg_write(reg, value)
        # EDI is the model's output pointer and is preserved by both entries.
        cpu.reg_write(r.UC_X86_REG_EDI, 0x121000)
        cpu.emu_start(entry, 0x130000, count=1000)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004
                or any(cpu.reg_read(reg) != value for reg, value in zip(preserved, registers)
                       if reg != r.UC_X86_REG_EDI)
                or cpu.reg_read(r.UC_X86_REG_EDI) != 0x121000
                or bytes(cpu.mem_read(0x120000, 10)) != number):
            raise AssertionError('Binary64 packer ABI or input changed')
        if model:
            return (*struct.unpack('<II', cpu.mem_read(0x121000, 8)),
                    cpu.reg_read(r.UC_X86_REG_EAX))
        return (cpu.reg_read(r.UC_X86_REG_EAX), cpu.reg_read(r.UC_X86_REG_EDX),
                events[0] if events else 0)

    exponents = [e | sign << 15 for e in
                 (0, 1, 0x3bbb, 0x3bbc, 0x3bff, 0x3c00, 0x3c01,
                  0x43fe, 0x43ff, 0x4400, 0x7ffe, 0x7fff) for sign in (0, 1)]
    cases = [(low, high, exponent) for exponent in exponents
             for low in (0, 0x400, 0x401, 0x800, 0xffffffff)
             for high in (0, 0x80000000, 0xffffffff)]
    cases += [(rng.choice((0, 0x400, 0x401, 0x800, 0xffffffff, rng.getrandbits(32))),
               rng.getrandbits(32),
               rng.choice((rng.randrange(65536), rng.randrange(0x3bc0, 0x3c10),
                           rng.randrange(0x43e0, 0x4410)))) for _ in range(30000)]
    for low, high, exponent in cases:
        number = struct.pack('<IIH', low, high, exponent)
        registers = tuple(rng.getrandbits(32) for _ in preserved)
        if run(0x100000, number, registers, False) != run(0x110000, number, registers, True):
            raise AssertionError(f'Binary64 packing differs for {number.hex()}')
    print(f'PASS: {len(cases)} binary64-packing and notification comparisons')


if __name__ == '__main__':
    main()
