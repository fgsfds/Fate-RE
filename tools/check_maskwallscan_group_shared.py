"""Verify the leading-lane draws and shared four-column raster handoff."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK
from check_maskwallscan_group_bounds import ARGS, FRAME, PALETTES, POSITIONS, ROW_BYTES, SCREEN, SOURCES, STEPS
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

ENTRY, CONTINUE, SINGLE, GROUP = 0x499a8, 0x49ac2, 0x74370, 0x74660
SINGLE_RETURNS = (0x499e0, 0x49a1e, 0x49a5e, 0x49a9e)
VCUR = DS + 0x199030


def check(memory, top, bottom):
    common = max(top)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 13 + 17) & 255 for index in range(0x70))
    pack_into('<4i', frame, 0, *top)
    pack_into('<i', frame, 0x30, bottom)
    pack_into('<I', frame, 0x48, SCREEN)
    cpu.mem_write(FRAME, bytes(frame))
    for offset, values in ((0x199010, PALETTES), (0x199020, STEPS), (0x199030, POSITIONS), (0x199040, SOURCES)):
        cpu.mem_write(DS + offset, pack('<4I', *values))
    for row in top:
        cpu.mem_write(DS + 0x286bb0 + row * 4, pack('<i', row * ROW_BYTES))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, common & MASK)
    calls = []

    def stub_raster(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        return_to = unpack('<I', emu.mem_read(sp, 4))[0]
        if address == GROUP:
            arguments = (emu.reg_read(UC_X86_REG_ECX), emu.reg_read(UC_X86_REG_EDI))
            positions = bytes(emu.mem_read(VCUR, 16))
            calls.append((address, sp, return_to, arguments, positions))
            result = 0x1c3aef7b
        else:
            values = tuple(emu.reg_read(reg) for reg in ARGS)
            calls.append((address, sp, return_to, values))
            result = (values[3] + values[0] * (values[2] + 1)) & MASK
        for reg in ARGS:
            emu.reg_write(reg, 0x372cab00 + reg)
        emu.reg_write(UC_X86_REG_EAX, result)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, return_to)

    for address in (SINGLE, GROUP):
        cpu.hook_add(UC_HOOK_CODE, stub_raster, begin=address, end=address)
    cpu.emu_start(ENTRY, CONTINUE, count=350)

    expected = []
    positions = list(POSITIONS)
    for lane in range(4):
        if top[lane] >= common:
            continue
        n = common - top[lane]
        args = (STEPS[lane], PALETTES[lane], n - 1, positions[lane], SOURCES[lane],
                SCREEN + top[lane] * ROW_BYTES + lane)
        expected.append((SINGLE, FRAME - 4, SINGLE_RETURNS[lane], args))
        positions[lane] = (positions[lane] + n * STEPS[lane]) & MASK
    data = pack('<4I', *positions)
    if common <= bottom:
        args = (bottom - common + 1, SCREEN + common * ROW_BYTES)
        expected.append((GROUP, FRAME - 4, CONTINUE, args, data))
    if calls != expected:
        raise AssertionError(f'Incorrect leading or shared raster calls: {calls!r}')
    if cpu.mem_read(VCUR, len(data)) != data or cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect leading raster position or protected frame')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP),
            cpu.reg_read(UC_X86_REG_EBP)) != (CONTINUE, FRAME, common & MASK):
        raise AssertionError('Incorrect shared raster continuation')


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
        ((3, -4, 16, 12), 33),
        ((20, 5, 10, -1), 99),
        ((-9, -5, 1, -2), 14),
        ((8, 8, 8, 8), 8),
        ((16, 3, 13, 27), 18),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x499ad, 0x7f, 0), (0x49a29, 0x7f, 1),
                 (0x49a97, 2, 1), (0x49abc, 0x49, 2))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated shared raster at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
