"""Verify flat, sloped, parallax, and fully clipped bunch-plane selection."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

CEILING, FLOOR, WALLS = 0x456c8, 0x45cec, 0x46326
SLOPE, FLAT_CEILING, FLAT_FLOOR = 0x5f1f8, 0x478b5, 0x47f0c
PARALLAX_CEILING, PARALLAX_FLOOR = 0x45743, 0x45d7e
FRAME, BUNCH, FIRST, LAST = STACK - 0x74, 13, 7, 19
LEFT, RIGHT = 18, 252


def check(memory, floor, flags, mask, sector):
    frame = bytearray((i * 23 + 19) & 255 for i in range(0x74))
    pack_into('<i', frame, 0, BUNCH)
    pack_into('<I', frame, 0x1c, 0xdf030000 | (sector & 65535))
    frame[0x48] = mask
    frame[0x4c if floor else 0x58] = flags
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    for addr, fmt, value in (
        (0x1d7560 + 2 * BUNCH, '<h', FIRST), (0x1d9560 + 2 * BUNCH, '<h', LAST),
        (0x1c5160 + 4 * FIRST, '<i', LEFT), (0x1c3160 + 4 * LAST, '<i', RIGHT),
    ):
        cpu.mem_write(DS + addr, pack(fmt, value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def stub(emu, target, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        args = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX))
        if target == SLOPE:
            args += (emu.reg_read(UC_X86_REG_ECX),)
        calls.append((target, sp, ret, args))
        emu.reg_write(UC_X86_REG_ESP, sp+4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for target in (SLOPE, FLAT_CEILING, FLAT_FLOOR):
        cpu.hook_add(UC_HOOK_CODE, stub, begin=target, end=target)
    after = WALLS if floor else FLOOR
    parallax = PARALLAX_FLOOR if floor else PARALLAX_CEILING
    for stop in (after, parallax):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=stop, end=stop)
    cpu.emu_start(FLOOR if floor else CEILING, 0, count=140)

    expect, continuation = [], after
    args = (LEFT, RIGHT, sector & 0xffffffff)
    if floor and mask & 12 == 12:
        pass
    elif flags & 3 == 2:
        expect.append((SLOPE, FRAME-4, 0x45d3f if floor else 0x45704, (*args, int(floor))))
    elif flags & 1:
        continuation = parallax
    else:
        expect.append((FLAT_FLOOR if floor else FLAT_CEILING, FRAME-4, 0x45d79 if floor else 0x4573e, args))
    if calls != expect:
        raise AssertionError(f'Wrong plane renderer calls: {calls!r}')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Plane dispatch modified the bunch frame')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (continuation, FRAME):
        raise AssertionError('Wrong bunch plane continuation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((False, 0x72, 0, 29), (False, 0x83, 0, 17), (False, 0x60, 0, -3),
             (True, 0x12, 8, 31), (True, 0x21, 7, 89), (True, 0x80, 11, 13), (True, 2, 0x9c, 32))
    for case in cases:
        check(memory, *case)
    mutations = ((0x456d9, 3, 0), (0x45716, 0x74, 1), (0x45d1a, 0, 3), (0x45cfb, 0x85, 6))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated bunch plane selection at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
