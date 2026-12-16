"""Compare patterned planar byte passes, including VGA writes and memory."""
import argparse
import hashlib
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_INSN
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
    segments, _, _, _, fixes = parsed_leaf_object(args.object.read_bytes())
    code = bytearray(segments[1]['data'])
    if {f.offset for f in fixes} != {18}:
        raise ValueError('Unexpected compiler fixups')
    struct.pack_into('<I', code, 18, 0x16c95)
    original = image[0x97b92:0x97bc9] + b'\xc3'
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI,
                 r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, 0x200000)
    machine.mem_write(0x100000, bytes(code))
    machine.mem_write(0x110000, original)
    writes = []
    machine.hook_add(UC_HOOK_INSN, lambda uc, port, size, value, _: writes.append(
        (port, size, value)), None, 1, 0, r.UC_X86_INS_OUT)
    rng = random.Random(0x3ce)
    cases = 0
    for mode in (0, 1, 0x100, 0xffff):
        for pixels in list(range(17)) + [rng.randrange(129) for _ in range(48)]:
            initial = [rng.getrandbits(32) for _ in registers]
            initial[3] = (initial[3] & 0xffff0000) | 0x3cf
            initial[5], initial[6], initial[7] = 0x180000, pixels, 0x1f0000
            memory = rng.randbytes(32)

            def run(entry):
                writes.clear()
                machine.mem_write(0x16c95, struct.pack('<H', mode))
                machine.mem_write(0x180000, memory)
                machine.mem_write(0x1f0000, struct.pack('<I', 0x120000))
                for reg, value in zip(registers, initial):
                    machine.reg_write(reg, value)
                machine.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
                machine.emu_start(entry, 0x120000, count=1000)
                # The following tail masks EBP, replacing the loop flags.
                return (tuple(machine.reg_read(reg) for reg in registers),
                        machine.reg_read(r.UC_X86_REG_EIP), tuple(writes),
                        bytes(machine.mem_read(0x180000, len(memory))))

            if run(0x100000) != run(0x110000):
                raise ValueError(f'Patterned pass differs for mode={mode}, pixels={pixels}')
            cases += 1
    print(f'PASS: {cases} patterned whole-byte comparisons')


if __name__ == '__main__':
    main()
