"""Check emitted wall-sprite lines, one-sided rejection, and endpoint caps."""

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
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, NEXT_SPRITE, ADD_LINE = 0x53566, 0x53baf, 0x53bed
FRAME = STACK - 0xd4 - 0x8c
SPRITE, SINE = DS + 0x2040a0 + 44 * 17, DS + 0x2300a0
ANGLE, INDEX = 797, 17
CASES = (
    ((0, 0), (10, 0), (5, 10), 12, 12000, -9031, 0),
    ((0, 0), (10, 0), (5, -10), 12, -12000, 9031, 0),
    ((0, 0), (10, 0), (5, 10), 13, 12000, -9031, 0x40),
    ((0, 0), (10, 0), (5, -10), 13, 12000, -9031, 0x40),
    ((0, 0), (10, 0), (-2, 1), 11, 0, 16384, 0),
    ((0, 0), (10, 0), (12, 1), 11, -16384, 0, 0),
    ((-93, 54), (17, -60), (-118, 34), 26, 12344, 10771, 0),
    ((-93, 54), (17, -60), (82, -113), 26, -12344, -10771, 0),
    ((14, 30), (14, 30), (140, 3), 10, 8192, 14189, 0),
)
MUTATIONS = (
    (0x535db, 0x7d, 0), (0x5360b, 0x20, 3), (0x5366d, 0x7c, 4), (0x536c8, 0x8c, 5),
)


def i32(value):
    return (value + 2**31) % 2**32 - 2**31


def lines_for_sprite(start, end, origin, across, side, flags):
    x0, y0 = start
    x1, y1 = end
    x, y = origin
    front = i32((x0 - x) * (y1 - y)) >= i32((x1 - x) * (y0 - y))
    if not front and flags & 0x40:
        return []
    first = (x0 + across, y0 + side, x1 + side, y1 - across) if front else (
        x1 - across, y1 - side, x0 - side, y0 + across
    )
    lines = [(first, 0x5363f)]
    dx, dy = x1 - x0, y1 - y0
    if i32((x - x0) * dx + (y - y0) * dy) < 0:
        lines.append(((x0 - side, y0 + across, x0 + across, y0 + side), NEXT_SPRITE))
    elif i32((x1 - x) * dx + (y1 - y) * dy) < 0:
        lines.append(((x1 + side, y1 - across, x1 - across, y1 - side), NEXT_SPRITE))
    return lines


def check(memory, start, end, origin, distance, across_sine, side_sine, flags):
    x0, y0 = start
    x1, y1 = end
    frame = bytearray(0xa8)
    for offset, value in ((4, origin[1]), (8, origin[0]), (0x60, flags), (0x64, y1),
                          (0x68, x1), (0x6c, INDEX), (0x70, y0), (0x74, x0), (0x98, distance)):
        pack_into("<i", frame, offset, value)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (SPRITE + 0x1c, pack("<h", ANGLE)),
        (SINE + 2 * ((ANGLE + 0x300) & 2047), pack("<h", across_sine)),
        (SINE + 2 * ((ANGLE + 0x100) & 2047), pack("<h", side_sine)),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.reg_write(UC_X86_REG_EDI, x1 & 0xffffffff)
    lines, stops = [], []

    def capture(emu, address, _size, _data):
        if address == NEXT_SPRITE:
            stops.append(address)
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, tag = unpack("<2I", emu.mem_read(sp, 8))
        args = tuple(i32(emu.reg_read(reg)) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX
        ))
        if tag != 0xc000 + INDEX:
            raise AssertionError("Wrong wall-sprite collision tag")
        lines.append((args, ret))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (ADD_LINE, NEXT_SPRITE):
        cpu.hook_add(UC_HOOK_CODE, capture, begin=address, end=address)
    cpu.emu_start(START, 0, count=220)
    expected = lines_for_sprite(start, end, origin, across_sine * distance >> 14, side_sine * distance >> 14, flags)
    if lines != expected or stops != [NEXT_SPRITE] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong wall-sprite side, cap, or continuation")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError("Unsupported executable SHA-256")
    memory = image(blob)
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
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
