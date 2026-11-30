"""Verify trailing masked-wall draw calls and the next group decision."""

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
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

ENTRY, ADVANCE, CONTINUE, REMAINDER, DRAW = 0x49ac2, 0x49b9c, 0x495aa, 0x49d6f, 0x74370
CALL_RETURNS = (0x49b06, 0x49b38, 0x49b6a, ADVANCE)
FIRST = 11


def check(memory, bottom, step, last, render):
    common = min(bottom)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((index * 17 + 23) & 255 for index in range(0x70))
    pack_into('<4i', frame, 0x10, *bottom)
    for offset, value in ((0x24, 3 * step), (0x28, last), (0x30, common),
                          (0x44, step), (0x48, SCREEN), (0x50, FIRST)):
        pack_into('<I', frame, offset, value & MASK)
    cpu.mem_write(FRAME, bytes(frame))
    for offset, values in ((0x199010, PALETTES), (0x199020, STEPS), (0x199030, POSITIONS), (0x199040, SOURCES)):
        cpu.mem_write(DS + offset, pack('<4I', *values))
    for row in (common, common + 1):
        cpu.mem_write(DS + 0x286bb0 + 4 * row, pack('<i', row * ROW_BYTES))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def stub_draw(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        return_to = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, return_to, tuple(emu.reg_read(reg) for reg in ARGS)))
        for reg in ARGS:
            emu.reg_write(reg, 0x3891d300 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, return_to)

    for address in (CONTINUE, REMAINDER):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.hook_add(UC_HOOK_CODE, stub_draw, begin=DRAW, end=DRAW)
    cpu.emu_start(ENTRY if render else ADVANCE, 0, count=350)

    expected_calls = []
    if render:
        for lane in range(4):
            if bottom[lane] <= common:
                continue
            screen = SCREEN + (common + 1) * ROW_BYTES + lane
            args = (STEPS[lane], PALETTES[lane], bottom[lane] - common - 1,
                    POSITIONS[lane], SOURCES[lane], screen)
            expected_calls.append((FRAME - 4, CALL_RETURNS[lane], args))
    if calls != expected_calls:
        raise AssertionError(f'Incorrect trailing raster calls: {calls!r}')
    next_col, end = FIRST + step * 4, last - step * 3
    pack_into('<I', frame, 0x48, SCREEN + 4)
    pack_into('<I', frame, 0x50, next_col)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Incorrect four-column advance')
    state = (CONTINUE if next_col <= end else REMAINDER, FRAME, next_col, end & MASK)
    regs = (UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_ESI, UC_X86_REG_EAX)
    if tuple(cpu.reg_read(reg) for reg in regs) != state:
        raise AssertionError('Incorrect four-column continuation')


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
        ((19, 13, 54, 57), 1, 18, True),
        ((-8, -3, 49, 62), 4, 40, True),
        ((29, 3, 12, 3), 1, 17, True),
        ((40, 40, 40, 40), 1, 11, True),
        ((-23, 8, 5, 71), 4, 75, False),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x49add, 0x7f, 0), (0x49ad1, 0xb0, 1),
                 (0x49bad, 3, 4), (0x49bc9, 0x8c, 0))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated trailing raster at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
