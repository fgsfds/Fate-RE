"""Check clip-line search box construction and rejection on each wall edge."""

import argparse
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESP

START, SKIP_SECTOR, REJECT, FACING = 0x52c88, 0x53be2, 0x531d3, 0x52e3d
ENTRY, FRAME = STACK - 0xd4, STACK - 0xd4 - 0x8c
LINE_COUNT, QUEUE_COUNT, QUEUE, TABLE, SECTORS, WALLS = (
    DS + address for address in (0x289136, 0x28912e, 0x195f50, 0x1dfa60, 0x27c3a0, 0x2310a0)
)
FIRST, ENDPOINT = 17, 19
SQRT_VALUES = tuple(isqrt(i << 20) for i in range(2048))
SQRT_BYTES = pack("<2048H", *SQRT_VALUES)

# Sector, start, goal, wall distance and positions of wall endpoints relative to the search box.
CASES = (
    (-1, (9, 7), (30, -3), 12, (0, 0), (0, 0)),
    (3, (9, 7), (30, -3), 12, (0, 0), (1, 1)),
    (3, (4096, -301), (745, 774), 12, (-1, 0), (-3, 0)),
    (2, (25, -42), (-12, -21), 0, (2, 0), (2, 1)),
    (1, (28, 22), (-18, 5), 13, (0, -2), (0, -1)),
    (2, (18, 6), (5, 73), 0, (1, 3), (1, 2)),
    (82, (850, 1900), (50850, 1900), 80, (0, 2), (1, 1)),
    (2, (-52, 15), (58, -40), 28, (-1, -1), (2, 2)),
)
MUTATIONS = (
    (0x52ca5, 0x8d, 0), (0x52d26, 9, 1), (0x52df6, 0x8d, 2),
    (0x52e0c, 0x8d, 3), (0x52e22, 0x8e, 4), (0x52e38, 0x8d, 5),
)


def i32(value):
    return (value + 2**31) % 2**32 - 2**31


def check(memory, sector, start, goal, wall_distance, first_edge, second_edge):
    dx, dy = (end - origin for origin, end in zip(start, goal, strict=True))
    distance = abs(i32(dx * dx + dy * dy))
    highest_bit = distance.bit_length() - 1
    shift = (highest_bit - 9) & ~1 if highest_bit >= 11 else 0
    radius = ((SQRT_VALUES[distance >> shift] << (shift >> 1)) >> 10) + 1032 + wall_distance
    mid_x, mid_y = ((origin + end) >> 1 for origin, end in zip(start, goal, strict=True))
    left, right, top, bottom = mid_x - radius, mid_x + radius, mid_y - radius, mid_y + radius

    def coordinate(edge, low, high):
        return (low, high, high + 1, high + 5, low - 5, low - 1)[edge]

    x0, y0 = coordinate(first_edge[0], left, right), coordinate(first_edge[1], top, bottom)
    x1, y1 = coordinate(second_edge[0], left, right), coordinate(second_edge[1], top, bottom)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(ENTRY, pack("<7i", 0, goal[1], sector, wall_distance, 0, 0, 255))
    for address, data in (
        (LINE_COUNT, pack("<h", 14)), (QUEUE_COUNT, pack("<h", 99)), (QUEUE, pack("<h", 98)),
        (TABLE, SQRT_BYTES), (WALLS + 32 * FIRST, pack("<iih", x0, y0, ENDPOINT)),
        (WALLS + 32 * ENDPOINT, pack("<ii", x1, y1)),
    ):
        cpu.mem_write(address, data)
    if sector >= 0:
        cpu.mem_write(SECTORS + 40 * sector, pack("<hh", FIRST, 1))
    for reg, value in zip(
        (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESP),
        (start[0], start[1], 691, goal[0], ENTRY), strict=True
    ):
        cpu.reg_write(reg, value & 0xffffffff)
    reached = []

    def stop(emu, addr, _size, _data):
        reached.append(addr)
        emu.emu_stop()

    for addr in (SKIP_SECTOR, REJECT, FACING):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(START, 0, count=250)
    outside = max(x0, x1) < left or min(x0, x1) > right or max(y0, y1) < top or min(y0, y1) > bottom
    if reached != [SKIP_SECTOR if sector < 0 else REJECT if outside else FACING]:
        raise AssertionError("Wrong wall or initial-sector rejection")
    if cpu.mem_read(LINE_COUNT, 2) != b"\0\0" or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong line count or stack frame")
    if sector < 0:
        if unpack("<h", cpu.mem_read(QUEUE_COUNT, 2))[0] != 99:
            raise AssertionError("Invalid sector changed the work list")
        return
    if cpu.mem_read(QUEUE_COUNT, 2) != pack("<h", 1) or cpu.mem_read(QUEUE, 2) != pack("<h", sector):
        raise AssertionError("Wrong initial sector work list")
    for offset, expected in ((0x2c, right), (0x34, FIRST + 1), (0x38, 0), (0x3c, dy), (0x40, dx),
                             (0x44, top), (0x48, left), (0x4c, bottom), (0x50, mid_y), (0x54, mid_x),
                             (0x58, radius), (0x64, y1), (0x68, x1), (0x6c, FIRST), (0x70, y0), (0x74, x0)):
        if cpu.mem_read(FRAME + offset, 4) != pack("<i", expected):
            raise AssertionError(f"Wrong clip search field at {offset:#x}")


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
