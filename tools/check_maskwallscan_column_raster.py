"""Check the masked-wall column rasterizer's six arguments and loop continuation."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, DRAW, NEXT, TAIL = 0x494f3, 0x74370, 0x493ec, 0x49bb8
FRAME = STACK - 0x70
TABLE, PALETTE, TILE_BASE = DS + 0x1e4300, DS + 0x150000, DS + 0x160000
FRAMEBUFFER, BYTES_PER_ROW, PICTURE = DS + 0x170000, 320, 107
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)


def check(memory, x, last, step, top, bottom, depth, scale, horizon, z, texture):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 19 + 3) & 255 for index in range(0x78))
    for offset, value in (
        (0, top), (0x10, bottom), (0x28, last), (0x44, step),
        (0x48, FRAMEBUFFER), (0x50, x), (0x74, TABLE),
    ):
        pack_into('<I', frame, offset, value & MASK)
    cpu.mem_write(FRAME, bytes(frame))
    for address, value in (
        (TABLE + x * 4, depth), (DS + 0x286ab4, scale), (DS + 0x286ae4, horizon),
        (DS + 0x286a8c, z), (DS + 0x199010, PALETTE), (DS + 0x199040, texture),
        (DS + 0x286bb0 + top * 4, top * BYTES_PER_ROW), (DS + 0x1ffca0 + PICTURE * 4, TILE_BASE),
    ):
        cpu.mem_write(address, pack('<I', value & MASK))
    cpu.mem_write(DS + 0x289144, pack('<h', PICTURE))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def stub_draw(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        pc = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, pc, tuple(emu.reg_read(reg) for reg in ARGS)))
        for reg in ARGS:
            emu.reg_write(reg, 0x372cab00 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, pc)

    for address in (NEXT, TAIL):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.hook_add(UC_HOOK_CODE, stub_draw, begin=DRAW, end=DRAW)
    cpu.emu_start(ENTRY, 0, count=180)
    increment = (depth * scale) & MASK
    position = ((top - horizon + 1) * increment + z) & MASK
    arguments = (increment, PALETTE, bottom - top - 1, position,
                 (TILE_BASE + texture) & MASK, FRAMEBUFFER + top * BYTES_PER_ROW)
    if calls != [(FRAME - 4, 0x49575, arguments)]:
        raise AssertionError(f'Incorrect masked rasterizer call: {calls!r}')
    for address, value in ((DS + 0x199020, increment), (DS + 0x199030, position)):
        if cpu.mem_read(address, 4) != pack('<I', value):
            raise AssertionError(f'Incorrect masked-wall vertical mapping at {address:#x}')
    pack_into('<I', frame, 0x48, FRAMEBUFFER + 1)
    pack_into('<I', frame, 0x50, x + step)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect masked-wall frame advance')
    resume = NEXT if x + step <= last and (x + step) & 3 else TAIL
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (resume, FRAME):
        raise AssertionError('Incorrect masked-wall column continuation')
    if cpu.reg_read(UC_X86_REG_EAX) != x + step:
        raise AssertionError('Incorrect live column index at masked-wall continuation')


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
        (4, 14, 1, 5, 52, 123783, -735, 42, 348781, 43),
        (7, 14, 1, 9, 10, 38782, 37123, -4, 39482, 8),
        (7, 10, 4, 17, 29, -24983, 27921, 139, -21871, 798),
        (2, 11, 4, -4, 3, -272183, 44832, 0, 382371, -1),
        (2, 6, 4, 20, 21, 0, 377, 45, -8, 0),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x49521, 0x48, 0), (0x4956d, 0x41, 1),
                 (0x49583, 0x4b, 1), (0x49595, 0x8e, 2))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated masked-wall raster at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
