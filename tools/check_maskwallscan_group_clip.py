"""Verify four masked-wall lanes, including clipped lanes and texture coefficients."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, CONTINUE = 0x495aa, 0x496e7
FRAME, FIRST, WINDOW_X, PICTURE = STACK - 0x70, 11, 54, 75
UPPER, LOWER = DS + 0x1e4300, DS + 0x1e4400
DEPTH, TEXTURE, TILE_BASE = DS + 0x1e4500, DS + 0x1e4600, DS + 0x160000
X_VALUES, Z_VALUES = (-19, 88, 112, 5), (32909, -183343, 77829, 130919)


def check(memory, step, window_y, width, height, mask, shift, sprite, viewport, *, opaque=False):
    distance = step * 3
    entry, continuation = (0x4897c, 0x48aac) if opaque else (ENTRY, CONTINUE)
    upper_base, lower_base = (0x19e6e0, 0x1a7ce0) if opaque else (0x1f13a0, 0x1f8020)
    clip_x, clip_y = (0, 0) if opaque else (WINDOW_X, window_y)
    lane_register, column_register = (UC_X86_REG_EBX, UC_X86_REG_EDI) if opaque else (UC_X86_REG_EDI, UC_X86_REG_EBX)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 17 + 13) & 255 for index in range(0x7c))
    for offset, value in (
        (0x34, shift), (0x38, mask), (0x3c, UPPER), (0x40, LOWER), (0x44, step),
        (0x4c, height), (0x54, width), (0x74, DEPTH), (0x78, TEXTURE),
    ):
        pack_into('<I', frame, offset, value & MASK)
    cpu.mem_write(FRAME, bytes(frame))
    pan, scale, horizon, z = 5, -314159, 29, 977
    for offset, value in (
        (0x286b9c, WINDOW_X), (0x286b94, window_y), (0x286abc, pan),
        (0x286ab4, scale), (0x286ae4, horizon), (0x286a8c, z), (0x1ffca0 + 4 * PICTURE, TILE_BASE),
    ):
        cpu.mem_write(DS + offset, pack('<I', value & MASK))
    cpu.mem_write(DS + 0x289144, pack('<h', PICTURE))
    cpu.mem_write(DS + 0x14029, bytes(1 << i for i in range(8)))
    arrays = {offset: [0x593751a1 + i for i in range(4)] for offset in (0x199040, 0x199020, 0x199030)}
    for offset, values in arrays.items():
        cpu.mem_write(DS + offset, pack('<4I', *values))
    for lane in range(4):
        x = FIRST + lane * step
        for address, value in (
            (DS + upper_base + 2 * (x + clip_x), viewport[lane][0]),
            (DS + lower_base + 2 * (x + clip_x), viewport[lane][1]),
            (UPPER + x * 2, sprite[lane][0]), (LOWER + x * 2, sprite[lane][1]),
        ):
            cpu.mem_write(address, pack('<h', value))
        cpu.mem_write(DEPTH + 4 * x, pack('<i', Z_VALUES[lane]))
        cpu.mem_write(TEXTURE + 4 * x, pack('<i', X_VALUES[lane]))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ESI, FIRST)
    cpu.reg_write(UC_X86_REG_ECX, distance)
    cpu.emu_start(entry, continuation, count=500)

    invisible = 0
    for lane in range(4):
        top = max(viewport[lane][0] - clip_y, sprite[lane][0])
        bottom = min(viewport[lane][1] - clip_y, sprite[lane][1]) - 1
        pack_into('<i', frame, 4 * lane, top)
        pack_into('<i', frame, 0x10 + 4 * lane, bottom)
        if top > bottom:
            invisible |= 1 << lane
            continue
        column = signed(X_VALUES[lane] + pan, 32)
        if column >= width:
            column = column & width if mask else column % width
        texture_offset = column << height if shift else column * height
        increment = (Z_VALUES[lane] * scale) & MASK
        arrays[0x199040][lane] = (TILE_BASE + texture_offset) & MASK
        arrays[0x199020][lane] = increment
        arrays[0x199030][lane] = ((top - horizon + 1) * increment + z) & MASK
    frame[0x58 if opaque else 0x60] = invisible
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect four-column clip frame')
    for offset, values in arrays.items():
        if cpu.mem_read(DS + offset, 16) != pack('<4I', *values):
            raise AssertionError(f'Incorrect four-column material at {offset:#x}')
    for reg, value in (
        (UC_X86_REG_EIP, continuation), (UC_X86_REG_ESP, FRAME),
        (column_register, FIRST - step), (lane_register, MASK),
    ):
        if cpu.reg_read(reg) != value:
            raise AssertionError(f'Incorrect four-column continuation register {reg}')


def main(*, opaque=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    viewport = ((8, 149), (21, 110), (-2, 52), (6, 23))
    cases = (
        (1, 18, 37, 29, 0, 0, ((9, 56), (-5, 78), (9, 34), (-6, 48)), viewport),
        (4, -22, 63, 6, 1, 1, ((-50, -18), (8, 67), (20, 62), (-4, 47)), viewport),
        (1, 8, 74, 5, 0, 1, ((9, 9), (13, 13), (42, 42), (-1, -1)), viewport),
        (4, 0, 31, 93, 1, 0, ((30, 38), (40, 156), (20, 32), (18, 20)), viewport),
        (1, -13, 17, 31, 0, 0, ((-11, 177), (-10, 60), (-9, 180), (-8, 180)), viewport),
    )
    for case in cases:
        check(memory, *case, opaque=opaque)
    mutations = ((0x495e1, 0x7e, 0), (0x4960d, 0x7c, 0), (0x4961b, 0x7c, 2),
                 (0x496c5, 0x4d, 1), (0x496dc, 0x47, 3))
    if opaque:
        mutations = ((0x489a6, 0x7f, 0), (0x489cb, 0x7c, 0), (0x489e0, 0x7c, 2),
                     (0x48a8a, 0x4d, 1), (0x48aa1, 0x43, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness], opaque=opaque)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated four-column path at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
