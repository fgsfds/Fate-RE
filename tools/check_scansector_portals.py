"""Check sector portal admission and camera-relative wall endpoints."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

CASES = (
    ((-4, 3), (28, 7), 5, 0, False),
    ((-4, 3), (28, 7), 5, 32, False),
    ((-4, 3), (28, 7), 5, 0, True),
    ((-4, 3), (28, 7), -1, 0, False),
    ((8, 100), (34, 100), 12, 0, False),
    ((300, 1000), (100, 1500), 12, 0, False),
)

def portal_case(memory, first, last, neighbor, flags, visited):
    cpu = engine(memory)
    walls, idx, end = DS + 0x2310a0, 51, 52
    camera_x, camera_y, depth = -413, 789, 3
    wall = walls + idx * 32
    cpu.mem_write(wall, pack("<iihhhH", first[0] + camera_x, first[1] + camera_y, end, -1, neighbor, flags))
    cpu.mem_write(walls + end * 32, pack("<ii", last[0] + camera_x, last[1] + camera_y))
    cpu.mem_write(FRAME + 0x1c, pack("<I", wall))
    cpu.mem_write(DS + 0x286ad0, pack("<ii", camera_x, camera_y))
    cpu.mem_write(DS + 0x289138, pack("<h", depth))
    cpu.mem_write(DS + 0x197b50 + 2 * depth, pack("<h", -2))
    cpu.mem_write(DS + 0x14029, bytes([1 << i for i in range(8)]))
    if neighbor >= 0:
        cpu.mem_write(DS + 0x1ecd20 + neighbor // 8, bytes([int(visited) << (neighbor % 8)]))
    cpu.emu_start(0x44da4, 0x44e92, count=150)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x44e92
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<ii", cpu.mem_read(FRAME + 0x14, 8)) == (last[0], first[0])
    assert cpu.reg_read(UC_X86_REG_EBP) == first[1]
    assert cpu.reg_read(UC_X86_REG_ECX) == last[1]
    cross = first[0] * last[1] - last[0] * first[1]
    length = (last[0] - first[0]) ** 2 + (last[1] - first[1]) ** 2
    queued = (neighbor >= 0 and not flags & 32 and not visited
              and -262144 <= cross < 262144 and (cross * cross >> 5) <= length)
    assert unpack("<h", cpu.mem_read(DS + 0x289138, 2)) == (depth + queued,)
    assert unpack("<h", cpu.mem_read(DS + 0x197b50 + depth * 2, 2)) == (neighbor if queued else -2,)

def projection_case(memory, first_wall, previous_connected):
    cpu = engine(memory)
    wall = 51
    x, y, next_x, next_y = -39825, 28893, 51312, 2358
    cos, sin = 14539, -7589
    saved_x, saved_y = -113728, 917293
    cpu.mem_write(FRAME + 0x0c, pack("<iiii", saved_x, saved_y, next_x, x))
    cpu.mem_write(FRAME + 0x2c, pack("<i", wall if first_wall else wall - 4))
    cpu.mem_write(FRAME + 0x34, pack("<i", wall))
    cpu.mem_write(DS + 0x2310a0 + (wall - 1) * 32 + 8, pack("<h", wall if previous_connected else wall + 1))
    cpu.mem_write(DS + 0x286ac8, pack("<i", cos))
    cpu.mem_write(DS + 0x286af8, pack("<i", sin))
    cpu.reg_write(UC_X86_REG_EBP, y)
    cpu.reg_write(UC_X86_REG_ECX, next_y)
    cpu.emu_start(0x44e92, 0x44f1a, count=120)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x44f1a
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    reuse = previous_connected and not first_wall
    expected_x = saved_x if reuse else (y * cos - x * sin) >> 6
    expected_y = saved_y if reuse else (x * cos + y * sin) >> 6
    assert unpack("<i", cpu.mem_read(FRAME + 4, 4)) == (expected_x,)
    assert cpu.reg_read(UC_X86_REG_EBP) == expected_y & 0xffffffff
    assert cpu.reg_read(UC_X86_REG_ESI) == -next_x & 0xffffffff
    assert cpu.reg_read(UC_X86_REG_EAX) == next_y
    assert cpu.reg_read(UC_X86_REG_EBX) == cos
    assert cpu.reg_read(UC_X86_REG_EDI) == sin & 0xffffffff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        portal_case(raw, *case)
    projections = ((True, True), (False, True), (False, False))
    for case in projections:
        projection_case(raw, *case)
    mutations = ((0x44e03, 0x84, portal_case, CASES[1]), (0x44e2a, 0x74, portal_case, CASES[2]),
                 (0x44e76, 0x7e, portal_case, CASES[0]), (0x44e9b, 0x75, projection_case, projections[0]))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + len(projections), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
