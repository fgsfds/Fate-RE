"""Verify the complete far-memory move and run it with protected-mode selectors."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object

CODE, STOP, GDT, STACK = 0x100000, 0x180000, 0x600000, 0x700000
BASES = (0x200000, 0x300000)
# Complete fmemmove member from the pinned 10.5 CLIB3R, excluding archive padding.
MEMBER_SHA256 = '24bef9d22f6e5f54bf07db6b1ee055bbdbde6efef30e3e66c9b11973a5d487e5'
# Equal offsets in different segments must exercise a real copy.
INITIAL = tuple(bytes((i * 73 + seed) & 255 for i in range(4096)) for seed in (19, 152))


def descriptor(base):
    return bytes((255, 255, base & 255, (base >> 8) & 255,
                  (base >> 16) & 255, 0x93, 0xcf, (base >> 24) & 255))


def run(code, destination, source, count, source_selector):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x800000)
    cpu.mem_write(CODE, bytes(code))
    for index, base in ((2, 0), (3, BASES[0]), (4, BASES[1])):
        cpu.mem_write(GDT + index * 8, descriptor(base))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x27, 0))
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_FS,
                r.UC_X86_REG_GS, r.UC_X86_REG_SS):
        cpu.reg_write(reg, 0x10)
    for base, initial in zip(BASES, INITIAL):
        cpu.mem_write(base, initial)
    cpu.mem_write(STACK, struct.pack('<II', STOP, count))
    registers = ((r.UC_X86_REG_EAX, destination), (r.UC_X86_REG_EDX, 0x18),
                 (r.UC_X86_REG_EBX, source), (r.UC_X86_REG_ECX, source_selector),
                 (r.UC_X86_REG_ESI, 0x12345678), (r.UC_X86_REG_EDI, 0x87654321),
                 (r.UC_X86_REG_EBP, 0xabcdef01), (r.UC_X86_REG_ESP, STACK),
                 (r.UC_X86_REG_EFLAGS, 0x202))
    for reg, value in registers:
        cpu.reg_write(reg, value)
    cpu.emu_start(CODE, STOP, count=100000)
    if cpu.reg_read(r.UC_X86_REG_EIP) != STOP:
        raise ValueError('Far move did not return')
    observed = (r.UC_X86_REG_EAX, r.UC_X86_REG_EDX, r.UC_X86_REG_ESI,
                r.UC_X86_REG_EDI, r.UC_X86_REG_EBP, r.UC_X86_REG_ESP,
                r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_FS, r.UC_X86_REG_GS)
    return ([cpu.reg_read(reg) for reg in observed],
            [bytes(cpu.mem_read(base, 4096)) for base in BASES])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    blob = args.object.read_bytes()
    if sha256(blob).hexdigest() != MEMBER_SHA256:
        raise ValueError('Expected the complete Watcom 10.5 fmemmove object')
    segments, publics, _, _, fixups = parsed_leaf_object(blob)
    if publics != ((1, 0, '_fmemmove_'),) or fixups:
        raise ValueError('Unexpected far-move object')
    compiled = segments[1]['data']
    original = image[0x886ce:0x886ce + 98]
    if bytes(compiled) != original:
        raise ValueError('Expected one complete 98-byte far move')
    cases = 0
    for destination in (32, 40, 64, 96, 128, 512):
        for source in (32, 40, 64, 96, 128, 512):
            for count in (0, 1, 2, 7, 16, 33, 128):
                for selector in (0x18, 0x20):
                    case = destination, source, count, selector
                    result, memory = run(compiled, *case)
                    expected = bytearray(INITIAL[0])
                    data = INITIAL[0 if selector == 0x18 else 1]
                    expected[destination:destination+count] = data[source:source+count]
                    if memory != [expected, INITIAL[1]]:
                        raise AssertionError(f'Far move differs for {case}')
                    if result != [destination, 0x18, 0x12345678, 0x87654321, 0xabcdef01,
                                  STACK + 8, 0x10, 0x10, 0x10, 0x10]:
                        raise AssertionError(f'Far move ABI differs for {case}')
                    cases += 1
    print(f'PASS: {cases} protected-mode far-move comparisons')


if __name__ == '__main__':
    main()
