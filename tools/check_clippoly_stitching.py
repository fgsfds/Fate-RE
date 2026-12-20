"""Verify the cost-based reconnection of clipped polygon boundary edges."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_clippoly_first_pass import CUTS, FRAME, RX1, RX2, RY1, RY2, IN_LINKS, OUT_LINKS
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_EIP, UC_X86_REG_ESP

PASSES = (
    (0x5b5ce, 0x5b5d8, RX2, RY2, OUT_LINKS),
    (0x5b90f, 0x5b919, RX1, RY1, IN_LINKS),
    (0x5bc5c, 0x5bc66, RX2, RY2, OUT_LINKS),
    (0x5bf9f, 0x5bfa9, RX1, RY1, IN_LINKS),
)
CASES = (
    (((1, 1), (10, 10), (10, 9), (2, 2)), (1, 2, 3, 0), (0, 2)),
    (((-7, -7), (8, 9), (-7, -7), (8, 9)), (1, 2, 3, 0), (0, 2)),
    (((-11, 8), (12, 10), (18, -41), (-42, 7), (23, 71), (10, 21)), (1, 2, 3, 4, 5, 0), (4, 0, 2)),
    (((57, 15), (-29, 4), (-15, 55), (2, 18), (81, 52), (29, -10), (7, 20), (11, 64)),
     (1, 2, 3, 4, 5, 6, 7, 0), (2, 0, 6, 4)),
    (((9, 2), (4, 5)), (1, 0), (0,)),
    (((2, 3), (5, 7)), (1, 0), ()),
)
MUTATIONS = ((0x5b590, 0x7f, 0, 1), (0x5b595, 0x2c, 0, 0),
             (0x5bc23, 0x44, 2, 0))


def check(memory, stage, points, successors, cuts, *, visited=None):
    begin, end, x_array, y_array, link_array = PASSES[stage]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for i, (x, y) in enumerate(points):
        for array, value in ((x_array, x << 16), (y_array, y << 16), (link_array, successors[i])):
            cpu.mem_write(DS + array + i * 4, pack("<i", value))
    for i, vertex in enumerate(cuts):
        cpu.mem_write(DS + CUTS + i * 2, pack("<H", vertex))
    cpu.mem_write(FRAME + 0x4c, pack("<I", len(cuts)))
    cpu.reg_write(UC_X86_REG_EBX, 1)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    if visited is not None:
        cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, size, user: visited.add(pc))
    cpu.emu_start(begin, end, count=6000)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def distance(a, b):
        return abs(points[a][0] - points[b][0]) + abs(points[a][1] - points[b][1])

    expected = list(successors)
    for i, a in enumerate(cuts):
        for b in cuts[:i]:
            end_a, end_b = expected[a], expected[b]
            if distance(a, end_b) + distance(b, end_a) < distance(a, end_a) + distance(b, end_b):
                expected[a], expected[b] = end_b, end_a
    assert [unpack("<i", cpu.mem_read(DS + link_array + i * 4, 4))[0]
            for i in range(len(points))] == expected
    assert [unpack("<H", cpu.mem_read(DS + CUTS + i * 2, 2))[0] for i in range(len(cuts))] == list(cuts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for stage in range(len(PASSES)):
        for case in CASES:
            check(raw, stage, *case)
    for address, replacement, stage, witness in MUTATIONS:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), stage, *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(PASSES) * len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
