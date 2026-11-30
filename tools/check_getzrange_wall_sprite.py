"""Check wall-aligned sprite segments and their vertical collision bounds."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME, START, DONE = STACK - 0xd4, 0x56898, 0x56df3
SPRITE = DS + 0x2040a0 + 44 * 33
HEIGHT, WIDTH, ANIMATION, SINE = (DS + x for x in (0x1f4020, 0x1f2020, 0x1ed3a0, 0x2300a0))
BOXLINE, TILE, X, Y, Z, X_OFFSET, X_REPEAT, Y_REPEAT = 0x4c1b2, 97, -71, 117, 5000, -5, 22, 16
TILE_WIDTH, TILE_HEIGHT, QUERY_X, QUERY_Y, DISTANCE = 71, 13, -61, 42, 39
MASK = 0xffffffff


def check(memory, flags, angle, x_offset, z_offset, sine_x, sine_y, hit):
    frame = bytearray(b'\xa3' * 0xb0)
    for off, value in ((4, QUERY_Y), (8, QUERY_X), (0x70, X), (0x7c, flags), (0xa8, DISTANCE)):
        pack_into('<i', frame, off, value)
    frame[0x84] = 0
    sprite = bytearray(44)
    pack_into('<iiihh', sprite, 0, X, Y, Z, flags, TILE)
    pack_into('<BBb', sprite, 0x14, X_REPEAT, Y_REPEAT, X_OFFSET)
    pack_into('<h', sprite, 0x1c, angle)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for addr, data in (
        (FRAME, bytes(frame)), (SPRITE, bytes(sprite)), (HEIGHT + 2 * TILE, pack('<h', TILE_HEIGHT)),
        (WIDTH + 2 * TILE, pack('<h', TILE_WIDTH)),
        (ANIMATION + 4 * TILE, pack('<I', (x_offset & 255) << 8 | (z_offset & 255) << 16)),
        (SINE + 2 * (angle & 2047), pack('<h', sine_x)),
        (SINE + 2 * ((angle + 1536) & 2047), pack('<h', sine_y)),
    ):
        cpu.mem_write(addr, data)
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_EBP, SPRITE), (UC_X86_REG_ECX, Y)):
        cpu.reg_write(reg, value & MASK)
    calls = []

    def boxline(emu, _pc, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, x2, y2, dist = unpack('<4I', emu.mem_read(sp, 16))
        args = tuple(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        calls.append((*args, x2, y2, dist, ret))
        emu.reg_write(UC_X86_REG_EAX, int(hit))
        emu.reg_write(UC_X86_REG_ESP, sp + 16)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, boxline, begin=BOXLINE, end=BOXLINE)
    cpu.emu_start(START, DONE, count=180)
    center = (TILE_WIDTH >> 1) + (-1 if flags & 4 else 1) * (x_offset + X_OFFSET)
    bx, by = sine_x * X_REPEAT, sine_y * X_REPEAT
    x1, y1 = X - (bx * center >> 16), Y - (by * center >> 16)
    x2, y2 = x1 + (bx * TILE_WIDTH >> 16), y1 + (by * TILE_WIDTH >> 16)
    expected = tuple(value & MASK for value in (QUERY_X, QUERY_Y, x1, y1, x2, y2, DISTANCE + 1, 0x5698a))
    if calls != [expected]:
        raise AssertionError(f'Wrong wall sprite segment {calls!r}')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (DONE, FRAME):
        raise AssertionError('Wrong wall sprite continuation')
    if cpu.mem_read(FRAME + 0x84, 1)[0] != hit:
        raise AssertionError('Wrong wall sprite overlap')
    if hit:
        half = TILE_HEIGHT * Y_REPEAT * 2
        lower = Z + (half if flags & 128 else 0) - z_offset * Y_REPEAT * 4
        if unpack('<2i', cpu.mem_read(FRAME + 0x28, 8)) != (lower - 2 * half, lower):
            raise AssertionError('Wrong wall sprite Z limits')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((16, 311, 7, 0, -9000, 13000, False), (20, -9, -8, -3, 11000, -8000, True),
             (144, 923, 4, 5, -12133, -9254, True), (148, 311, 7, 0, 15001, 793, True))
    for case in cases:
        check(memory, *case)
    mutations = ((0x568c2, 0x7f, 1), (0x5698d, 0x85, 0), (0x569be, 0x75, 2), (0x56a09, 2, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated wall sprite range at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
