"""Compare byte-fill alignment, rotation and tail behavior with the DOS code."""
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
    segments, _, externals, _, fixes = parsed_leaf_object(args.object.read_bytes())
    code = bytearray(segments[1]['data'])
    if (len(fixes) != 1 or not fixes[0].relative or fixes[0].width != 4
            or externals[fixes[0].target[1]] != 'fill_dword_pattern_'):
        raise ValueError('Unexpected compiler fixups')
    struct.pack_into('<i', code, fixes[0].offset, 0x130000 - (0x100000 + fixes[0].offset + 4))
    original = bytearray(image[0x883e0:0x883e0 + 49])
    if original[0x17] != 0xe8:
        raise ValueError('Unexpected original call')
    struct.pack_into('<i', original, 0x18, 0x130000 - (0x110000 + 0x1c))
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, 0x400000)
    machine.mem_write(0x100000, bytes(code))
    machine.mem_write(0x110000, bytes(original))
    machine.mem_write(0x130000, image[0x88417:0x88483])
    # The original dword helper is position-independent.
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                 r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)
    rng = random.Random(0x62de0)
    cases = 0
    for alignment in range(4):
        for count in range(129):
            for pattern in (0, 0xffffffff, 0x12345678, rng.getrandbits(32)):
                initial = [rng.getrandbits(32) for _ in registers]
                initial[0], initial[2], initial[3] = 0x180000 + alignment, count, pattern
                initial[7] = 0x3f0000
                memory = rng.randbytes(512)

                def run(entry):
                    machine.mem_write(0x180000, memory)
                    machine.mem_write(0x3f0000, struct.pack('<I', 0x120000))
                    for reg, value in zip(registers, initial):
                        machine.reg_write(reg, value)
                    machine.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
                    machine.emu_start(entry, 0x120000, count=4000)
                    # ECX and EDX are scratch in the declared C contract.
                    return (tuple(machine.reg_read(reg) for reg in registers
                                  if reg not in (r.UC_X86_REG_ECX, r.UC_X86_REG_EDX)),
                            bytes(machine.mem_read(0x180000, len(memory))))

                if run(0x100000) != run(0x110000):
                    raise ValueError(f'Byte fill mismatch: alignment={alignment}, count={count}')
                cases += 1
    print(f'PASS: {cases} byte fill comparisons')


if __name__ == '__main__':
    main()
