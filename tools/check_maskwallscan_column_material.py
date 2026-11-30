"""Check shaded palette selection and horizontal texture addressing for one masked-wall column."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

ENTRY, CONTINUE, LOOKUP = 0x4945c, 0x494f3, 0x5fed7
FRAME, COLUMN = STACK - 0x70, 9
DEPTH, TEXTURE_X, PALETTE = DS + 0x1e4300, DS + 0x1e4400, DS + 0x150000


def check(memory, depth, visibility, shade, x, pan, width, mask, height, shift):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 19 + 11) & 255 for index in range(0x7c))
    for offset, value in (
        (0x2c, PALETTE), (0x34, shift), (0x38, mask), (0x4c, height),
        (0x50, COLUMN), (0x54, width), (0x74, DEPTH), (0x78, TEXTURE_X),
    ):
        pack_into('<I', frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    for addr, value in (
        (DS + 0x286ab8, visibility), (DS + 0x286a88, shade), (DS + 0x286abc, pan),
        (DEPTH + 4 * COLUMN, depth), (TEXTURE_X + 4 * COLUMN, x),
    ):
        cpu.mem_write(addr, pack('<i', value))
    cpu.mem_write(DS + 0x289156, pack('<h', 32))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def record_lookup(emu, addr, size, data):
        calls.append((emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX)))

    cpu.hook_add(UC_HOOK_CODE, record_lookup, begin=LOOKUP, end=LOOKUP)
    cpu.emu_start(ENTRY, CONTINUE, count=160)

    shade_input = signed(depth * visibility >> 16, 32)
    shade_number = min(max(shade + (shade_input >> 8), 0), 31)
    tx = signed(x + pan, 32)
    if tx >= width:
        tx = tx & width if mask else tx % width
    texture_offset = (tx << height if shift else tx * height) & MASK
    expected = ((DS + 0x199010, PALETTE + 256 * shade_number),
                (DS + 0x199040, texture_offset))
    for addr, value in expected:
        if cpu.mem_read(addr, 4) != pack('<I', value):
            raise AssertionError(f'Incorrect masked-wall column material at {addr:#x}')
    if calls != [(shade_input & MASK, shade & MASK)]:
        raise AssertionError(f'Incorrect palette lookup arguments: {calls!r}')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Masked-wall material changed the shared frame')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (CONTINUE, FRAME):
        raise AssertionError('Incorrect masked-wall material continuation')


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
        (42731, 1309, 7, 29, 5, 60, 0, 37, 0),
        (22538, -4710, -3, 102, 17, 37, 0, 6, 1),
        (-158381, -22304, 2, 87, -2, 63, 1, 17, 0),
        (-157, 32768, 18, -19, 5, 63, 1, 5, 1),
        (2147483647, -31337, 16, 28, 9, 37, 0, 7, 0),
        (0, 827, 0, 31, 1, 31, 1, 4, 1),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4947b, 15, 0), (0x494ad, 0x7d, 1),
                 (0x494b4, 0x74, 2), (0x494d4, 0x74, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated masked-wall material at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
