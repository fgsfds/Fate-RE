"""Compare compiled field readers with original instructions and register state."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

import capstone
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from extended_more_field_placements import LOADS
from match_objects import read_object
from omf_fixups import read_fixups


def check(reference, build):
    image = reference.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference')
    objects = {}
    for name in {row[1] for row in LOADS}:
        blob = (build / (name + '.obj')).read_bytes()
        segments, publics = read_object(blob)
        if read_fixups(blob):
            raise ValueError('Unexpected reader fixups')
        objects[name] = (bytes(segments[1]['data']), {n: o for _, o, n in publics})
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    regs = ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp')
    ids = [getattr(r, 'UC_X86_REG_' + n.upper()) for n in regs]
    rng = random.Random(0x87)
    cases = 0
    for public, obj, size, _, sites in LOADS:
        code, offsets = objects[obj]
        cpu.mem_write(0x110000, code)
        cpu.ctl_remove_cache(0x110000, 0x110000 + len(code))
        for raw in sites:
            ins = next(decoder.disasm(image[raw:raw + size], raw))
            if ins.size != size or ins.mnemonic != 'mov' or len(ins.operands) != 2:
                raise ValueError('Unexpected reference instruction')
            base = ins.reg_name(ins.operands[1].mem.base)
            base_index = regs.index(base)
            cpu.mem_write(0x100000, image[raw:raw + size])
            cpu.ctl_remove_cache(0x100000, 0x100100)
            for _ in range(64):
                initial = [rng.getrandbits(32) for _ in ids]
                initial[base_index] = 0x120000
                cpu.mem_write(0x120000, rng.randbytes(16))

                def run(entry, stop, returning):
                    for reg, value in zip(ids, initial):
                        cpu.reg_write(reg, value)
                    cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
                    cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
                    cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
                    cpu.emu_start(entry, stop, count=10)
                    if (cpu.reg_read(r.UC_X86_REG_EIP) != stop or
                            cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f000 + 4 * returning):
                        raise AssertionError('Unexpected reader return')
                    return tuple(cpu.reg_read(reg) for reg in ids) + (cpu.reg_read(r.UC_X86_REG_EFLAGS),)

                if run(0x100000, 0x100000 + size, False) != run(0x110000 + offsets[public], 0x130000, True):
                    raise AssertionError(f'Field reader differs at {raw:#x}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.reference, args.build)} extended field comparisons')
