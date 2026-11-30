"""Replay parallax vertical origin, flip, and sky-index preparation."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0x74
PICTURE, Y_SHIFT, TILE_HEIGHTS, VERTICAL_OFFSET, PANNING, ORIENTATION = (
    DS + addr for addr in (0x289144, 0x289146, 0x1f4020, 0x286b88, 0x286ac0, 0x286a85)
)
ORIGIN, SCALE, TILE_SIZES, SKY_BITS, BUNCH_FIRST = (
    DS + addr for addr in (0x286a8c, 0x286ab4, 0x1e5fe0, 0x289150, 0x1d7560)
)
DWORD = 0xffffffff


def check(memory, floor, height_shift, height, offset, panning, flip):
    start, stop = (0x45e96, 0x45f44) if floor else (0x4585b, 0x45909)
    tile, width_shift, sky_bits = 77, 10, 3
    bunch, scan = 12, 91
    frame = bytearray(b'\xc3' * 0x74)
    pack_into('<i', frame, 0, bunch)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    for address, fmt, value in (
        (PICTURE, '<h', tile), (Y_SHIFT, '<h', height_shift), (TILE_HEIGHTS + 2 * tile, '<h', height),
        (VERTICAL_OFFSET, '<i', offset), (PANNING, '<I', panning),
        (ORIENTATION, '<B', 0xf0 | flip), (TILE_SIZES + tile, '<B', 0x40 | width_shift),
        (SKY_BITS, '<h', sky_bits), (BUNCH_FIRST + 2 * bunch, '<h', scan),
    ):
        cpu.mem_write(address, pack(fmt, value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ECX, 0x5bb80074)
    cpu.reg_write(UC_X86_REG_ESI, 0xf7611239)
    writes = []
    cpu.hook_add(UC_HOOK_MEM_WRITE, lambda _cpu, _access, addr, size, val, _data:
                 writes.append((addr, size, val & ((1 << (size * 8)) - 1))))
    cpu.emu_start(start, stop, count=100)

    shift = 32 - height_shift
    origin = ((((height >> 1) + offset) << (shift & 31)) + (panning << 24)) & DWORD
    scale = (8 << ((shift - 19) & 31)) & DWORD
    expect = [(Y_SHIFT, 2, shift), (ORIGIN, 4, origin), (SCALE, 4, scale)]
    if flip:
        expect.extend(((SCALE, 4, (-scale) & DWORD), (ORIGIN, 4, (-origin) & DWORD)))
    sky_shift = 11 - width_shift - sky_bits
    expect.append((FRAME + 8, 4, sky_shift & DWORD))
    if writes != expect:
        raise AssertionError(f'Wrong parallax coordinate writes: {writes!r}, expected {expect!r}')
    pack_into('<i', frame, 8, sky_shift)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong parallax coordinate frame')
    for register, value in (
        (UC_X86_REG_EAX, scan), (UC_X86_REG_EDX, sky_shift & DWORD),
        (UC_X86_REG_ESI, DWORD), (UC_X86_REG_EIP, stop), (UC_X86_REG_ESP, FRAME),
    ):
        if cpu.reg_read(register) != value:
            raise AssertionError(f'Wrong parallax coordinate continuation register {register}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    inputs = ((0, 1, 11, 255, 0), (16, 143, -43, 200, 1), (9, 431, 201, 14, 1),
              (13, 862, -211, 79, 0))
    for floor in (False, True):
        for case in inputs:
            check(memory, floor, *case)
    mutations = ((0x4585c, 31, False, 0), (0x45ef7, 0x75, True, 1), (0x45f1c, 10, True, 3))
    for address, replacement, floor, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), floor, *inputs[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted changed parallax coordinates at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=2 * len(inputs), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
