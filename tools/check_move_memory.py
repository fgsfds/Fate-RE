"""Check the runtime memmove against the original and a byte-array oracle."""
import argparse
import hashlib
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.executable.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, _, _, _, fixups = parsed_leaf_object(args.object.read_bytes())
    code = bytes(segments[1]['data'])
    original = image[0x88349:0x88349 + 76]
    if fixups or len(code) != 76 or code != original:
        raise ValueError('Unexpected memmove object or placement')

    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, 0x400000)
    # Segment loads in the original require flat 32-bit protected-mode
    # descriptors, including a 32-bit stack segment.
    machine.mem_write(0x2000, struct.pack('<QQQ', 0, 0x00cf9b000000ffff, 0x00cf93000000ffff))
    machine.reg_write(r.UC_X86_REG_GDTR, (0, 0x2000, 23, 0))
    machine.reg_write(r.UC_X86_REG_CS, 8)
    for segment in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS):
        machine.reg_write(segment, 16)
    machine.mem_write(0x100000, code)
    machine.mem_write(0x110000, original)
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                 r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)
    rng = random.Random(0x62d49)
    cases = 0
    base, size = 0x180000, 1024
    lengths = (*range(34), 63, 64, 65, 127, 128, 129, 255)
    distances = (-128, -65, -32, -17, -4, -3, -2, -1, 0,
                 1, 2, 3, 4, 17, 32, 65, 128)
    for alignment in range(4):
        for count in lengths:
            for distance in distances:
                source = 256 + alignment
                destination = source + distance
                memory = rng.randbytes(size)
                expected = bytearray(memory)
                expected[destination:destination + count] = memory[source:source + count]
                initial = [rng.getrandbits(32) for _ in registers]
                initial[0], initial[1], initial[3] = base + destination, count, base + source
                initial[7] = 0x3f0000

                def run(entry):
                    machine.mem_write(base, memory)
                    machine.mem_write(0x3f0000, struct.pack('<I', 0x120000))
                    for reg, value in zip(registers, initial):
                        machine.reg_write(reg, value)
                    machine.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
                    machine.emu_start(entry, 0x120000, count=4000)
                    flags = machine.reg_read(r.UC_X86_REG_EFLAGS)
                    if flags & 0x400:
                        raise ValueError('Direction flag left set')
                    actual = bytes(machine.mem_read(base, size))
                    if actual != expected:
                        raise ValueError(f'Memory mismatch: {alignment=}, {count=}, {distance=}')
                    return tuple(machine.reg_read(reg) for reg in registers), flags

                actual, reference = run(0x100000), run(0x110000)
                if actual != reference or actual[0][0] != base + destination:
                    raise ValueError(f'Register mismatch: {alignment=}, {count=}, {distance=}')
                cases += 1
    print(f'PASS: {cases} overlapping and disjoint memory move comparisons')


if __name__ == '__main__':
    main()
