"""Compare the compiled CGA row steps with the pinned original instructions."""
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
    segments, publics, *_ = parsed_leaf_object(args.object.read_bytes())
    code = bytes(segments[1]['data'])
    entries = {name: offset for segment, offset, name in publics if segment == 1}
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                 r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)
    rng = random.Random(0xc6a)
    offsets = [0, 1, 0x1faf, 0x1fb0, 0x1fff, 0x2000, 0x3fff, 0x7fff,
               0x8000, 0x9fff, 0xa000, 0xffff]
    offsets += [rng.randrange(65536) for _ in range(1024)]
    for name, raw in (('step_cga_up_', 0x97408), ('step_cga_up_alternate_', 0x97428)):
        machine = Uc(UC_ARCH_X86, UC_MODE_32)
        machine.mem_map(0x100000, 0x30000)
        machine.mem_write(0x100000, code)
        machine.mem_write(0x110000, image[raw:raw+31])
        stop, stack = 0x120000, 0x12f000

        def run(entry, initial):
            machine.mem_write(stack, struct.pack('<I', stop))
            for reg, value in zip(registers, initial):
                machine.reg_write(reg, value)
            machine.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
            machine.emu_start(entry, stop, count=100)
            return tuple(machine.reg_read(reg) for reg in registers) + (
                machine.reg_read(r.UC_X86_REG_EFLAGS) & 0x8c5,
                machine.reg_read(r.UC_X86_REG_EIP))

        for low in offsets:
            initial = [rng.getrandbits(32) for _ in registers]
            initial[5] = (initial[5] & 0xffff0000) | low
            initial[7] = stack
            if run(0x100000 + entries[name], initial) != run(0x110000, initial):
                raise ValueError(f'{name}: mismatch at EDI={initial[5]:08x}')
    print(f'PASS: {len(offsets) * 2} CGA row-step comparisons')


if __name__ == '__main__':
    main()
