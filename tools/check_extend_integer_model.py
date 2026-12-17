"""Compare the privately compiled integer conversion model with the demo."""
import argparse
import csv
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups
from restoration_build import ROOT, TOOLS, Unit, digest, run_compiler_batch, tool_identity


def compile_model():
    if os.name == 'nt':
        processes = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], check=True,
                                   capture_output=True, text=True,
                                   creationflags=subprocess.CREATE_NO_WINDOW).stdout
        if any(row and row[0].lower().startswith('dosbox') for row in csv.reader(processes.splitlines())):
            raise RuntimeError('A DOSBox process is already running')
    stage = ROOT / 'work/extend-integer-model'
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    tool_identity(compiler, dosbox, '105')
    stage.mkdir(parents=True, exist_ok=True)
    for name in ('wcc386.exe', 'w32run.exe'):
        shutil.copy2(compiler / name, stage / name)
    shutil.copy2(TOOLS / 'tests/fixtures/extend_integer_model.c', stage / 'intmodel.c')
    run_compiler_batch(stage, [Unit('runtime/intmodel', 'intmodel')], dosbox)
    return stage / 'intmodel.obj'


def check(image, obj):
    if digest(image) != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = obj.read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'extend_integer_model_')] or read_fixups(blob):
        raise ValueError('Unexpected model object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x100000, image.read_bytes()[0x8f192:0x8f1d8])
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = [getattr(r, 'UC_X86_REG_' + name) for name in
            ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP')]

    def run(entry, bits, seed):
        values = [bits, seed, seed ^ 0x12345678, 0x120000,
                  seed ^ 0x87654321, seed ^ 0xfeedface, seed ^ 0xabcdef01]
        for reg, value in zip(regs, values):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
        cpu.mem_write(0x13f000, struct.pack('<I', 0x130000))
        cpu.mem_write(0x120000, bytes([0xa5]) * 16)
        cpu.emu_start(entry, 0x130000, count=1000)
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004):
            raise AssertionError('Invalid return')
        result = [cpu.reg_read(reg) for reg in regs]
        if any(result[i] != values[i] for i in (1, 2, 4, 5, 6)):
            raise AssertionError('Preserved register changed')
        return result[0], bytes(cpu.mem_read(0x120000, 16))

    rng = random.Random(0x87)
    cases = [0, 0x80000000, 0x7fffffff, 0xffffffff]
    cases += [((1 << bit) + delta) & 0xffffffff for bit in range(32)
              for delta in (-1, 0, 1)]
    cases += [rng.getrandbits(32) for _ in range(20000)]
    for bits in cases:
        seed = rng.getrandbits(32)
        original, model = run(0x100000, bits, seed), run(0x110000, bits, seed)
        if original != model:
            raise AssertionError(f'Mismatch for {bits:#x}: {original!r} != {model!r}')
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--object', type=Path, help='Use an already compiled model')
    args = parser.parse_args()
    if digest(args.reference) != TARGET_SHA256:
        parser.error('Unexpected reference executable')
    print(f'PASS: {check(args.reference, args.object or compile_model())} integer conversions')
