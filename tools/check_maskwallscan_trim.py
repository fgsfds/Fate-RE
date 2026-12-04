"""Verify the first visible masked-wall column and its destination."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

ENTRY, CONTINUE = 0x49379, 0x4958c
FRAME, FIRST, WINDOW_X = STACK - 0x70, 6, 37
LINEAR_BASE, PLANAR_BASE = 0x03c1a30b, 0x54a35582


def check(memory, planar, last, unavailable, view_offset):
    step = 4 if planar else 1
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 23 + 19) & 255 for index in range(0x70))
    for offset, value in ((0x20, FIRST), (0x28, last), (0x44, step)):
        pack_into('<i', frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(DS + 0x14003, bytes((planar,)))
    for offset, value in (
        (0x286b9c, WINDOW_X), (0x286ae8, view_offset),
        (0x286b4c, PLANAR_BASE), (0x286b74, LINEAR_BASE),
    ):
        cpu.mem_write(DS + offset, pack('<I', value & MASK))
    for x in range(FIRST, last + step + 1):
        upper = 51 if x in unavailable else -9
        cpu.mem_write(DS + 0x1f13a0 + 2 * (WINDOW_X + x), pack('<h', upper))
        cpu.mem_write(DS + 0x1f8020 + 2 * (WINDOW_X + x), pack('<h', -9))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(ENTRY, CONTINUE, count=350)

    x = next(x for x in range(FIRST, last + step + 1, step)
             if x not in unavailable or x > last)
    eax = (x + view_offset) >> 2 if planar else x + LINEAR_BASE
    destination = (eax + (PLANAR_BASE if planar else view_offset)) & MASK
    pack_into('<I', frame, 0x48, destination)
    pack_into('<I', frame, 0x50, x)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect masked-wall column or framebuffer state')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (CONTINUE, FRAME):
        raise AssertionError('Incorrect masked-wall prepass continuation')
    for reg, expected in (
        (UC_X86_REG_EAX, eax & MASK), (UC_X86_REG_EBX, last), (UC_X86_REG_EDX, destination),
    ):
        if cpu.reg_read(reg) != expected:
            raise AssertionError(f'Incorrect live register at masked-wall prepass end: {reg}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = (
        (0, 16, (), 24),
        (0, 16, (6, 7, 8), -7),
        (0, 8, (6, 7, 8, 9), 3),
        (1, 21, (6, 7, 10, 14), -27),
        (2, 8, (6, 10), 16),
        (1, 22, (), -17),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4939f, 0x7c, 0), (0x493a5, 0x7e, 2),
                 (0x493b8, 0x75, 5), (0x493cb, 0xe8, 5))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated masked-wall trim at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
