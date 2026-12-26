"""Verify 287 and 387 infinity handling and the caller's x87 control word."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_FPCW, UC_X86_REG_FPSW,
)

from check_start_hook import image
from le_fixups import read_le_fixups
from verify_assembly_suite import ROUTINES
from verify_c_leaf import verify_leaf_relocations

STACK, STOP = 0x3ff000, 0x3fff00


def exercise(memory, entry, body, control, equal):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(entry, body)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 0xabcd0000 | control)
    compared = []

    def status(cpu, address, size, _data):
        if size != 2 or cpu.mem_read(address, size) != b'\xdf\xe0':
            return
        # Before FNSTSW AX, model a 287 comparison of infinities as equal.
        # The 387 case executes the emulator's unmodified comparison.
        flags = cpu.reg_read(UC_X86_REG_FPSW)
        compared.append(flags)
        if equal:
            cpu.reg_write(UC_X86_REG_FPSW, flags | 0x4000)

    cpu.hook_add(UC_HOOK_CODE, status, begin=entry, end=entry + len(body) - 1)
    cpu.emu_start(entry, STOP, count=40)
    assert len(compared) == 1 and not (compared[0] & 0x4000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert (cpu.reg_read(UC_X86_REG_EAX) & 0xffff00ff) == 0xabcd0000 | (2 if equal else 3)
    assert cpu.reg_read(UC_X86_REG_FPCW) == control


def check(executable, binary):
    memory = image(executable)
    (_, _, _, entry, size, fields), = [r for r in ROUTINES if r[0] == '__init_80x87']
    assert len(binary) == size == 39 and not fields
    assert binary == memory[entry:entry + size]
    verify_leaf_relocations(binary, fields, read_le_fixups(executable)['pointers'], entry)
    for body in (memory[entry:entry + size], binary):
        for control in (0x037f, 0x0e7f):
            for equal in (False, True):
                exercise(memory, entry, body, control, equal)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('binary', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.binary.read_bytes())
    print('PASS: 39 NASM bytes, no LE fixups, eight x87 comparison and control-word cases')
