"""Verify masked-wall lane setup, texture dimensions, and rasterizer handoff."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP,
    UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, CONTINUE, SETUP = 0x49265, 0x49379, 0x742f0
PALETTE_TABLE = DS + 0x150000
FIRST, PICTURE = 13, 21
FRAME = STACK - 0x70


def check(memory, planar, view_offset, extent, width, height, exponents, palette, y_shift,
          *, entry=ENTRY, continuation=CONTINUE, setup=SETUP, lane_offset=0x58):
    wx, hy = exponents
    last = FIRST + extent
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 29 + 3) & 255 for index in range(0x70))
    for offset, value in ((0x28, last), (0x4c, height), (0x54, width)):
        pack_into('<i', frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    for offset, value in (
        (0x14003, pack('<B', planar)),
        (0x14029, bytes(1 << bit for bit in range(8))),
        (0x14031, pack('<16I', *(1 << bit for bit in range(16)))),
        (0x1e5fe0 + PICTURE, pack('<B', (hy << 4) | wx)),
        (0x203ca0 + 4 * palette, pack('<I', PALETTE_TABLE)),
        (0x286adc, pack('<I', palette)),
        (0x286ae8, pack('<i', view_offset)),
        (0x289144, pack('<hh', PICTURE, y_shift)),
    ):
        cpu.mem_write(DS + offset, value)
    cpu.reg_write(UC_X86_REG_ESI, FIRST)
    cpu.reg_write(UC_X86_REG_EBP, 0x83b0375a)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)

    writes, calls = [], []

    def record_port(emu, port, size, value, data):
        writes.append((port, size, value))

    def stub_setup(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        return_to = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, return_to, emu.reg_read(UC_X86_REG_EAX)))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, return_to)

    cpu.hook_add(UC_HOOK_INSN, record_port, None, 1, 0, UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_CODE, stub_setup, begin=setup, end=setup)
    cpu.emu_start(entry, continuation, count=150)
    width_is_pow2 = width == 1 << wx
    height_is_pow2 = height == 1 << hy
    for offset, value in (
        (0x20, FIRST), (0x24, 12 if planar else 3), (0x2c, PALETTE_TABLE),
        (0x34, height_is_pow2), (0x38, width_is_pow2), (0x44, 4 if planar else 1),
        (0x4c, hy if height_is_pow2 else height), (0x54, width - width_is_pow2),
    ):
        pack_into('<I', frame, offset, value)
    expected_writes = []
    if planar:
        frame[lane_offset] = 1 << ((FIRST + view_offset) & 3)
        frame[0x5c] = 1 << ((last + view_offset + 1) & 3) if extent < 4 else frame[lane_offset]
        expected_writes.append((0x3c5, 1, frame[lane_offset]))
    if writes != expected_writes:
        raise AssertionError(f'Incorrect VGA lane writes: {writes!r}')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect masked-wall frame setup')
    if calls != [(FRAME - 4, continuation, y_shift & 0xffffffff)]:
        raise AssertionError(f'Incorrect masked rasterizer setup call: {calls!r}')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (continuation, FRAME):
        raise AssertionError('Incorrect masked-wall column continuation')
    if (cpu.reg_read(UC_X86_REG_ESI), cpu.reg_read(UC_X86_REG_EBP)) != (width, height):
        raise AssertionError('Incorrect live texture dimensions')


def main(*, mutations=None, **placement):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = (
        (0, 17, 4, 16, 32, (4, 5), 5, 27),
        (0, -23, 4, 17, 30, (4, 5), 22, -7),
        (1, 17, 4, 17, 32, (4, 5), 21, 15),
        (3, -13, 1, 16, 29, (4, 5), 8, 21),
        (4, 17, 0, 1, 1, (0, 0), 17, -32768),
        (1, 88, 11, 122, 10, (7, 4), 16, 31),
    )
    for case in cases:
        check(memory, *case, **placement)
    if mutations is None:
        mutations = ((0x4926c, 0x75, 0), (0x492a0, 0x7c, 3),
                     (0x4930b, 0x75, 0), (0x49342, 0x75, 2),
                     (0x4936e, 0xb7, 4))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness], **placement)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated masked-wall column setup at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
