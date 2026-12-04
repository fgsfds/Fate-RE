"""Check neartag sprite tags, forward projection, and vertical bounds."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_ESP

START, ACCEPT, SKIP = 0x5234a, 0x52493, 0x525e0
FRAME = STACK - 0xd4 - 0x68
SPRITES, TILE_HEIGHT, ANIMATION = (DS + offset for offset in (0x2040a0, 0x1f4020, 0x1ed3a0))
INDEX, TILE, HEIGHT, Y_REPEAT = 19, 82, 31, 7
ORIGIN = (-77, 283)
FORWARD, BEHIND = (13, 351), (-149, 245)
RAY = (117, 59, 202)
Z = 4800

# Low and high sprite tags, mode, position, ray vector, origin Z, sprite flags and animation offset.
CASES = (
    (5, 0, 1, FORWARD, RAY, 4500, 0, 0),
    (5, 0, 2, FORWARD, RAY, 4500, 0, 0),
    (0, -9, 2, FORWARD, RAY, 5070, 0x80, -11),
    (0, -9, 1, FORWARD, RAY, 4500, 0, 0),
    (5, 0, 3, BEHIND, RAY, 4500, 0, 0),
    (5, 0, 1, FORWARD, (0, 0, 202), 4500, 0, 0),
    (5, 0, 1, FORWARD, (117, 59, 0), Z, 0, 0),
    (5, 0, 1, FORWARD, (117, 59, 0), Z - HEIGHT * Y_REPEAT * 4, 0, 0),
    (5, 0, 1, FORWARD, RAY, 4800, 0, 31),
    (5, 0, 1, FORWARD, RAY, 5300, 0, -20),
    (5, 0, 1, FORWARD, RAY, 3500, 0, 0),
)
MUTATIONS = ((0x5235c, 2, 0), (0x52380, 1, 2), (0x523dc, 0x8f, 4),
             (0x5242c, 0x75, 2), (0x5247c, 0x8d, 6), (0x5248e, 0x8d, 7))


def check(memory, low, high, mode, point, ray, origin_z, flags, animation_z):
    x, y = point
    dx, dy, dz = ray
    frame, sprite = bytearray(0x88), bytearray(44)
    for offset, value in ((0xc, dy), (0x1c, dz), (0x20, origin_z), (0x28, ORIGIN[1]),
                          (0x3c, dx), (0x40, ORIGIN[0])):
        pack_into("<i", frame, offset, value)
    frame[0x84] = mode
    pack_into("<3iHH", sprite, 0, x, y, Z, flags, TILE)
    sprite[0x15] = Y_REPEAT
    pack_into("<hh", sprite, 0x26, low, high)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (SPRITES + 44 * INDEX, bytes(sprite)),
        (TILE_HEIGHT + 2 * TILE, pack("<h", HEIGHT)),
        (ANIMATION + 4 * TILE, pack("<I", (animation_z & 255) << 16)),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ESI, INDEX)
    stops = []

    def stop(emu, addr, _size, _data):
        stops.append(addr)
        emu.emu_stop()

    for addr in (ACCEPT, SKIP):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(START, 0, count=180)
    tag_matches = bool((low and mode & 1) or (high and mode & 2))
    dot = (x - ORIGIN[0]) * dx + (y - ORIGIN[1]) * dy
    norm = dx * dx + dy * dy
    projected = tag_matches and dot > 0 and norm != 0
    if unpack("<h", cpu.mem_read(FRAME + 0x50, 2))[0] != int(tag_matches):
        raise AssertionError("Wrong sprite tag flag")
    expected = SKIP
    if projected:
        height = HEIGHT * Y_REPEAT * 4
        bottom = Z + (height // 2 if flags & 0x80 else 0) - animation_z * Y_REPEAT * 4
        quotient = (abs(dz * dot) // norm) * (-1 if dz < 0 else 1)
        query = origin_z + quotient
        expected = ACCEPT if bottom - height <= query <= bottom else SKIP
        if unpack("<i", cpu.mem_read(FRAME, 4))[0] != query or unpack("<i", cpu.mem_read(FRAME + 0x18, 4))[0] != bottom:
            raise AssertionError("Wrong projected Z or animated sprite bottom")
    if stops != [expected] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong sprite height or facing continuation")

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
