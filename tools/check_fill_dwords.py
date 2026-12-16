"""Compare the C dword fill draft with the original runtime primitive."""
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
    if fixups:
        raise ValueError('Unexpected compiler fixups')
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, 0x400000)
    machine.mem_write(0x100000, bytes(segments[1]['data']))
    machine.mem_write(0x110000, image[0x88417:0x88483])
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                 r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)
    rng = random.Random(0x62e17)
    cases = 0
    for alignment in range(0, 32, 4):
        for count in range(97):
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
                    machine.emu_start(entry, 0x120000, count=2000)
                     # ECX is scratch and the caller restores its saved count.
                    return (tuple(machine.reg_read(reg) for reg in registers if reg != r.UC_X86_REG_ECX),
                            bytes(machine.mem_read(0x180000, len(memory))))

                a, b = run(0x100000), run(0x110000)
                if a != b:
                    raise ValueError(f'Fill mismatch: alignment={alignment}, count={count}, registers={a[0]} vs {b[0]}, memory_equal={a[1] == b[1]}')
                cases += 1
    print(f'PASS: {cases} dword fill comparisons')


if __name__ == '__main__':
    main()
