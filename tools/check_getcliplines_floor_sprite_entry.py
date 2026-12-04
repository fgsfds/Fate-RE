"""Check floor-sprite clearance, one-sidedness, flips, and projection inputs."""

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
    UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, CORNER, SKIP = 0x536f7, 0x53819, 0x53baf
FRAME = STACK - 0xd4 - 0x8c
SPRITE, WIDTHS, HEIGHTS, ANIMATION, SINE = (
    DS + address for address in (0x2040a0 + 44 * 17, 0x1f2020, 0x1f4020, 0x1ed3a0, 0x2300a0)
)
Z, ANGLE, TILE, CEILING, FLOOR = 3700, 1723, 91, 32, 48
WIDTH, HEIGHT, REPEAT_X, REPEAT_Y = 42, 27, 7, 13
OFFSET_X, OFFSET_Y, SIN, COS = -9, 15, 13811, -8834
CASES = (
    (0x20, Z + CEILING, 0, 0),
    (0x20, Z - FLOOR, 0, 0),
    (0x60, Z + 7, 7, 8),
    (0x60, Z - 17, -33, 21),
    (0x68, Z - 11, 1, -1),
    (0x68, Z + 15, -55, -49),
    (0x2c, Z, 34, 102),
    (0x24, Z + 4, -128, -127),
)
MUTATIONS = ((0x5371d, 0x8f, 0), (0x5374b, 0x85, 2), (0x5378e, 0x7f, 6),
             (0x5379b, 0x7f, 6), (0x537a6, 3, 7))


def check(memory, flags, query, ax, ay):
    frame, sprite = bytearray(0xa8), bytearray(44)
    for offset, value in ((0, query), (0x60, flags), (0x9c, CEILING), (0xa0, FLOOR)):
        pack_into("<i", frame, offset, value)
    pack_into("<iHH", sprite, 8, Z, flags, TILE)
    pack_into("<BBbb", sprite, 0x14, REPEAT_X, REPEAT_Y, OFFSET_X, OFFSET_Y)
    pack_into("<h", sprite, 0x1c, ANGLE)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (SPRITE, bytes(sprite)), (WIDTHS + 2 * TILE, pack("<h", WIDTH)),
        (HEIGHTS + 2 * TILE, pack("<h", HEIGHT)), (SINE + 2 * ANGLE, pack("<h", SIN)),
        (SINE + 2 * ((ANGLE + 512) & 2047), pack("<h", COS)),
        (ANIMATION + 4 * TILE, pack("<I", ((ax & 255) << 8) | ((ay & 255) << 16))),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    stops = []

    def stop(emu, address, _size, _data):
        stops.append(address)
        emu.emu_stop()

    for address in (CORNER, SKIP):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=180)
    hidden = bool(flags & 0x40) and (query > Z) == (not flags & 8)
    accepted = Z - FLOOR < query < Z + CEILING and not hidden
    if stops != [CORNER if accepted else SKIP] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong floor-sprite clearance, sidedness, or continuation")
    if unpack("<i", cpu.mem_read(FRAME + 0x28, 4))[0] != Z + CEILING:
        raise AssertionError("Wrong lower floor-sprite bound")
    if not accepted:
        return
    dx = (ax + OFFSET_X) * (-1 if flags & 4 else 1)
    dy = (ay + OFFSET_Y) * (-1 if flags & 8 else 1)
    x_basis = ((WIDTH >> 1) + dx) * REPEAT_X
    y_basis = ((HEIGHT >> 1) + dy) * REPEAT_Y
    saved = (REPEAT_Y, SIN, COS, HEIGHT, WIDTH, y_basis, x_basis)
    if unpack("<7i", cpu.mem_read(FRAME + 0xc, 28)) != saved:
        raise AssertionError("Wrong floor-sprite dimensions or corner basis")
    inputs = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_ESI
    ))
    if inputs != tuple(value & 0xffffffff for value in (SIN, x_basis, REPEAT_X, y_basis, y_basis, COS)):
        raise AssertionError("Wrong floor-sprite projection registers")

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
