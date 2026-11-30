"""Check one-sided floor sprites and their first projected corner inputs."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME, START, EARLY, CORNER = STACK - 0xd4, 0x56a1c, 0x56e51, 0x56b4f
SPRITE, WIDTH, HEIGHT, ANIMATION, SINE = (
    DS + x for x in (0x2040a0 + 44 * 58, 0x1f2020, 0x1f4020, 0x1ed3a0, 0x2300a0)
)
TILE, ANGLE, Z = 97, 876, 5000
W, H, X_REPEAT, Y_REPEAT, SPRITE_XOFF, SPRITE_YOFF = 71, 19, 7, 11, -4, 19
SIN, COS, DWORD = -11003, 12923, 0xffffffff


def check(memory, flags, query_z, x_offset, y_offset):
    frame, sprite = bytearray(b'\x98' * 0xb0), bytearray(44)
    pack_into('<i', frame, 0, query_z)
    pack_into('<i', frame, 0x7c, flags)
    pack_into('<ihh', sprite, 8, Z, flags, TILE)
    pack_into('<BBbb', sprite, 0x14, X_REPEAT, Y_REPEAT, SPRITE_XOFF, SPRITE_YOFF)
    pack_into('<h', sprite, 0x1c, ANGLE)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for addr, data in (
        (FRAME, bytes(frame)), (SPRITE, bytes(sprite)), (WIDTH + 2 * TILE, pack('<h', W)),
        (HEIGHT + 2 * TILE, pack('<h', H)), (SINE + 2 * ANGLE, pack('<h', SIN)),
        (SINE + 2 * ((ANGLE + 512) & 2047), pack('<h', COS)),
        (ANIMATION + 4 * TILE, pack('<I', ((x_offset & 255) << 8) | ((y_offset & 255) << 16))),
    ):
        cpu.mem_write(addr, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    stops = []

    def stop(emu, address, _size, _data):
        stops.append(address)
        emu.emu_stop()

    for addr in (EARLY, CORNER):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(START, 0, count=160)
    hidden = flags & 64 and ((query_z > Z) == (not flags & 8))
    if stops != [EARLY if hidden else CORNER] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError('Wrong floor sprite side decision or continuation')
    if unpack('<2i', cpu.mem_read(FRAME + 0x28, 8)) != (Z, Z):
        raise AssertionError('Wrong floor sprite plane')
    if hidden:
        return
    x = (-1 if flags & 4 else 1) * (x_offset + SPRITE_XOFF)
    y = (-1 if flags & 8 else 1) * (y_offset + SPRITE_YOFF)
    basis_x, basis_y = X_REPEAT * ((W >> 1) + x), Y_REPEAT * ((H >> 1) + y)
    for offset, value in ((0xc, Y_REPEAT), (0x10, X_REPEAT), (0x14, H), (0x18, W), (0x1c, SIN),
                          (0x20, COS), (0x24, ANGLE), (0x3c, basis_x), (0x40, y_offset & 255),
                          (0x6c, basis_y)):
        if unpack('<i', cpu.mem_read(FRAME + offset, 4))[0] != value:
            raise AssertionError(f'Wrong floor sprite corner data at {offset:#x}')
    regs = tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESI,
                                              UC_X86_REG_EDI, UC_X86_REG_EIP))
    if regs != tuple(value & DWORD for value in (SIN, basis_x, COS, basis_y, CORNER)):
        raise AssertionError('Wrong floor sprite first corner operands')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((0x20, Z + 100, 5, 2), (0x60, Z + 100, 0, 0), (0x60, Z, -22, 7),
             (0x68, Z - 100, 5, -3), (0x68, Z + 100, -80, 7),
             (0x2c, Z + 20, -17, -34))
    for case in cases:
        check(memory, *case)
    mutations = ((0x56a32, 0x75, 1), (0x56ab4, 0x7f, 5), (0x56ac4, 0x7f, 5), (0x56ad2, 1, 0))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated floor sprite at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
