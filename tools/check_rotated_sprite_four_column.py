"""Check per-lane clipping and texture publication for rotated sprite groups."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd0
ENTRY, EXIT = 0x57bf5, 0x57d28
X, OLD_Y, HEIGHT = 8, 4, 61
U, V, DU, DV = 0x3d123, 0x54123, -9000, 7200
TILE, SENTINEL = 0x360000, 12345
TOPS, BOTTOMS, CLIP_TOPS, CLIP_BOTTOMS = (
    DS + addr + 2 * X for addr in (0x1a3e60, 0x19f360, 0x1f13a0, 0x1f8020)
)
TEXELS, POSITIONS, BITS = DS + 0x199040, DS + 0x199030, DS + 0x14029
OPEN, MIXED, CLOSED = (21, 21, 21, 21), (21, 5, 21, 21), (2, 2, 2, 2)
CASES = ((4, 0, OPEN), (4, 0, MIXED), (4, 8, MIXED), (2, 0, OPEN), (4, 0, CLOSED))
MUTATIONS = ((0x57bfc, 7, 4), (0x57c4f, 16, 2), (0x57d14, 0x42, 0), (0x57d1f, 0x49, 3))
SPAN_MASKS = (0, 10, 15)
BOUNDS = ((14, 8, 12, 11), (8, 14, 11, 12), (8, 11, 14, 12), (8, 11, 12, 14))


def check(memory, count, flags, lower_clip):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for pos in range(0, 32, 4):
        pack_into("<i", frame, pos, SENTINEL)
    for pos, value in ((0x28, V), (0x78, DU), (0xa4, TILE), (0xa8, HEIGHT),
                       (0xac, DV), (0xb0, OLD_Y), (0xb8, U), (0xe0, flags)):
        pack_into("<i", frame, pos, value)
    cpu.mem_write(FRAME, bytes(frame))
    tops, bottoms = (4, 7, 10, 8), (21, 19, 30, 16)
    upper_clip = (6, 6, 6, 12)
    for address, values in ((TOPS, tops), (BOTTOMS, bottoms),
                            (CLIP_TOPS, upper_clip), (CLIP_BOTTOMS, lower_clip)):
        cpu.mem_write(address, pack("<4h", *values))
    cpu.mem_write(BITS, bytes(1 << bit for bit in range(8)))
    for address in (TEXELS, POSITIONS):
        cpu.mem_write(address, pack("<4i", *([SENTINEL] * 4)))
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_EBP, X), (UC_X86_REG_ECX, X + count)):
        cpu.reg_write(reg, value)
    cpu.emu_start(ENTRY, EXIT, count=350)

    expected_top, expected_last, expected_texels, expected_positions = ([SENTINEL] * 4 for _ in range(4))
    empty = 15
    u, v, y = U, V, OLD_Y
    for lane in range(count):
        u += DU
        top, bottom = tops[lane], bottoms[lane]
        if not flags & 8:
            top, bottom = max(top, upper_clip[lane]), min(bottom, lower_clip[lane])
        if bottom <= top:
            continue
        v += (top - y) * DV
        y = top
        expected_top[lane], expected_last[lane] = top, bottom - 1
        expected_texels[lane], expected_positions[lane] = TILE + (u >> 16) * HEIGHT, v
        empty &= ~(1 << lane)
    for address, expected in ((FRAME + 16, expected_top), (FRAME, expected_last),
                              (TEXELS, expected_texels), (POSITIONS, expected_positions)):
        assert unpack("<4i", cpu.mem_read(address, 16)) == tuple(expected)
    for offset, value in ((0x28, v), (0xb0, y), (0xb8, u)):
        assert unpack("<i", cpu.mem_read(FRAME + offset, 4)) == (value,)
    assert cpu.mem_read(FRAME + 0xc0, 1) == bytes((empty,))
    assert cpu.reg_read(UC_X86_REG_ECX) == cpu.reg_read(UC_X86_REG_EDI) == count
    assert cpu.reg_read(UC_X86_REG_EIP) == EXIT and cpu.reg_read(UC_X86_REG_ESP) == FRAME


def check_spans(memory, mask, masked=False):
    begin, raster = (0x581b0, 0x74370) if masked else (0x57e0b, 0x74320)
    end = 0x58538
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    tops, lasts, dest = (5, 7, 9, 11), (12, 12, 18, 20), 0x3c0000
    pack_into("<8i", frame, 0, *lasts, *tops)
    pack_into("<i", frame, 0x94, dest)
    frame[0xc0] = mask
    cpu.mem_write(FRAME, bytes(frame))
    palettes = (0x360000, 0x360100, 0x360200, 0x360300)
    deltas, positions = (1000, 1400, 620, 800), (18000, 28000, 32000, 40000)
    tiles = (0x350000, 0x350061, 0x350122, 0x350183)
    for offset, values in ((0x199010, palettes), (0x199020, deltas),
                           (0x199030, positions), (0x199040, tiles)):
        cpu.mem_write(DS + offset, pack("<4I", *values))
    for y in tops:
        cpu.mem_write(DS + 0x286bb0 + 4 * y, pack("<I", y * 400))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    events = []

    def call(emu, _address, _size, _data):
        registers = UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI
        events.append(tuple(emu.reg_read(register) for register in registers))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, call, begin=raster, end=raster)
    cpu.emu_start(begin, end, count=300)
    expected = [
        (deltas[lane], palettes[lane], lasts[lane] - tops[lane], positions[lane],
         tiles[lane], dest + 400 * tops[lane] + lane)
        for lane in range(4) if not mask & (1 << lane)
    ]
    assert events == expected
    assert cpu.reg_read(UC_X86_REG_EIP) == end and cpu.reg_read(UC_X86_REG_ESP) == FRAME


def check_common_span(memory, tops, lasts, flags):
    begin, end = 0x57d28, 0x57dea
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    pack_into("<8i", frame, 0, *lasts, *tops)
    frame[0xe0] = flags
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(DS + 0x286b74, pack("<I", 0x3c0000))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, X)
    cpu.emu_start(begin, end, count=200)
    assert unpack("<2i", cpu.mem_read(FRAME + 0x88, 8)) == (min(lasts), max(tops))
    assert unpack("<I", cpu.mem_read(FRAME + 0x94, 4)) == (0x3c0000 + X,)
    registers = UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX
    expected = tops[0] * 4, (max(tops) - tops[0] - 1) & 0xffffffff, flags & 64
    assert tuple(cpu.reg_read(register) for register in registers) == expected
    assert cpu.reg_read(UC_X86_REG_EIP) == end and cpu.reg_read(UC_X86_REG_ESP) == FRAME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement, witness in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    for mask in SPAN_MASKS:
        check_spans(memory, mask)
        check_spans(memory, mask, masked=True)
    changed = bytearray(memory)
    assert changed[0x57ee8] == 8
    changed[0x57ee8] = 4
    try:
        check_spans(bytes(changed), 10)
    except (AssertionError, UcError):
        pass
    else:
        raise AssertionError("Fixture accepted the lanes 2 and 3 mask mutation")
    for index, tops in enumerate(BOUNDS):
        check_common_span(memory, tops, BOUNDS[-1-index], 64 if index & 1 else 0)
    changed = bytearray(memory)
    assert changed[0x57d52] == 0x7f
    changed[0x57d52] = 0x7c
    try:
        check_common_span(bytes(changed), BOUNDS[0], BOUNDS[3], 64)
    except (AssertionError, UcError):
        pass
    else:
        raise AssertionError("Fixture accepted the left-pair bound mutation")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + 2 * len(SPAN_MASKS) + len(BOUNDS),
                             mutations=len(MUTATIONS) + 2))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
