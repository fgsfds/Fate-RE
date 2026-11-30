"""Verify masked-wall palette calls, edge sharing, and the fully clipped bypass."""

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

ENTRY, CONTINUE, SKIP, LOOKUP = 0x496e7, 0x49802, 0x49b9c, 0x5fed7
FRAME, FIRST = STACK - 0x70, 15
PALETTE, DEPTH = DS + 0x150000, DS + 0x1e4300
GROUP_PALETTES = DS + 0x199010
PALETTE_ROWS = 32


def check(memory, mask, step, visibility, shade, depths):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 19 + 9) & 255 for index in range(0x78))
    for offset, value in ((0x24, step * 3), (0x2c, PALETTE), (0x44, step), (0x50, FIRST), (0x74, DEPTH)):
        pack_into('<I', frame, offset, value)
    frame[0x60] = mask
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(DS + 0x286ab8, pack('<i', visibility))
    cpu.mem_write(DS + 0x286a88, pack('<i', shade))
    cpu.mem_write(DS + 0x289156, pack('<h', PALETTE_ROWS))
    initial = tuple(0x63812300 + i for i in range(4))
    cpu.mem_write(GROUP_PALETTES, pack('<4I', *initial))
    for lane, depth in enumerate(depths):
        cpu.mem_write(DEPTH + (FIRST + lane * step) * 4, pack('<i', depth))
    calls = []

    def record_lookup(emu, address, size, data):
        calls.append((emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX)))

    cpu.hook_add(UC_HOOK_CODE, record_lookup, begin=LOOKUP, end=LOOKUP)
    for address in (CONTINUE, SKIP):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(ENTRY, 0, count=450)

    products = tuple(signed(depth * visibility >> 16, 32) for depth in depths)
    rows = tuple(min(max(shade + (product >> 8), 0), PALETTE_ROWS - 1) for product in products)
    indices = ()
    expected = initial
    if mask != 15:
        shared = rows[0] == rows[3] and mask & 9 == 0
        expected = tuple(PALETTE + 256 * row for row in ((rows[0],) * 4 if shared else rows))
        indices = (0, 3) if shared else (0, 3, 1, 2)
    expected_calls = [(products[i] & MASK, shade & MASK) for i in indices]
    if calls != expected_calls:
        raise AssertionError(f'Incorrect four-column palette lookup calls: {calls!r}')
    if cpu.mem_read(GROUP_PALETTES, 16) != pack('<4I', *expected):
        raise AssertionError('Incorrect four-column palette outputs')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect four-column palette frame')
    expected_exit = SKIP if mask == 15 else CONTINUE
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (expected_exit, FRAME):
        raise AssertionError('Incorrect four-column palette continuation')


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
        (0, 1, 65536, 4, (512, 1536, 2304, 512)),
        (6, 4, 65536, 4, (512, 1536, 2304, 512)),
        (1, 1, 65536, -1, (2048, 4352, 3584, 2048)),
        (0, 4, 65536, 11, (-512, 128, 512, -1152)),
        (15, 1, 1, 3, (0, 0, 0, 0)),
        (4, 4, -43677, 22, (2147483647, -1536, 15409273, 4073)),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x496f1, 0x85, 4), (0x4976d, 0x74, 0), (0x49774, 0x00, 2))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated four-column shade at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
