"""Check polygon fill row bounds, edge buckets and fixed-point x samples."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_clippoly_first_pass import RX1, RY1, IN_LINKS, trunc
from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

BEGIN, EDGE_WALK, END = 0x5bfb7, 0x5c1be, 0x5c1ca
FRAME = STACK - 0x70
POOL, ASCENDING, DESCENDING = 0x1a8960, 0x1e2a60, 0x1e4d20
F = 1 << 16
CASES = (
    ((((2*F, 3*F), (11*F, 3*F), (11*F, 9*F), (2*F, 9*F)),), 20, False),
    ((((3*F, 2*F + 13765), (18*F, 8*F + 19761), (7*F, 13*F + 301)),), 20, False),
    ((((4*F, 7*F), (9*F+20, 7*F+2180), (11*F, 7*F+6310)),), 20, False),
    ((((2*F, 2*F), (12*F, 4*F), (9*F, 11*F)),
      ((19*F, 2*F), (25*F, 9*F), (15*F, 11*F))), 20, False),
    ((((2*F, -3*F), (11*F, 3*F), (10*F, 20*F)),), 13, True),
)
MUTATIONS = ((0x5c01c, 15, 0), (0x5c068, 40, 0),
             (0x5c145, 0x3b, 1), (0x5c1a8, 0x29, 1))


def check(memory, loops, height, bounds_only):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(DS + 0x287e8c, pack("<I", height))
    coordinates = [point for loop in loops for point in loop]
    successors, base = [], 0
    for loop in loops:
        successors.extend(base + (i + 1) % len(loop) for i in range(len(loop)))
        base += len(loop)
    for index, (x, y) in enumerate(coordinates):
        for table, value in ((RX1, x), (RY1, y), (IN_LINKS, successors[index])):
            cpu.mem_write(DS + table + 4 * index, pack("<i", value))
    low = max(0, min(y >> 16 for _, y in coordinates))
    high = min(height - 1, max(y >> 16 for _, y in coordinates))
    asc = {row: [] for row in range(low, high + 1)}
    desc = {row: [] for row in range(low, high + 1)}
    for row in range(height):
        for table in (ASCENDING, DESCENDING):
            cpu.mem_write(DS + table + 4 * row, b"\x34\x30\x37\x00")
    cpu.reg_write(UC_X86_REG_EAX, len(coordinates))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    stop = EDGE_WALK if bounds_only else END
    cpu.emu_start(BEGIN, stop, count=2500)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<i", cpu.mem_read(FRAME, 4)) == (low,)
    assert unpack("<i", cpu.mem_read(FRAME + 8, 4)) == (high,)
    if not bounds_only:
        for current in reversed(range(len(coordinates))):
            (x0, y0), (x1, y1) = coordinates[current], coordinates[successors[current]]
            if y0 >> 16 == y1 >> 16:
                continue
            step = trunc((x1 - x0) << 16, y1 - y0)
            start_x, start_y, stop_y, bucket = (x0, y0, y1, asc) if y0 < y1 else (x1, y1, y0, desc)
            start = start_y >> 16
            fraction = (start << 16) + 65535 - start_y
            x = start_x + (fraction * step >> 16)
            for row in range(start, stop_y >> 16):
                bucket[row].append(x >> 16)
                x += step
    for row in range(height):
        for table, offset, bucket in ((ASCENDING, 42, asc), (DESCENDING, 0, desc)):
            current, = unpack("<I", cpu.mem_read(DS + table + 4 * row, 4))
            if row not in bucket:
                assert current == 0x373034
                continue
            start = DS + POOL + 84 * (row - low) + offset
            assert current == start + 2 * len(bucket[row]), (row, hex(table))
            for i, expected in enumerate(bucket[row]):
                assert unpack("<h", cpu.mem_read(start + 2 * i, 2)) == (expected,), (row, hex(table), i)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check(raw, *case)
    for address, replacement, witness in MUTATIONS:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
