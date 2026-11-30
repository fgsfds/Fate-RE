"""Check parallax texture visibility, panning, animation and height selection."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME, SECTOR = STACK - 0x74, DS + 0x1a9420
X_PAN, Y_PAN, TILE, HEIGHT_SHIFT, VISIBILITY = (
    DS + value for value in (0x286abc, 0x286ac0, 0x289144, 0x289146, 0x286ab8)
)
ANIMATION, TILE_SIZES, TILE_HEIGHTS, POWERS = (
    DS + value for value in (0x1ed3a0, 0x1e5fe0, 0x1f4020, 0x14031)
)
ANIMATE = 0x50758
DWORD = 0xffffffff


def check(memory, floor, sector_visibility, anim_flags, height):
    start, stop = (0x45e01, 0x45e96) if floor else (0x457c6, 0x4585b)
    base_tile, sector_number = 73, -511
    anim_delta, exponent = -2, 7
    final_tile = base_tile + anim_delta if anim_flags & 0xc0 else base_tile
    frame = bytearray(b'\x9a' * 0x74)
    pack_into('<h', frame, 0x1c, sector_number)
    pack_into('<I', frame, 0x24, SECTOR)
    sector = bytearray(b'\xff' * 0x24)
    sector[0x16:0x18] = bytes((17, 249))
    sector[0x1e:0x21] = bytes((190, 41, sector_visibility))
    pan_x, pan_y = sector[0x1e:0x20] if floor else sector[0x16:0x18]
    input_visibility = -0x7326ad12

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    for address, data in (
        (0, memory), (FRAME, bytes(frame)), (SECTOR, bytes(sector)),
        (TILE, pack('<h', base_tile)), (VISIBILITY, pack('<i', input_visibility)),
        (ANIMATION + 4 * base_tile, pack('<I', anim_flags)),
        (TILE_SIZES + final_tile, pack('<B', (exponent << 4) | 3)),
        (TILE_HEIGHTS + 2 * final_tile, pack('<h', height)),
        (POWERS + 4 * exponent, pack('<i', 1 << exponent)),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls, writes = [], []

    def animate(emu, _address, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX), sp, ret))
        emu.reg_write(UC_X86_REG_EAX, anim_delta & DWORD)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, animate, begin=ANIMATE, end=ANIMATE)
    cpu.hook_add(UC_HOOK_MEM_WRITE, lambda _cpu, _access, addr, size, val, _data:
                 writes.append((addr, size, val & ((1 << (size * 8)) - 1))))
    cpu.emu_start(start, stop, count=100)

    expect, expected_calls = [], []
    if sector_visibility:
        scaled = (input_visibility * ((sector_visibility + 16) & 255)) >> 4
        expect.append((VISIBILITY, 4, scaled & DWORD))
    expect.extend(((X_PAN, 4, pan_x), (Y_PAN, 4, pan_y)))
    if anim_flags & 0xc0:
        ret = 0x45e57 if floor else 0x4581c
        expected_calls.append((base_tile, sector_number & DWORD, FRAME - 4, ret))
        expect.extend(((FRAME - 4, 4, ret), (TILE, 2, final_tile)))
    expect.append((HEIGHT_SHIFT, 2, exponent))
    if height != (1 << exponent):
        expect.append((HEIGHT_SHIFT, 2, exponent + 1))
    if writes != expect or calls != expected_calls:
        raise AssertionError(f'Wrong parallax texture operations: writes={writes!r}, calls={calls!r}')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Parallax texture setup changed the bunch frame')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong parallax texture continuation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    inputs = ((0, 0x3f, 128), (240, 0x80, 127), (255, 0x40, 129), (12, 0xc0, 128))
    for floor in (False, True):
        for case in inputs:
            check(memory, floor, *case)
    mutations = (
        (0x457cf, 0x75, False, 0),  # Run scaling for zero visibility.
        (0x45e36, 0x17, True, 0),  # Read the ceiling Y pan.
        (0x4580f, 0x20, False, 2),  # Miss a tile animation.
        (0x45e8d, 0x75, True, 0),  # Increment a power-of-two height.
    )
    for address, replacement, floor, witness in mutations:
        altered = bytearray(memory)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), floor, *inputs[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted parallax texture mutation at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=2 * len(inputs), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
