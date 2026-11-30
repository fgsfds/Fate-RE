"""Check wall-aligned hitscan sprite edges, sidedness, and height."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, INTERSECT, EXIT = 0x519a6, 0x5272c, 0x51f84
FRAME, OUTPUTS = STACK - 0x8c, 0x3e0000
SPRITES, SINE, WIDTH, HEIGHT, ANIM = (
    DS + offset for offset in (0x2040a0, 0x2300a0, 0x1f2020, 0x1f4020, 0x1ed3a0)
)
SPRITE, SECTOR, TILE = 19, 17, 61
CENTER = (60, 9, 1510)
ORIGIN, RAY = (-40, 9, 1460), (100, 0, 20)
TILE_WIDTH, TILE_HEIGHT, REPEAT = 32, 32, 4
BEST, NEAR, HIT = (400, 50), (-30, 11), CENTER[:2]
CARDINAL = (0, 16384, 0, -16384)

# Extra flags, angle, sprite X offset, tile animation XY offsets, hit Z, best XY and ray result.
CASES = (
    (0, 0, 0, (0, 0), 1400, BEST, True),
    (0x40, 0, 0, (0, 0), 1400, BEST, True),
    (0x40, 1024, 0, (0, 0), 1400, BEST, True),
    (4, 1024, -3, (5, -4), 1400, BEST, True),
    (0, 0, 0, (0, 0), 1510, BEST, True),
    (0x80, 0, 0, (0, 0), 1610, BEST, True),
    (0, 0, 0, (0, 0), 1400, NEAR, True),
    (0, 0, 0, (0, 0), 1400, BEST, False),
    (0, 0, 0, (0, 0), 998, BEST, True),
    (0, 0, 0, (0, 0), 1110, BEST, True),
)
MUTATIONS = (
    (0x519b7, 9, 3), (0x51a6e, 0x20, 1), (0x51b5e, 1, 9),
    (0x51b60, 0x40, 5), (0x51bba, 0x8f, 4),
)


def check(memory, extra_flags, angle, sprite_offset, animation, z, best, intersects):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xb4)
    flags = 0x110 | extra_flags
    for offset, value in (
        (0, ORIGIN[2]), (4, ORIGIN[1]), (8, ORIGIN[0]), (0x5c, CENTER[2]),
        (0x60, flags), (0x64, SPRITE), (0x6c, CENTER[0]), (0x74, SECTOR),
        (0x90, RAY[0]), (0x94, RAY[1]), (0x98, RAY[2]),
    ):
        pack_into("<i", frame, offset, value)
    for i in range(6):
        pack_into("<I", frame, 0x9c + i * 4, OUTPUTS + i * 4)
    cpu.mem_write(FRAME, bytes(frame))
    before = (-1, 7, 27, *best, -77)
    cpu.mem_write(OUTPUTS, pack("<6i", *before))
    record = bytearray(44)
    pack_into("<3i2h", record, 0, *CENTER, flags, TILE)
    pack_into("<2Bb", record, 0x14, REPEAT, REPEAT, sprite_offset)
    pack_into("<h", record, 0x1c, angle)
    target = SPRITES + 44 * SPRITE
    cpu.mem_write(target, bytes(record))
    cpu.mem_write(WIDTH + 2 * TILE, pack("<h", TILE_WIDTH))
    cpu.mem_write(HEIGHT + 2 * TILE, pack("<h", TILE_HEIGHT))
    for i, sine in enumerate(CARDINAL):
        cpu.mem_write(SINE + 2 * 512 * i, pack("<h", sine))
    xoff, yoff = animation
    cpu.mem_write(ANIM + 4 * TILE, pack("<I", ((xoff & 255) << 8) | ((yoff & 255) << 16)))
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_ESI, target), (UC_X86_REG_EBP, CENTER[1])):
        cpu.reg_write(reg, value)

    lead = sprite_offset + xoff
    if flags & 4:
        lead = -lead
    lead += TILE_WIDTH // 2
    sx = CARDINAL[angle // 512] * REPEAT
    sy = CARDINAL[((angle + 0x600) & 0x7ff) // 512] * REPEAT
    ax, ay = CENTER[0] - (sx * lead >> 16), CENTER[1] - (sy * lead >> 16)
    bx, by = ax + (sx * TILE_WIDTH >> 16), ay + (sy * TILE_WIDTH >> 16)
    front = ((ax - ORIGIN[0]) * (by - ORIGIN[1]) >=
             (bx - ORIGIN[0]) * (ay - ORIGIN[1]))
    calls = []

    def segment(emu, _address, _size, _data):
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, vy, vz, x1, y1, x2, y2, xp, yp, zp = unpack("<I6i3I", emu.mem_read(stack, 40))
        regs = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        assert tuple(emu.reg_read(r) for r in regs) == tuple(v & 0xffffffff for v in (*ORIGIN, RAY[0]))
        assert (vy, vz, x1, y1, x2, y2) == (*RAY[1:], ax, ay, bx, by)
        assert (xp, yp, zp) == (FRAME + 0x30, FRAME + 0x2c, FRAME + 0x28)
        for address, value in zip((xp, yp, zp), (*HIT, z)):
            emu.mem_write(address, pack("<i", value))
        emu.reg_write(UC_X86_REG_ESP, stack + 40)
        emu.reg_write(UC_X86_REG_EIP, ret)
        emu.reg_write(UC_X86_REG_EAX, int(intersects))
        calls.append((ax, ay, bx, by))

    cpu.hook_add(UC_HOOK_CODE, segment, begin=INTERSECT, end=INTERSECT)
    cpu.emu_start(ENTRY, EXIT, count=500)
    reaches_segment = not flags & 0x40 or front
    assert calls == ([(ax, ay, bx, by)] if reaches_segment else [])
    distance = sum(abs(x - o) for x, o in zip(HIT, ORIGIN))
    nearest = sum(abs(x - o) for x, o in zip(best, ORIGIN))
    height = TILE_HEIGHT * REPEAT * 4
    bottom = CENTER[2] + (height // 2 if flags & 0x80 else 0) - yoff * REPEAT * 4
    accepted = reaches_segment and intersects and distance <= nearest and bottom - height < z < bottom
    expected = (SECTOR, -1, SPRITE, *HIT, z) if accepted else before
    assert unpack("<h2xh2xh2x3i", cpu.mem_read(OUTPUTS, 24)) == expected
    assert cpu.reg_read(UC_X86_REG_EIP) == EXIT and cpu.reg_read(UC_X86_REG_ESP) == FRAME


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
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
