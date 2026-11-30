"""Verify the single-column masked-wall clipping and its branch destinations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

ENTRY, DRAW, SKIP = 0x493ec, 0x4945c, 0x49575
FRAME, COLUMN, WINDOW_X = STACK - 0x70, 13, 71
UPPER, LOWER = DS + 0x1e4300, DS + 0x1e4400


def check(memory, viewport, sprite, window_y):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 11 + 7) & 255 for index in range(0x70))
    for offset, value in ((0x3c, UPPER), (0x40, LOWER), (0x50, COLUMN)):
        pack_into('<I', frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    for address, value in ((DS + 0x286b9c, WINDOW_X), (DS + 0x286b94, window_y)):
        cpu.mem_write(address, pack('<i', value))
    for address, value in (
        (DS + 0x1f13a0 + 2 * (COLUMN + WINDOW_X), viewport[0]),
        (DS + 0x1f8020 + 2 * (COLUMN + WINDOW_X), viewport[1]),
        (UPPER + 2 * COLUMN, sprite[0]), (LOWER + 2 * COLUMN, sprite[1]),
    ):
        cpu.mem_write(address, pack('<h', value))
    cpu.reg_write(UC_X86_REG_EAX, COLUMN)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    for address in (DRAW, SKIP):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.emu_start(ENTRY, 0, count=100)

    top, bottom = max(viewport[0] - window_y, sprite[0]), min(viewport[1] - window_y, sprite[1])
    pack_into('<i', frame, 0, top)
    pack_into('<i', frame, 0x10, bottom)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect masked-wall clip bounds')
    expected = (DRAW if top < bottom else SKIP, FRAME, bottom & MASK, top & MASK)
    regs = (UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EDX)
    if tuple(cpu.reg_read(reg) for reg in regs) != expected:
        raise AssertionError('Incorrect masked-wall clip continuation')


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
        ((-15, 230), (9, 211), 8),
        ((10, 79), (-98, 89), -3),
        ((10, 31), (11, 45), 20),
        ((25, 62), (-1, 50), 1),
        ((-32768, 32767), (-32110, 32220), -77),
        ((0, 203), (9, 3), -2),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x49415, 0x7f, 0), (0x49449, 0x7d, 1), (0x49457, 0x8c, 2))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated column clipping at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
