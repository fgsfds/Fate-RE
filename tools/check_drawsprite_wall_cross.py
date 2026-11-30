"""Verify the wall-sprite segment intersection and clipping handoffs."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, CONTINUE = 0x4ebc4, 0x4ed42
SPRITE, WALL, HALF = DS + 0x1e4000, 41, 160


def i32(value):
    return signed(value, 32)


def divide(numerator, denominator):
    quotient = abs(numerator) // abs(denominator)
    if (numerator < 0) != (denominator < 0):
        quotient = -quotient
    if quotient != i32(quotient):
        raise ValueError('Test quotient overflows the original IDIV')
    return quotient


def check(memory, wall, sprite, origin, camera, facing, sectors, bounds):
    (x1, y1), (x2, y2) = wall
    (first_x, first_y), (last_x, last_y) = sprite
    dx, dy = i32(x2 - x1), i32(y2 - y1)
    frame = bytearray((n * 5 + 11) & 255 for n in range(0xc8))
    pack_into('<4i', frame, 0x24, y2, x2, y1, x1)
    pack_into('<2i', frame, 0x40, *bounds)
    pack_into('<4i', frame, 0x50, last_y, last_x, first_y, first_x)
    pack_into('<I', frame, 0x6c, SPRITE)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE, pack('<2i16xh', *origin, sectors[0]))
    cpu.mem_write(DS + 0x2310ac + 32 * WALL, pack('<h', sectors[1]))
    for offset, value in (
        (0x286ad0, camera[0]), (0x286ad4, camera[1]), (0x286ac8, facing[0]),
        (0x286af8, facing[1]), (0x286b08, HALF),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    for reg, value in (
        (UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, WALL * 32),
        (UC_X86_REG_EDX, dx), (UC_X86_REG_ESI, dy),
    ):
        cpu.reg_write(reg, value & MASK)

    def stop(emu, address, size, data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=CONTINUE, end=CONTINUE)
    cpu.emu_start(START, 0, count=200)

    sx, sy = i32(last_x - first_x), i32(last_y - first_y)
    partial = i32(sx * (y1 - first_y))
    side1 = i32(partial - (x1 - first_x) * sy)
    side2 = i32(sx * (y2 - first_y) - (x2 - first_x) * sy)
    pack_into('<i', frame, 0x34, side1)
    pack_into('<i', frame, 0x70, partial)
    if (side1 < 0) == (side2 < 0):
        expected = i32(-(side1 + side2))
    elif i32(dx * (origin[1] - y1)) == i32(dy * (origin[0] - x1)):
        expected = -2147483648 if sectors[0] == sectors[1] else 2147483647
    else:
        delta = i32(side1 - side2)
        yp_base = i32(y1 - camera[1])
        xp = i32(x1 - camera[0] + divide(dx * side1, delta))
        yp = i32(yp_base + divide(dy * side1, delta))
        pack_into('<i', frame, 0x70, yp_base)
        pack_into('<i', frame, 0x04, yp)
        depth = i32((xp * facing[0] + yp * facing[1]) >> 14)
        expected = 2147483647
        if depth > 0:
            projected = i32((yp * facing[0] - xp * facing[1]) >> 14)
            column = i32(HALF + divide(projected * HALF, depth) + (projected >= 0))
            if side1 < 0:
                pack_into('<i', frame, 0x44, max(column, bounds[1]))
            else:
                pack_into('<i', frame, 0x40, min(column, bounds[0]))
            expected = -2147483647
    if cpu.reg_read(UC_X86_REG_EIP) != CONTINUE:
        raise AssertionError('Wrong segment continuation')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong segment stack pointer')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong segment frame or guard')
    if cpu.reg_read(UC_X86_REG_EBP) != expected & MASK:
        raise AssertionError('Wrong segment side or sentinel')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)

    wall = ((30, -6), (30, 6))
    same = ((41, 8), (5, 8))
    cross = ((40, 0), (20, 0))
    front, back, wide = (16384, 0), (-16384, 0), (7999, 3203)
    cases = (
        (wall, same, (0, 0), (0, 0), front, (4, 4), (360, -2)),
        (wall, cross, (30, 23), (0, 0), front, (4, 4), (360, -2)),
        (wall, cross, (30, 23), (0, 0), front, (4, 5), (360, -2)),
        (wall, cross, (10, 20), (0, 0), front, (4, 5), (360, -2)),
        (wall, cross[::-1], (10, 20), (0, 0), front, (4, 4), (360, -2)),
        (wall, cross, (10, 20), (0, 0), back, (4, 4), (360, -2)),
        (wall, cross, (10, 20), (13, 15), wide, (4, 4), (70, 9)),
        (wall, cross[::-1], (10, 20), (13, -15), wide, (4, 5), (70, 9)),
        (((-30000, -8000), (64000, 64000)), ((24000, -24000), (-29000, 9000)),
         (987, 411), (-9134, -3461), (9193, 8771), (4, 5), (1, -8)),
    )
    for case in cases:
        check(memory, *case)

    mutations = ((0x4ec24, 0x7d, 0), (0x4ec64, 0x1a, 1),
                 (0x4ecdb, 0x7f, 3), (0x4ed18, 0x4d, 3))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated segment code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
