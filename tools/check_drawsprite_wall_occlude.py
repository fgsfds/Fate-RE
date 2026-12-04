"""Verify wall-sprite occluder rejection, vertex load and cross products."""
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
    UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, SKIP, CLIP, STRADDLE = 0x4ea73, 0x4eea9, 0x4ed42, 0x4ebc4
ORDER, RECORD, WALL_FIRST, WALL_SECOND = 19, 43, 123, 177


def check(memory, sprite_columns, clip_columns, sprite_depth, clip_depth, wall, sprite):
    frame = bytearray((n * 7 + 61) & 255 for n in range(0xc8))
    left, right = sprite
    pack_into('<4i', frame, 0x50, right[1], right[0], left[1], left[0])
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_ECX, ORDER)
    for offset, value in (
        (0x1d5560 + 4 * ORDER, RECORD), (0x1c715c, sprite_columns[0]),
        (0x1c515c, sprite_columns[1]), (0x1c5160 + 4 * RECORD, clip_columns[0]),
        (0x1c3160 + 4 * RECORD, clip_columns[1]), (0x1cb15c, sprite_depth[0]),
        (0x1c915c, sprite_depth[1]), (0x1c7160 + 4 * RECORD, clip_depth[0]),
        (0x1c9160 + 4 * RECORD, clip_depth[1]),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.mem_write(DS + 0x1c2160 + 2 * RECORD, pack('<h', WALL_FIRST))
    cpu.mem_write(DS + 0x2310a0 + 32 * WALL_FIRST, pack('<iih', *wall[0], WALL_SECOND))
    cpu.mem_write(DS + 0x2310a0 + 32 * WALL_SECOND, pack('<ii', *wall[1]))

    def stop(emu, address, size, data):
        emu.emu_stop()

    for address in (SKIP, CLIP, STRADDLE):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=200)

    pack_into('<i', frame, 0x38, RECORD)
    destination, ebp = SKIP, None
    if sprite_columns[1] >= clip_columns[0] and sprite_columns[0] <= clip_columns[1]:
        pack_into('<ii', frame, 0x40, clip_columns[1], clip_columns[0])
        if max(sprite_depth) > min(clip_depth):
            destination = CLIP
            ebp = 0x80000000
            if min(sprite_depth) <= max(clip_depth):
                (x1, y1), (x2, y2) = wall

                def side(point):
                    x, y = point
                    return signed((y - y1) * (x2 - x1) - (x - x1) * (y2 - y1), 32)

                a, b = side(left), side(right)
                pack_into('<5i', frame, 0x24, y2, x2, y1, x1, a)
                ebp = (a + b) & MASK
                if (a < 0) != (b < 0):
                    destination, ebp = STRADDLE, b & MASK
    if cpu.reg_read(UC_X86_REG_EIP) != destination:
        raise AssertionError('Wrong occluder continuation')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong occluder stack pointer')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong occluder frame or guard')
    if ebp is not None and cpu.reg_read(UC_X86_REG_EBP) != ebp:
        raise AssertionError('Wrong occluder side or sentinel')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)

    wall = ((-7, 0), (13, 0))
    across = ((0, -2), (4, 5))
    cases = (
        ((2, 13), (14, 20), (-5, 17), (19, -20), wall, across),
        ((22, 32), (14, 21), (18, -4), (-19, 20), wall, across),
        ((2, 14), (14, 20), (-9, 18), (18, 20), wall, across),
        ((20, 29), (14, 20), (22, 21), (18, 20), wall, across),
        ((2, 17), (14, 20), (-9, 22), (18, -12), wall, across),
        ((2, 17), (14, 20), (23, 18), (18, -12), wall, ((3, 5), (-9, 2))),
        ((2, 17), (14, 20), (23, 18), (18, -12), wall, ((3, 0), (-9, 2))),
        ((2, 17), (14, 20), (12, 10), (8, 35), wall, ((3, -5), (-9, -2))),
        ((2, 17), (14, 20), (12, 10), (8, 35),
         ((-2147483648, 2147483647), (2147483647, -103)),
         ((2147483647, -2147483648), (-99, 12))),
    )
    for case in cases:
        check(memory, *case)

    mutations = ((0x4ea8e, 0x8d, 0), (0x4eae4, 0x8c, 2),
                 (0x4eb20, 0x40, 3), (0x4ebbb, 0x7d, 4))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated occluder code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
