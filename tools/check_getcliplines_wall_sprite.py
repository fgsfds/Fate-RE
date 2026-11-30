"""Check wall-sprite height bounds and the collision segment sent to clipinsideboxline."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, TEST, HIT, SKIP = 0x533d7, 0x4c1b2, 0x53566, 0x53baf
FRAME = STACK - 0xd4 - 0x8c
SPRITE, HEIGHTS, WIDTHS, ANIMATION, SINE = (
    DS + address for address in (0x2040a0 + 44 * 17, 0x1f4020, 0x1f2020, 0x1ed3a0, 0x2300a0)
)
X, Y, Z, TILE, MID_X, MID_Y, RADIUS = 532, -725, 4890, 81, 425, -399, 263
HEIGHT, WIDTH, X_REPEAT, Y_REPEAT, X_OFFSET = 59, 41, 29, 9, -13
CEIL_DIST, FLOOR_DIST, ANGLE = 26, 33, 876
CASES = (
    (0x10, 4290, 13, 0, 12000, -12197, 1),
    (0x94, 4870, 18, -11, 10346, 11107, 1),
    (0x14, 4500, -9, 5, -13222, 7480, 0),
    (0x10, Z + CEIL_DIST, 0, 0, 1673, -16294, 1),
    (0x10, Z - 4 * HEIGHT * Y_REPEAT - FLOOR_DIST, 1, 0, -16294, -1673, 1),
    (0x90, 5700, -134 & 255, -20, -11701, -11501, 2),
    (0x10, 4880, -129 & 255, 0, 0, 16384, 1),
)
MUTATIONS = ((0x533f4, 0x75, 1), (0x5349a, 0x7f, 2), (0x534c0, 7, 0),
             (0x53468, 0x8f, 3), (0x53561, 0x85, 0))


def signed8(value):
    return (value + 128) % 256 - 128


def check(memory, flags, query_z, animation_x, animation_z, sin, cos, intersection):
    height = HEIGHT * Y_REPEAT * 4
    sprite_z = Z + (height // 2 if flags & 0x80 else 0) - animation_z * Y_REPEAT * 4
    lower, upper = sprite_z + CEIL_DIST, sprite_z - height - FLOOR_DIST
    in_range = upper < query_z < lower
    offset = signed8(animation_x) + X_OFFSET
    if flags & 4:
        offset = -offset
    center = (WIDTH >> 1) + offset
    axis_x, axis_y = sin * X_REPEAT, cos * X_REPEAT
    x0, y0 = X - (axis_x * center >> 16), Y - (axis_y * center >> 16)
    x1, y1 = x0 + (axis_x * WIDTH >> 16), y0 + (axis_y * WIDTH >> 16)

    frame, sprite = bytearray(0xa8), bytearray(44)
    for offset, value in ((0, query_z), (0x50, MID_Y), (0x54, MID_X), (0x58, RADIUS), (0x60, flags),
                          (0x70, Y), (0x74, X), (0x9c, CEIL_DIST), (0xa0, FLOOR_DIST)):
        pack_into("<i", frame, offset, value)
    pack_into("<3iHH", sprite, 0, X, Y, Z, flags, TILE)
    pack_into("<BBb", sprite, 0x14, X_REPEAT, Y_REPEAT, X_OFFSET)
    pack_into("<h", sprite, 0x1c, ANGLE)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (SPRITE, bytes(sprite)), (HEIGHTS + 2 * TILE, pack("<h", HEIGHT)),
        (WIDTHS + 2 * TILE, pack("<h", WIDTH)),
        (ANIMATION + 4 * TILE, pack("<I", ((animation_x & 255) << 8) | ((animation_z & 255) << 16))),
        (SINE + 2 * ANGLE, pack("<h", sin)), (SINE + 2 * ((ANGLE + 0x600) & 2047), pack("<h", cos)),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    called, reached = [], []

    def observe(emu, address, _size, _data):
        if address != TEST:
            reached.append(address)
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, xx, yy, radius = unpack("<Iiii", emu.mem_read(sp, 16))
        regs = tuple(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        if regs != tuple(v & 0xffffffff for v in (MID_X, MID_Y, x0, y0)) or (ret, xx, yy, radius) != (
            0x5355e, x1, y1, RADIUS
        ):
            raise AssertionError("Wrong wall-sprite collision segment or search box")
        called.append(address)
        emu.reg_write(UC_X86_REG_EAX, intersection)
        emu.reg_write(UC_X86_REG_ESP, sp + 16)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (TEST, HIT, SKIP):
        cpu.hook_add(UC_HOOK_CODE, observe, begin=address, end=address)
    cpu.emu_start(START, 0, count=250)
    expected = HIT if in_range and intersection else SKIP
    if reached != [expected] or called != ([TEST] if in_range else []) or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong wall-sprite height, segment result, or stack")
    if unpack("<i", cpu.mem_read(FRAME + 0x28, 4))[0] != lower:
        raise AssertionError("Wrong wall-sprite bottom after animation or centering")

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
