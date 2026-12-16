"""Replay the heap-head setup and region scan in the shared growth frame."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import DATA_OFFSETS, bind_leaf_details

ENTRY, STACK = 0x655e8, 0x1f0000
REGIONS = (0x180000, 0x180100, 0x180300)


def replay(code, count, base, span):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(ENTRY, bytes(code))

    def put(address, value):
        cpu.mem_write(address, struct.pack('<I', value))

    put(DATA_OFFSETS['_near_heap_head'], REGIONS[0] if count else 0)
    for index in range(count):
        put(REGIONS[index] + 8, REGIONS[index + 1] if index + 1 < count else 0)
    put(STACK, 0xdeadbeef)
    for reg, value in ((r.UC_X86_REG_EAX, span), (r.UC_X86_REG_EBX, base),
                       (r.UC_X86_REG_EDX, 0x12345678), (r.UC_X86_REG_EBP, 0x87654321),
                       (r.UC_X86_REG_ESP, STACK), (r.UC_X86_REG_EFLAGS, 0x202)):
        cpu.reg_write(reg, value)
    cpu.emu_start(ENTRY, ENTRY + len(code), count=1000)
    regs = (r.UC_X86_REG_EIP, r.UC_X86_REG_EAX, r.UC_X86_REG_EBX,
            r.UC_X86_REG_EDX, r.UC_X86_REG_EBP, r.UC_X86_REG_ESP, r.UC_X86_REG_EFLAGS)
    return tuple(cpu.reg_read(reg) for reg in regs), bytes(cpu.mem_read(STACK, 4))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    original = image[0x8abe8:0x8abe8 + 33]
    compiled, _ = bind_leaf_details(args.object.read_bytes(), 'find_growth_region_',
                                    DATA_OFFSETS, address=ENTRY)
    if compiled != original:
        raise ValueError('Placed heap scan differs')
    cases = 0
    for count in range(4):
        for base in (0, 0x17ffff, *REGIONS, 0x180080, 0x180200, 0x180400):
            for span in (0, 4, 0x1000, 0xffffffff):
                case = count, base, span
                result = replay(original, *case)
                if result != replay(compiled, *case) or result[1] != struct.pack('<I', span):
                    raise AssertionError(f'Heap scan differs for {case}')
                if result[0][0] != ENTRY + 33:
                    raise AssertionError(f'Heap scan did not fall through for {case}')
                cases += 1
    print(f'PASS: 33 exact heap scan bytes, {cases} shared-frame cases')


if __name__ == '__main__':
    main()
