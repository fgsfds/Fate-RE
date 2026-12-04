"""Exercise both parallax plane setups through the texture scan boundary."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME = STACK - 0x74
SECTOR = DS + 0x1a9420
HORIZON, SCALE, HEIGHT = (DS + addr for addr in (0x286ae4, 0x286b8c, 0x286af4))
PALETTE, ORIENTATION, TILE, SHADE, VISIBILITY, SOURCE_VISIBILITY = (
    DS + addr for addr in (0x286adc, 0x286a84, 0x289144, 0x286a88, 0x286ab8, 0x286aa0)
)
DUMMY_EDI = 0x2811abcd
WORD = 0xffff
DWORD = 0xffffffff


def signed_dword(value):
    return ((value + 0x80000000) & DWORD) - 0x80000000


def check(memory, floor, horizon, scale, height, tile, shade, palette):
    start, stop = (0x45d7e, 0x45e01) if floor else (0x45743, 0x457c6)
    frame = bytearray(b'\xaa' * 0x74)
    pack_into('<I', frame, 0x24, SECTOR)
    sector = bytearray(b'\xf3' * 0x24)
    field = 0x18 if floor else 0x10
    pack_into('<h', sector, field, tile)
    pack_into('<bB', sector, field + 4, shade, palette)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(SECTOR, bytes(sector))
    visibility = 0x85a72140
    for address, value in (
        (HORIZON, horizon), (SCALE, scale), (HEIGHT, height), (SOURCE_VISIBILITY, visibility)
    ):
        cpu.mem_write(address, pack('<I', value & DWORD))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EDI, DUMMY_EDI)
    writes = []
    cpu.hook_add(UC_HOOK_MEM_WRITE, lambda _cpu, _access, addr, size, val, _data:
                 writes.append((addr, size, val & ((1 << (size * 8)) - 1))))
    cpu.emu_start(start, stop, count=64)

    expect = [(FRAME + 0xc, 4, horizon & DWORD)]
    if scale != 0x10000:
        center = height >> 1
        adjusted = ((signed_dword(horizon - center) * scale) >> 16) + center
        expect.append((HORIZON, 4, adjusted & DWORD))
    expect.extend(((PALETTE, 4, palette), (ORIENTATION, 4, 0), (TILE, 2, tile & WORD)))
    invalid = not 0 <= tile < 4096
    if invalid:
        expect.append((TILE, 2, 0))
    expect.extend(((SHADE, 4, shade & DWORD), (VISIBILITY, 4, visibility)))
    if writes != expect:
        raise AssertionError(f'Wrong parallax writes: {writes!r}, expected {expect!r}')
    pack_into('<I', frame, 0xc, horizon & DWORD)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Unexpected parallax frame change')
    registers = (
        (UC_X86_REG_EIP, stop), (UC_X86_REG_ESP, FRAME), (UC_X86_REG_EAX, visibility),
        (UC_X86_REG_EBX, scale & DWORD), (UC_X86_REG_ECX, 0),
        (UC_X86_REG_EDX, 0 if invalid and not floor else SECTOR),
        (UC_X86_REG_EDI, 0 if invalid and floor else DUMMY_EDI),
    )
    for reg, value in registers:
        if cpu.reg_read(reg) != value:
            raise AssertionError(f'Wrong parallax continuation register {reg}')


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
        (120, 0x10000, 201, 0, -128, 255),
        (41, 0x8000, 201, 4095, 12, 207),
        (151, -0x18000, 199, 4096, -27, 119),
        (-0x80000000, 0x7fffffff, 201, -1, 127, 29),
        (91, 0, -3, -4096, -1, 0),
    )
    for floor in (False, True):
        for case in inputs:
            check(memory, floor, *case)
    mutations = (
        (0x45758, 0x75, False, 0),  # Reverse the unity-scale branch.
        (0x45788, 0xd2, False, 1),  # Clear EDX instead of ECX.
        (0x45dd2, 0x10, True, 1),   # Read the ceiling tile.
        (0x45db2, 0x29, True, 3),   # Subtract the center.
    )
    for address, replacement, floor, witness in mutations:
        altered = bytearray(memory)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), floor, *inputs[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted parallax mutation at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=2 * len(inputs), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
