"""Verify the common four-column row bounds and individual raster fallbacks."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, SHARED, FALLBACK_DONE, DRAW = 0x49802, 0x499a8, 0x49b9c, 0x74370
FRAME, SCREEN, ROW_BYTES = STACK - 0x70, DS + 0x1e4300, 320
CALL_RETURNS = (0x498d5, 0x4991a, 0x4995d, FALLBACK_DONE)
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)
PALETTES = tuple(DS + 0x150000 + i * 256 for i in range(4))
SOURCES = tuple(DS + 0x160000 + i * 65521 for i in range(4))
STEPS = (3151, 731911, 0, 3917023)
POSITIONS = (0x937abe89, 377777, 0xffeeaa17, 9989)


def check(memory, top, bottom, mask):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 13 + 17) & 255 for index in range(0x70))
    pack_into('<8i', frame, 0, *(top + bottom))
    pack_into('<I', frame, 0x48, SCREEN)
    frame[0x60] = mask
    cpu.mem_write(FRAME, bytes(frame))
    for offset, values in ((0x199010, PALETTES), (0x199020, STEPS), (0x199030, POSITIONS), (0x199040, SOURCES)):
        cpu.mem_write(DS + offset, pack('<4I', *values))
    for row in top:
        cpu.mem_write(DS + 0x286bb0 + row * 4, pack('<i', row * ROW_BYTES))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def stub_draw(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        return_to = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, return_to, tuple(emu.reg_read(reg) for reg in ARGS)))
        for reg in ARGS:
            emu.reg_write(reg, 0x372cab00 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, return_to)

    for address in (SHARED, FALLBACK_DONE):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.hook_add(UC_HOOK_CODE, stub_draw, begin=DRAW, end=DRAW)
    cpu.emu_start(ENTRY, 0, count=400)

    common_top, common_bottom = max(top), min(bottom)
    shared = mask == 0 and common_top < common_bottom
    pack_into('<i', frame, 0x30, common_bottom)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect shared raster bound or frame guard')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP),
            cpu.reg_read(UC_X86_REG_EBP)) != (SHARED if shared else FALLBACK_DONE, FRAME, common_top & MASK):
        raise AssertionError('Incorrect group raster continuation')
    expected_calls = []
    if not shared:
        for lane in range(4):
            if mask & (1 << lane):
                continue
            args = (STEPS[lane], PALETTES[lane], bottom[lane] - top[lane], POSITIONS[lane],
                    SOURCES[lane], SCREEN + top[lane] * ROW_BYTES + lane)
            expected_calls.append((FRAME - 4, CALL_RETURNS[lane], args))
    if calls != expected_calls:
        raise AssertionError(f'Incorrect per-column raster calls: {calls!r}')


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
        ((3, -4, 16, 12), (54, 19, 42, 33), 0),
        ((3, 4, 16, 12), (11, 19, 42, 33), 0),
        ((24, 3, -6, 14), (48, 49, 36, 52), 4),
        ((2, 12, 5, 18), (27, 36, 19, 35), 9),
        ((6, 12, 5, 18), (18, 36, 19, 35), 0),
        ((-9, -5, 1, -2), (19, 77, 13, 17), 14),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x49891, 0x8d, 0), (0x498a1, 0x74, 1),
                 (0x4991f, 2, 2), (0x49969, 0x84, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated four-column raster at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
