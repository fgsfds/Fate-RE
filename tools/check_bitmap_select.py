"""Check bitmap selector stores and their SS segment in the linked image."""
import argparse
import hashlib
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256

# The two code offsets are relative to the original CODE segment.
SELECTORS = (
    (0x991d1, 0x63b60, 0x63b6f),
    (0x991e8, 0x63b89, 0x63b95),
    (0x991ff, 0x63ba5, 0x63bab),
    (0x99216, 0x63bbb, 0x63bc1),
)


def descriptor(base, access):
    limit = 0xfffff
    value = ((limit & 0xffff) | ((base & 0xffff) << 16)
             | (((base >> 16) & 0xff) << 32) | (access << 40)
             | (((limit >> 16) & 15) << 48) | (0xcf << 48)
             | (((base >> 24) & 0xff) << 56))
    return value.to_bytes(8, 'little')


def check(image):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    for offset, masked, run in SELECTORS:
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0, 0x400000)
        u.mem_write(0x10000, image[offset:offset+23])
        gdt, data_base, stack_base = 0x300000, 0x100000, 0x200000
        for index, base, access in ((1, 0, 0x9b), (2, data_base, 0x93), (3, stack_base, 0x93)):
            u.mem_write(gdt+index*8, descriptor(base, access))
        u.reg_write(r.UC_X86_REG_GDTR, (0, gdt, 0x1f, 0))
        u.reg_write(r.UC_X86_REG_CS, 0x08)
        u.reg_write(r.UC_X86_REG_DS, 0x10)
        u.reg_write(r.UC_X86_REG_SS, 0x18)
        writes = []
        def record(cpu, access, address, size, value, user):
            writes.append((address, size, value))
        u.hook_add(UC_HOOK_MEM_WRITE, record)
        # Stop immediately before RET, which would require a caller stack.
        u.emu_start(0x10000, 0x10016, count=10)
        expected = [(stack_base+0x199ac, 4, masked), (stack_base+0x199b0, 4, run)]
        if writes != expected:
            raise AssertionError((hex(offset), writes, expected))
        if bytes(u.mem_read(data_base+0x199ac, 8)) != bytes(8):
            raise AssertionError('Selector wrote through DS')
    print('PASS: four bitmap selectors and SS-relative writes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    check(parser.parse_args().executable.read_bytes())
