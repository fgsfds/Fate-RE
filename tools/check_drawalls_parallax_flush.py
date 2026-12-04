"""Check parallax scan exit, sky-tile run splitting and renderer arguments."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0x74
WALLSCAN = 0x48586
PICTURE, TILE_SIZES, SKY_OFFSETS, SKY_COLUMNS, BUNCH_LAST, RIGHT = (
    DS + offset for offset in (0x289144, 0x1e5fe0, 0x1ed1a0, 0x19ffe0, 0x1d9560, 0x1c3160)
)
BASE_TILE, BUNCH, LAST_SCAN, EXPONENT = 87, 5, 11, 3
TILE_OFFSETS = (7, 0, 2, 12)


def check(memory, floor, scan, first, angles, expected_runs):
    start, body, stop = (0x461e3, 0x45f49, 0x4631d) if floor else (0x45ba9, 0x4590e, 0x45ce3)
    last = first + len(angles) - 1
    frame = bytearray(b'\x99' * 0x74)
    pack_into('<i', frame, 0, BUNCH)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    for address, buffer in (
        (0, memory), (FRAME, bytes(frame)),
        (BUNCH_LAST + 2 * BUNCH, pack('<h', LAST_SCAN)),
        (RIGHT + LAST_SCAN * 4, pack('<i', last)),
        (PICTURE, pack('<h', BASE_TILE)),
        (TILE_SIZES + BASE_TILE, pack('<B', 0x90 | EXPONENT)),
        (SKY_OFFSETS, pack('<4h', *TILE_OFFSETS)),
    ):
        cpu.mem_write(address, buffer)
    if angles:
        cpu.mem_write(SKY_COLUMNS + 4 * first, pack(f'<{len(angles)}i', *angles))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EAX, scan & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ESI, first & 0xffffffff)
    calls = []

    def render(emu, _address, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, values, columns = unpack('<3I', emu.mem_read(sp, 12))
        picture = unpack('<h', emu.mem_read(PICTURE, 2))[0]
        args = tuple(emu.reg_read(reg) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX
        ))
        calls.append((*args, values, columns, picture, sp, ret))
        emu.reg_write(UC_X86_REG_ESP, sp + 12)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, render, begin=WALLSCAN, end=WALLSCAN)
    continuation = body if scan >= 0 else stop
    cpu.emu_start(start, continuation, count=300)

    plane, clip = (0x19f360, 0x1a7ce0) if floor else (0x19e6e0, 0x1a3e60)
    next_run, final_run = (0x462e3, 0x46313) if floor else (0x45ca9, 0x45cd9)
    expected = [
        (left, right, DS + plane, DS + clip, DS + 0x1a4ae0, SKY_COLUMNS,
         BASE_TILE + offset, FRAME - 12, final_run if index == len(expected_runs) - 1 else next_run)
        for index, (left, right, offset) in enumerate(expected_runs)
    ]
    if calls != expected:
        raise AssertionError(f'Unexpected sky render calls {calls!r}, expected {expected!r}')
    pack_into('<i', frame, 0x40, scan)
    if expected_runs:
        pack_into('<i', frame, 0x34, EXPONENT)
        pack_into('<i', frame, 0x38, BASE_TILE)
    if len(expected_runs) > 1:
        pack_into('<i', frame, 4, BASE_TILE + expected_runs[-1][2])
    if cpu.mem_read(FRAME, len(frame)) != frame or unpack('<h', cpu.mem_read(PICTURE, 2))[0] != BASE_TILE:
        raise AssertionError('Wrong sky frame or base picture after rendering')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (continuation, FRAME):
        raise AssertionError('Wrong sky frame continuation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    inputs = (
        (12, -1, (), ()), (-1, -1, (), ()),
        (-1, 3, (8, 9, 11), ((3, 5, 0),)),
        (-1, 3, (4, 8, 12, 18, 23), ((3, 3, 7), (4, 5, 0), (6, 8, 2))),
        (-1, 13, (1, 3, 21, 25), ((13, 14, 7), (15, 15, 2), (16, 17, 12))),
    )
    for floor in (False, True):
        for case in inputs:
            check(memory, floor, *case)
    mutations = (
        (0x45bc0 + 1, 0x8d, False, 1),
        (0x45c2c, 0x74, False, 2),
        (0x462c3, 0x75, True, 3),
        (0x45cdf, 0x45, False, 4),
    )
    for address, replacement, floor, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), floor, *inputs[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated sky flush at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=2 * len(inputs), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
