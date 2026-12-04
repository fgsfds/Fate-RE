"""Check the four-column common span and per-lane prefix and suffix calls."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd0
SOLID, MASKED, END = 0x57f32, 0x582d7, 0x58533
RASTER = {SOLID: (0x74320, 0x74510), MASKED: (0x74370, 0x74660)}
POSITIONS = DS + 0x199030
DEST = 0x3a0000
PITCH = 400
STEPS, POSITIONS_INITIAL = (1000, 1800, 1620, 800), (18000, 28000, 32000, 40000)
PALETTES, TILES = (1, 2, 3, 4), (0x360000, 0x360050, 0x360100, 0x360150)
GROUPS = (
    ((8, 6, 9, 7), (14, 18, 19, 13)),
    ((8, 8, 8, 8), (17, 17, 17, 17)),
    ((9, 9, 7, 8), (12, 16, 14, 18)),
)
CASES = tuple((start, tops, lasts) for start in RASTER for tops, lasts in GROUPS)
MUTATIONS = ((0x57fb6, 0x41, 0), (0x5835b, 0x41, 3),
             (0x58085, 0x49, 0), (0x5842a, 0x49, 3), (0x58110, 0x41, 0))


def check(memory, start, tops, lasts):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    top, bottom = max(tops), min(lasts)
    pack_into("<8i", frame, 0, *lasts, *tops)
    for offset, value in ((0x88, bottom), (0x8c, top), (0x94, DEST)):
        pack_into("<I", frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    for offset, values in ((0x199010, PALETTES), (0x199020, STEPS),
                           (0x199030, POSITIONS_INITIAL), (0x199040, TILES)):
        cpu.mem_write(DS + offset, pack("<4I", *values))
    for y in range(32):
        cpu.mem_write(DS + 0x286bb0 + 4 * y, pack("<I", y * PITCH))
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_EAX, tops[0] * 4),
                       (UC_X86_REG_ECX, bottom), (UC_X86_REG_EDX, top),
                       (UC_X86_REG_EDI, top), (UC_X86_REG_ESI, tops[0]),
                       (UC_X86_REG_EBX, top - tops[0] - 1)):
        cpu.reg_write(reg, value & 0xffffffff)

    single, vector = RASTER[start]
    events = []
    regs = UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI

    def call(emu, address, _size, _data):
        args = tuple(emu.reg_read(r) for r in regs)
        if address == single:
            step, palette, n, pos, tile, dest = args
            events.append((address, args))
            emu.reg_write(UC_X86_REG_EAX, (pos + step * (n + 1)) & 0xffffffff)
        else:
            length, destination = args[2], args[5]
            events.append((address, (length, destination)))
            positions = unpack("<4I", emu.mem_read(POSITIONS, 16))
            emu.mem_write(POSITIONS, pack("<4I", *(pos + step * length for pos, step in zip(positions, STEPS))))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (single, vector):
        cpu.hook_add(UC_HOOK_CODE, call, begin=address, end=address)
    cpu.emu_start(start, END, count=1000)

    expected = []
    for lane, lane_top in enumerate(tops):
        if lane_top < top:
            expected.append((single, (STEPS[lane], PALETTES[lane], top - lane_top - 1,
                                      POSITIONS_INITIAL[lane], TILES[lane], DEST + lane_top * PITCH + lane)))
    expected.append((vector, (bottom - top + 1, DEST + top * PITCH)))
    for lane, lane_last in enumerate(lasts):
        if lane_last > bottom:
            pos = POSITIONS_INITIAL[lane] + (bottom - tops[lane] + 1) * STEPS[lane]
            expected.append((single, (STEPS[lane], PALETTES[lane], lane_last - bottom - 1,
                                      pos, TILES[lane], DEST + (bottom + 1) * PITCH + lane)))
    assert events == expected, (events, expected)
    assert cpu.reg_read(UC_X86_REG_EIP) == END and cpu.reg_read(UC_X86_REG_ESP) == FRAME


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
        except (AssertionError, UcError, ValueError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
