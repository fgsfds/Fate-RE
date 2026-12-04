"""Check floor-sprite culling, texture flips, tile sizing and view rotation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, ACCEPTED, REJECTED = 0x4ef6f, 0x4f05a, 0x50266
SPRITE, TILE = DS + 0x1e4300, 1577
DEPTH, SIDE = DS + 0x199130, DS + 0x1990b0


def i32(value):
    return signed(value, 32)


def check(memory, orientation, face_flags, flips, origin, tile, sprite, camera, facing, dimensions):
    frame = bytearray((n * 9 + 33) & 255 for n in range(0xc8))
    pack_into('<I', frame, 0x64, flips)
    pack_into('<I', frame, 0x6c, SPRITE)
    pack_into('<i', frame, 0xb0, origin[1])
    pack_into('<h', frame, 0xbc, tile)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE, pack('<3i', *sprite))
    cpu.mem_write(DS + 0x1f2020 + 2 * tile, pack('<h', dimensions[0]))
    cpu.mem_write(DS + 0x1f4020 + 2 * tile, pack('<h', dimensions[1]))
    for offset, value in (
        (0x286ad0, camera[0]), (0x286ad4, camera[1]), (0x286ad8, camera[2]),
        (0x286ac8, facing[0]), (0x286af8, facing[1]),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    depth, side = 0x44731185, 0x38ac1026
    cpu.mem_write(DEPTH, pack('<I', depth))
    cpu.mem_write(SIDE, pack('<I', side))
    for reg, value in (
        (UC_X86_REG_EAX, orientation), (UC_X86_REG_ECX, face_flags << 8 | 0x61),
        (UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, origin[0]),
    ):
        cpu.reg_write(reg, value & MASK)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for pc in (ACCEPTED, REJECTED):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=pc, end=pc)
    cpu.emu_start(START, 0, count=160)
    x_offset, y_offset = origin
    blocked_side = (camera[2] > sprite[2]) == (not face_flags & 8)
    rejected = orientation != 32 or (face_flags & 0x40 and blocked_side)
    if not rejected:
        if flips & 4:
            x_offset = i32(-x_offset)
        if flips & 8:
            y_offset = i32(-y_offset)
        x, y = i32(sprite[0] - camera[0]), i32(sprite[1] - camera[1])
        depth = ((x * facing[0] + y * facing[1]) >> 10) & MASK
        side = ((y * facing[0] + x * i32(-facing[1])) >> 10) & MASK
        pack_into('<i', frame, 0x1c, x)
        pack_into('<i', frame, 0x60, dimensions[0])
        pack_into('<i', frame, 0x9c, dimensions[1])
        pack_into('<i', frame, 0xb0, y_offset)
    if cpu.reg_read(UC_X86_REG_EIP) != (REJECTED if rejected else ACCEPTED):
        raise AssertionError('Wrong floor sprite disposition')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong floor sprite stack pointer')
    if cpu.reg_read(UC_X86_REG_EBP) != x_offset & MASK:
        raise AssertionError('Wrong floor sprite X flip')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong floor sprite frame or guard')
    for address, expected in ((DEPTH, depth), (SIDE, side)):
        if cpu.mem_read(address, 4) != pack('<I', expected):
            raise AssertionError('Wrong camera-space coordinate')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    origin = (-21, 16)
    sprite = (5731, -893, 2033)
    camera = (0, 16, 2987)
    facing = (7371, -10087)
    dims = (85, 93)
    cases = (
        (16, 0, 0, origin, TILE, sprite, camera, facing, dims),
        (32, 0, 4, origin, TILE, sprite, camera, facing, dims),
        (32, 0x40, 8, origin, TILE, sprite, camera, facing, dims),
        (32, 0x48, 8, origin, TILE, sprite, camera, facing, dims),
        (32, 0x40, 12, origin, TILE, sprite, (15, 41, 2033), facing, dims),
        (32, 0x48, 12, origin, TILE, sprite, (15, 41, 2033), facing, dims),
        (32, 0, 0x9000000c, (-2147483648, -2147483648), -47,
         (2147483647, -2147483648, 999), (-10000, 208, 91), (13100, -3322), (-17, 83)),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4ef73, 0x84, 1), (0x4ef7b, 0x75, 2),
                 (0x4efb3, 0xd5, 1), (0x4f029, 0x0b, 3))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor sprite code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
