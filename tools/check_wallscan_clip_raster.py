"""Verify signed clipping and the opaque single-column rasterizer handoffs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FIRST, REMAINDER, DRAW = (0x487e0, 0x48947), (0x48f9d, 0x49112), 0x74340
SP, COLUMN = STACK - 0x70, 13
UPPER, LOWER, DEPTH, TEXTURE_X = (DS + 0x1e4300 + i * 256 for i in range(4))
PALETTE, TEXTURE, SCREEN = (DS + 0x150000 + i * 0x10000 for i in range(3))
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)


def check(memory, path, viewport, clip, width, height, mask, shift, x, depth):
    start, end = path
    frame = bytearray((i * 19 + 13) & 255 for i in range(0x7c))
    for offset, value in (
        (0x2c, PALETTE), (0x34, shift), (0x38, mask), (0x3c, UPPER), (0x40, LOWER),
        (0x48, SCREEN), (0x4c, height), (0x50, COLUMN), (0x54, width),
        (0x74, DEPTH), (0x78, TEXTURE_X),
    ):
        pack_into('<I', frame, offset, value)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(SP, bytes(frame))
    for offset, value in (
        (0x19e6e0, viewport[0]), (0x1a7ce0, viewport[1]),
        (UPPER - DS, clip[0]), (LOWER - DS, clip[1]),
    ):
        cpu.mem_write(DS + offset + 2 * COLUMN, pack('<h', value))
    for offset, value in (
        (0x286abc, -4), (0x286ab4, -27361), (0x286ae4, 35), (0x286a8c, 7123),
        (0x286a88, 8), (0x286ab8, -25987), (0x1ffca0 + 20, TEXTURE),
        (DEPTH - DS + 4 * COLUMN, depth), (TEXTURE_X - DS + 4 * COLUMN, x),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.mem_write(DS + 0x289144, pack('<h', 5))
    cpu.mem_write(DS + 0x289156, pack('<h', 32))
    top, bottom = max(viewport[0], clip[0]), min(viewport[1], clip[1])
    if top < bottom:
        cpu.mem_write(DS + 0x286bb0 + 4 * top, pack('<i', top * 320))

    calls = []

    def record_draw(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, ret, tuple(emu.reg_read(reg) for reg in ARGS)))
        for reg in ARGS:
            emu.reg_write(reg, 0x78990000 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, record_draw, begin=DRAW, end=DRAW)
    for reg in ARGS:
        cpu.reg_write(reg, 0x8793ac00 + reg)
    cpu.reg_write(UC_X86_REG_ESP, SP)
    cpu.reg_write(UC_X86_REG_EAX, COLUMN)
    cpu.emu_start(start, end, count=400)
    pack_into('<i', frame, 0x00, top)
    pack_into('<i', frame, 0x10, bottom)
    expected = []
    if top < bottom:
        tx = x - 4
        if tx >= width:
            tx = tx & width if mask else tx % width
        offset = (tx << height if shift else tx * height) & MASK
        step = (depth * -27361) & MASK
        position = ((top - 35 + 1) * step + 7123) & MASK
        shade = min(max(8 + (signed(depth * -25987 >> 16, 32) >> 8), 0), 31)
        palette = PALETTE + shade * 256
        args = (step, palette, bottom - top - 1, position, (TEXTURE + offset) & MASK, SCREEN + top * 320)
        expected.append((SP - 4, end, args))
        values = (palette, step, position, offset)
        if cpu.mem_read(DS + 0x199010, 4) != pack('<I', values[0]):
            raise AssertionError('Incorrect opaque palette')
        for addr, value in zip((0x199020, 0x199030, 0x199040), values[1:]):
            if cpu.mem_read(DS + addr, 4) != pack('<I', value):
                raise AssertionError('Incorrect opaque raster coefficients')
    if calls != expected:
        raise AssertionError(f'Incorrect opaque raster calls: {calls!r}')
    if cpu.mem_read(SP, len(frame)) != frame:
        raise AssertionError('Incorrect opaque clip results or frame guard')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (end, SP):
        raise AssertionError('Incorrect opaque raster continuation')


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
        (FIRST, (-29, 102), (-8, 70), 37, 21, 0, 0, 99, 21671),
        (FIRST, (31, 133), (13, 140), 63, 6, 1, 1, 93, -13531),
        (FIRST, (22, 24), (24, 29), 38, 21, 0, 0, 55, -773),
        (REMAINDER, (-11, 100), (32, 111), 63, 6, 1, 1, 74, 42783),
        (REMAINDER, (-6, 94), (-72, 33), 40, 55, 0, 0, 19, -54191),
        (REMAINDER, (23, 28), (24, 24), 17, 6, 0, 0, -72, -44719),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x487f5, 0x7f, 0), (0x487fd, 0x90, 0),
                 (0x4882d, 0x8f, 2), (0x48fd7, 0x7c, 4))
    for address, byte, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != byte
        changed[address] = byte
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated opaque clip/raster at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
