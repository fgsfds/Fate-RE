"""Compile and compare the non-production C model of float widening."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import shutil
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups
from restoration_build import ROOT, TOOLS, Unit, run_compiler_batch, tool_identity


def check(executable):
    image = Path(executable).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference')
    stage = ROOT / 'work/float-widen-model'
    stage.mkdir(parents=True, exist_ok=True)
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    tool_identity(compiler, dosbox, '105')
    for name in ('wcc386.exe', 'w32run.exe'):
        shutil.copyfile(compiler / name, stage / name)
    shutil.copyfile(TOOLS / 'tests/fixtures/float_widen_model.c', stage / 'widen.c')
    run_compiler_batch(stage, [Unit('runtime/widen', 'widen')], dosbox)
    blob = (stage / 'widen.obj').read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'widen_model_')] or read_fixups(blob):
        raise ValueError('Unexpected model object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image[0x99584:0x99584 + 86])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = tuple(getattr(r, 'UC_X86_REG_' + name)
                 for name in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP'))

    def run(entry, bits, seed):
        values = [bits, seed, 0x120004, 0x120000, seed ^ 0x12345678,
                  seed ^ 0x87654321, seed ^ 0xfeedface]
        if entry == 0x100000:
            values[2] = seed
        for reg, value in zip(regs, values):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.mem_write(0x120000, bytes(8))
        cpu.emu_start(entry, 0x130000, count=1000)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004):
            raise AssertionError('Unexpected widening return')
        if entry == 0x100000:
            if cpu.reg_read(r.UC_X86_REG_ECX) != seed:
                raise AssertionError('Original changed ECX')
            return cpu.reg_read(regs[0]), cpu.reg_read(regs[3])
        return struct.unpack('<II', cpu.mem_read(0x120000, 8))

    rng = random.Random(0x73f84)
    cases = [sign | exponent << 23 | mantissa
             for sign in (0, 0x80000000) for exponent in range(256)
             for mantissa in (0, 1, 2, 3, 4, 7, 8, 0x3fffff, 0x400000, 0x7fffff)]
    cases.extend(rng.getrandbits(32) for _ in range(100000))
    for bits in cases:
        seed = rng.getrandbits(32)
        if run(0x100000, bits, seed) != run(0x110000, bits, seed):
            raise AssertionError(f'Widening differs for {bits:08x}')
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable)} widening comparisons')
