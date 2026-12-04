"""Check sprite mask and alignment dispatch and face-sprite collision bounds."""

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
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, SKIP, WALL, FLOOR, FACE = 0x53216, 0x53baf, 0x533d7, 0x536f7, 0x5335a
HEAD_LOOKUP, HEAD_CONTINUATION = 0x53201, 0x53bbb
FRAME = STACK - 0xd4 - 0x8c
SPRITES, TILE_HEIGHT, ANIMATION, CLIP_LIST, SPRITE_HEAD = (
    DS + address for address in (0x2040a0, 0x1f4020, 0x1ed3a0, 0x195f50, 0x28891e)
)
INDEX, TILE, HEIGHT, REPEAT, Z = 17, 91, 68, 3, 2048
LEFT, RIGHT, TOP, BOTTOM = -10, 10, -12, 12
CEILING, FLOOR_CLEARANCE = 27, 35

# Clip mode, sprite flags, sprite point, query Z and the signed animation offset.
CASES = (
    (0, 0x1, (0, 0), 1700, 0),
    (0, 0x80, (0, 0), 1700, 0),
    (1, 0x110, (0, 0), 1700, 0),
    (1, 0x120, (0, 0), 1700, 0),
    (1, 0x130, (0, 0), 1700, 0),
    (2, 0x101, (0, 0), 1700, 0),
    (0, 0x1, (-11, 0), 1700, 0),
    (0, 0x1, (11, 0), 1700, 0),
    (0, 0x1, (0, -13), 1700, 0),
    (0, 0x1, (0, 13), 1700, 0),
    (0, 0x81, (10, -12), 2200, -31),
    (1, 0x100, (-10, 12), Z + CEILING, 0),
    (1, 0x100, (-10, 12), Z - HEIGHT * REPEAT * 4 - FLOOR_CLEARANCE, 0),
    (0, 0x81, (5, 1), 2130, 21),
)
MUTATIONS = (
    (0x53236, 0x74, 0), (0x53250, 0x85, 2), (0x5326c, 0x11, 2),
    (0x5329e, 0x8e, 7), (0x532d7, 1, 10), (0x5334d, 0x8f, 11), (0x53355, 0x8f, 12),
)


def execute(memory, start, stops, writes, registers):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in writes:
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    for register, value in registers:
        cpu.reg_write(register, value & 0xffffffff)
    reached = []

    def stop(emu, address, _size, _data):
        reached.append(address)
        emu.emu_stop()

    for address in stops:
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(start, 0, count=180)
    if len(reached) != 1 or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong clip sprite continuation or stack frame")
    return cpu, reached[0]


def check_head(memory):
    for sector, head in ((30, INDEX), (44, -1)):
        cpu, _ = execute(
            memory, HEAD_LOOKUP, (HEAD_CONTINUATION,),
            ((CLIP_LIST + 8, pack("<h", sector)), (SPRITE_HEAD + 2 * sector, pack("<h", head))),
            ((UC_X86_REG_EDX, 4),),
        )
        if cpu.reg_read(UC_X86_REG_EAX) != head & 0xffffffff:
            raise AssertionError("Wrong signed lookup of the sector's first sprite")


def check(memory, mode, flags, point, query_z, animation_offset):
    x, y = point
    frame, sprite = bytearray(0xa8), bytearray(44)
    for offset, value in ((0, query_z), (0x2c, RIGHT), (0x44, TOP), (0x48, LEFT), (0x4c, BOTTOM),
                          (0x9c, CEILING), (0xa0, FLOOR_CLEARANCE)):
        pack_into("<i", frame, offset, value)
    frame[0xa4] = mode
    pack_into("<3iHH", sprite, 0, x, y, Z, flags, TILE)
    sprite[0x15] = REPEAT
    cpu, continuation = execute(
        memory, START, (SKIP, WALL, FLOOR, FACE),
        ((FRAME, bytes(frame)), (SPRITES + INDEX * 44, bytes(sprite)), (TILE_HEIGHT + TILE * 2, pack("<h", HEIGHT)),
         (ANIMATION + TILE * 4, pack("<I", (animation_offset & 255) << 16))),
        ((UC_X86_REG_EBX, INDEX),),
    )
    enabled = (mode == 0 and bool(flags & 1)) or (mode == 1 and bool(flags & 0x100))
    alignment = flags & 0x30
    height = HEIGHT * REPEAT * 4
    sprite_z = Z + (height // 2 if flags & 0x80 else 0) - animation_offset * REPEAT * 4
    lower, upper = sprite_z + CEILING, sprite_z - height - FLOOR_CLEARANCE
    face_intersects = LEFT <= x <= RIGHT and TOP <= y <= BOTTOM and upper < query_z < lower
    expected = SKIP
    if enabled:
        expected = FACE if alignment == 0 and face_intersects else {16: WALL, 32: FLOOR}.get(alignment, SKIP)
    if expected != continuation:
        raise AssertionError("Wrong sprite alignment, box, or clearance decision")
    if expected in (FACE, WALL, FLOOR) and unpack("<2i", cpu.mem_read(FRAME + 0x70, 8)) != (y, x):
        raise AssertionError("Wrong saved sprite position")
    if expected == FACE and unpack("<i", cpu.mem_read(FRAME + 0x28, 4))[0] != lower:
        raise AssertionError("Wrong lower face-sprite bound")

FACE_LINE_CASES = (
    ((-11, 6), (130, 190), 6, 12),
    ((2, -4), (-150, 19), 4, 245),
    ((0, 0), (180, -190), 61, 0),
    ((1, 17), (150, 79), 0, 0),
)
FACE_LINE_MUTATIONS = ((0x53370, 0x7c, 0), (0x533af, 0x7c, 0), (0x5337f, 0x80, 0), (0x53367, 1, 1))


def check_face_lines(memory, delta, point, wall_distance, sprite_distance):
    dx, dy = delta
    x, y = point
    frame = bytearray(0xa8)
    for offset, value in ((0x3c, dy), (0x40, dx), (0x6c, INDEX), (0x70, y), (0x74, x), (0x98, wall_distance)):
        pack_into("<i", frame, offset, value)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    sprite = SPRITES + INDEX * 44
    cpu.mem_write(sprite + 0x12, bytes((sprite_distance,)))
    cpu.reg_write(UC_X86_REG_EBP, sprite)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    lines, stops = [], []

    def capture(emu, address, _size, _data):
        if address == SKIP:
            stops.append(address)
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, tag = unpack("<2I", emu.mem_read(sp, 8))
        args = tuple(
            ((emu.reg_read(reg) + 2**31) % 2**32) - 2**31
            for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        )
        lines.append((args, tag, ret))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (0x53bed, SKIP):
        cpu.hook_add(UC_HOOK_CODE, capture, begin=address, end=address)
    cpu.emu_start(FACE, 0, count=150)
    distance = wall_distance + 4 * sprite_distance
    vertical = distance if dx >= 0 else -distance
    horizontal = distance if dy >= 0 else -distance
    expected = [
        ((x - vertical, y - vertical, x - vertical, y + vertical), 0xc000 + INDEX, 0x53398),
        ((x + horizontal, y - horizontal, x - horizontal, y - horizontal), 0xc000 + INDEX, SKIP),
    ]
    if lines != expected or stops != [SKIP] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong face-sprite lines, tag, or continuation")


def verify_cases(memory, check_case, cases, mutations):
    for case in cases:
        check_case(memory, *case)
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check_case(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError("Unsupported executable SHA-256")
    memory = image(blob)
    check_head(memory)
    verify_cases(memory, check, CASES, MUTATIONS)
    verify_cases(memory, check_face_lines, FACE_LINE_CASES, FACE_LINE_MUTATIONS)
    result = json.dumps(dict(status="PASS", cases=2 + len(CASES) + len(FACE_LINE_CASES),
                             mutations=len(MUTATIONS) + len(FACE_LINE_MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
