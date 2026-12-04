"""Check leftover masked columns and planar pass completion in the pinned image."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, PASS, TIMER, DRAW = 0x49d6f, 0x49379, 0x49182, 0x74370
SP, START, WX, WY = STACK - 0x70, 17, 31, 13
UPPER, LOWER, DEPTH, TEXTURES = (DS + 0x1e4300 + 256 * i for i in range(4))
PALETTE, TEXTURE, SCREEN = DS + 0x150000, DS + 0x160000, DS + 0x170000
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)


def check(memory, planar, count, width, height, masked, shifted, initial_lane, last_lane):
    step = 4 if planar else 1
    last = START + count * step - 1
    frame = bytearray((i * 37 + 7) & 255 for i in range(0x7c))
    for off, value in (
        (0x20, START), (0x28, last), (0x2c, PALETTE), (0x34, shifted),
        (0x38, masked), (0x3c, UPPER), (0x40, LOWER), (0x44, step),
        (0x48, SCREEN), (0x4c, height), (0x50, START), (0x54, width),
        (0x74, DEPTH), (0x78, TEXTURES),
    ):
        pack_into('<I', frame, off, value)
    frame[0x58], frame[0x5c] = initial_lane, last_lane
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(SP, bytes(frame))
    for offset, value in (
        (0x286b9c, WX), (0x286b94, WY), (0x286abc, 12), (0x286ab4, -32019),
        (0x286ae4, 35), (0x286a8c, 372351), (0x286a88, 9), (0x286ab8, -53789),
        (0x1ffca0 + 44, TEXTURE),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.mem_write(DS + 0x14003, bytes((planar,)))
    cpu.mem_write(DS + 0x289144, pack('<h', 11))
    cpu.mem_write(DS + 0x289156, pack('<h', 32))
    expected = []
    globals_ = None
    for i, x in enumerate(range(START, last + 1, step)):
        window = ((11, 80), (23, 51), (31, 82), (7, 94))[i]
        clip = ((-17, 72), (39, 44), (31, 57), (1, 99))[i]
        depth, tx = (21521, -2513, 27819, 22313)[i], (-25, 50, 89, 94)[i]
        for address, value in (
            (DS + 0x1f13a0 + 2 * (WX + x), window[0]),
            (DS + 0x1f8020 + 2 * (WX + x), window[1]),
            (UPPER + x * 2, clip[0]), (LOWER + x * 2, clip[1]),
        ):
            cpu.mem_write(address, pack('<h', value))
        cpu.mem_write(DEPTH + 4 * x, pack('<i', depth))
        cpu.mem_write(TEXTURES + 4 * x, pack('<i', tx))
        top = max(window[0] - WY, clip[0])
        bottom = min(window[1] - WY, clip[1])
        pack_into('<i', frame, 0, top)
        pack_into('<i', frame, 0x10, bottom)
        if bottom <= top:
            continue
        cpu.mem_write(DS + 0x286bb0 + top * 4, pack('<i', top * 320))
        tx += 12
        if tx >= width:
            tx = tx & width if masked else tx % width
        texture_offset = (tx << height if shifted else tx * height) & MASK
        increment = (depth * -32019) & MASK
        position = ((top - 35 + 1) * increment + 372351) & MASK
        row = min(max(9 + (signed(depth * -53789 >> 16, 32) >> 8), 0), 31)
        palette = PALETTE + 256 * row
        args = (increment, palette, bottom - top - 1, position,
                (TEXTURE + texture_offset) & MASK, SCREEN + i + top * 320)
        expected.append((SP - 4, 0x49d58, args))
        globals_ = (palette, increment, position, texture_offset)

    calls, writes = [], []

    def stub_draw(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        pc = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, pc, tuple(emu.reg_read(reg) for reg in ARGS)))
        for reg in ARGS:
            emu.reg_write(reg, 0x372cab00 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, pc)

    def write_port(emu, port, size, value, data):
        writes.append((port, size, value))

    for address in (PASS, TIMER):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=address, end=address)
    cpu.hook_add(UC_HOOK_CODE, stub_draw, begin=DRAW, end=DRAW)
    cpu.hook_add(UC_HOOK_INSN, write_port, None, 1, 0, UC_X86_INS_OUT)
    cpu.reg_write(UC_X86_REG_ESP, SP)
    cpu.emu_start(ENTRY, 0, count=500)
    if calls != expected:
        raise AssertionError(f'Incorrect remainder raster calls: {calls!r}')
    if globals_ is not None:
        for off, value in zip((0x199010, 0x199020, 0x199030, 0x199040), globals_):
            if cpu.mem_read(DS + off, 4) != pack('<I', value):
                raise AssertionError('Incorrect remainder raster state')
    pack_into('<I', frame, 0x48, SCREEN + count)
    pack_into('<I', frame, 0x50, START + count * step)
    resume, expected_writes = TIMER, []
    if planar:
        lane = (initial_lane * 2) & 255
        lane = 1 if lane == 16 else lane
        frame[0x58] = lane
        pack_into('<I', frame, 0x20, START + 1)
        resume = PASS if lane != last_lane else TIMER
        expected_writes = [(0x3c5, 1, lane)]
    if cpu.mem_read(SP, len(frame)) != frame or writes != expected_writes:
        raise AssertionError('Incorrect remainder frame or VGA write')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (resume, SP):
        raise AssertionError('Incorrect remainder continuation')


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
        (0, 4, 37, 27, 0, 0, 1, 2),
        (1, 4, 63, 4, 1, 1, 8, 2),
        (1, 3, 75, 29, 0, 0, 2, 4),
        (1, 0, 16, 4, 1, 1, 4, 1),
        (0, 0, 37, 29, 0, 0, 8, 1),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x49c3c, 0x8f, 0), (0x49c95, 0x74, 0), (0x49d97, 0x74, 1),
                 (0x49dc7, 0x84, 2))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated remainder at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
