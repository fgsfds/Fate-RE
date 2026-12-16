"""Verify heap segment-limit updates with modeled protected-mode descriptors."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import DATA_OFFSETS, bind_leaf_details

ENTRY, GDT = 0x6558b, 0x180000


def descriptor(limit, pages):
    return bytes((limit & 255, (limit >> 8) & 255, 0, 0, 0, 0x93,
                  ((limit >> 16) & 15) | 0x40 | (0x80 if pages else 0), 0))


def replay(code, extender, flags, limit, pages):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(ENTRY, bytes(code))
    cpu.mem_write(GDT + 16, descriptor(limit, pages))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x17, 0))
    cpu.reg_write(r.UC_X86_REG_DS, 0x10)
    cpu.mem_write(DATA_OFFSETS['_dos_extender_type'], bytes((extender,)))
    cpu.mem_write(DATA_OFFSETS['_extender_flags'], bytes((flags,)))
    cpu.mem_write(DATA_OFFSETS['_memory_limit'], struct.pack('<I', 0x12345678))
    cpu.reg_write(r.UC_X86_REG_EAX, 0xabcdef01)
    cpu.reg_write(r.UC_X86_REG_EBX, 0x87654321)
    cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
    cpu.emu_start(ENTRY, ENTRY + len(code), count=1000)
    result = struct.unpack('<I', cpu.mem_read(DATA_OFFSETS['_memory_limit'], 4))[0]
    return (result, cpu.reg_read(r.UC_X86_REG_EAX), cpu.reg_read(r.UC_X86_REG_EBX),
            cpu.reg_read(r.UC_X86_REG_EFLAGS), cpu.reg_read(r.UC_X86_REG_EIP))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    original = image[0x8ab8b:0x8ab8b + 38]
    compiled, _ = bind_leaf_details(args.object.read_bytes(), 'update_segment_limit_',
                                    DATA_OFFSETS, address=ENTRY)
    if compiled != original:
        raise ValueError('Placed segment-limit bytes differ')
    cases = 0
    for extender in range(11):
        for flags in (0, 1):
            for limit in (0x23456, 0xabcde, 0xfffff):
                for pages in (False, True):
                    case = extender, flags, limit, pages
                    result = replay(original, *case)
                    expected = (((limit << 12 | 0xfff) + 1 if pages else limit + 1) & 0xffffffff
                                if 2 <= extender <= 8 and not flags else 0x12345678)
                    if result != replay(compiled, *case) or result[0] != expected or result[-1] != ENTRY + 38:
                        raise AssertionError(f'Segment limit differs for {case}: {result}')
                    cases += 1
    print(f'PASS: 38 exact segment-limit bytes, {cases} descriptor cases')


if __name__ == '__main__':
    main()
