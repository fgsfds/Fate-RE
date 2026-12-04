"""Verify the masked-wall scan's tile cache and endpoint rejection."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, CONTINUE, REJECT, LOAD = 0x49190, 0x49265, 0x49187, 0x4bb0d
FIRST, LAST, VIEW_HEIGHT = 7, 29, 198
UPPER, LOWER, TEXTURE = DS + 0x1e4300, DS + 0x1e4400, DS + 0x150000
FRAME = STACK - 0x70


def check(memory, tile, width, height, upper, lower, lock, cached, *,
          entry=ENTRY, next_address=CONTINUE):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    initial_frame = bytes((index * 17 + 3) & 255 for index in range(0x70))
    cpu.mem_write(FRAME, initial_frame)
    cpu.mem_write(DS + 0x289144, pack('<h', tile))
    cpu.mem_write(DS + 0x1f2020 + 2 * tile, pack('<h', width))
    cpu.mem_write(DS + 0x1f4020 + 2 * tile, pack('<h', height))
    cpu.mem_write(DS + 0x286af4, pack('<i', VIEW_HEIGHT))
    cpu.mem_write(DS + 0x14029, bytes(1 << bit for bit in range(8)))
    mark = DS + 0x1ecda0 + (tile >> 3)
    cache = DS + 0x1ffca0 + 4 * tile
    lock_addr = DS + 0x1f8ca0 + tile
    for addr, value in (
        (mark - 1, b'\x9e\x21\x59'),
        (cache, pack('<I', TEXTURE if cached else 0)),
        (lock_addr - 1, bytes((23, lock, 61))),
    ):
        cpu.mem_write(addr, value)
    for addr, rows in ((UPPER, upper), (LOWER, lower)):
        for x, row in zip((FIRST, LAST), rows):
            cpu.mem_write(addr + 2 * x, pack('<h', row))

    esi, edi, ebp = 0x457014d2, 0x89f2aa09, 0x590edcaf
    for reg, value in (
        (UC_X86_REG_EAX, FIRST), (UC_X86_REG_EDX, LAST),
        (UC_X86_REG_EBX, UPPER), (UC_X86_REG_ECX, LOWER),
        (UC_X86_REG_ESI, esi), (UC_X86_REG_EDI, edi), (UC_X86_REG_EBP, ebp),
        (UC_X86_REG_ESP, STACK),
    ):
        cpu.reg_write(reg, value)
    calls = []

    def stub_load(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        return_to = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, return_to, emu.reg_read(UC_X86_REG_EAX)))
        emu.mem_write(cache, pack('<I', TEXTURE))
        for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
            emu.reg_write(reg, 0x7cb15000 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, return_to)

    for address in (next_address, REJECT):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.hook_add(UC_HOOK_CODE, stub_load, begin=LOAD, end=LOAD)
    cpu.emu_start(entry, 0, count=150)

    rejected = width <= 0 or height <= 0 or min(upper) > VIEW_HEIGHT or max(lower) < 0
    load = not rejected and not cached
    expected_frame = bytearray(initial_frame)
    for offset, value in (
        (0x28, LAST), (0x3c, UPPER), (0x40, LOWER), (0x4c, height),
        (0x54, width), (0x64, ebp), (0x68, edi), (0x6c, esi),
    ):
        pack_into('<I', expected_frame, offset, value & 0xffffffff)
    for addr, value in (
        (FRAME, expected_frame),
        (mark - 1, bytes((0x9e, 0x21 | (1 << (tile & 7)), 0x59))),
        (cache, pack('<I', TEXTURE if cached or load else 0)),
        (lock_addr - 1, bytes((23, 199 if lock < 200 else lock, 61))),
    ):
        if cpu.mem_read(addr, len(value)) != value:
            raise AssertionError(f'Incorrect masked-wall write at {addr:#x}')
    if calls != ([(FRAME - 4, next_address, tile)] if load else []):
        raise AssertionError(f'Incorrect tile loader calls: {calls!r}')
    if cpu.reg_read(UC_X86_REG_EIP) != (REJECT if rejected else next_address):
        raise AssertionError('Incorrect masked-wall continuation')
    if cpu.reg_read(UC_X86_REG_ESP) != FRAME or cpu.reg_read(UC_X86_REG_ESI) != FIRST:
        raise AssertionError('Incorrect masked-wall stack or first column')


def main(*, entry=ENTRY, next_address=CONTINUE, mutations=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = (
        (19, 16, 32, (198, 201), (0, -1), 200, True),
        (7, 16, 32, (199, 198), (-1, 0), 201, False),
        (0, 16, 32, (199, 200), (30, 30), 152, False),
        (1, 16, 32, (-32768, 32767), (-1, -32768), 0, False),
        (4095, 0, 32, (0, 0), (1, 1), 184, False),
        (35, 16, -1, (0, 0), (1, 1), 184, False),
    )
    for case in cases:
        check(memory, *case, entry=entry, next_address=next_address)
    if mutations is None:
        mutations = ((0x491d3, 0x72, 0), (0x491fb, 0x7f, 4),
                     (0x49219, 0x7f, 2), (0x4925e, 0x74, 1))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness], entry=entry, next_address=next_address)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated masked-wall entry at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
