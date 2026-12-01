"""Check wall scan records, bunch boundaries, and the sector-stack continuation."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

SCANS, BUNCHES, STACK = 0x289130, 0x289132, 0x289138
WALL_INDEX, NEXT, FIRST, LAST = 0x1c2160, 0x1d8560, 0x1d7560, 0x1d9560
LEFT, RIGHT = 0x1c5160, 0x1c3160
WALLS = 0x2310a0
CASES = ((False, False, 0), (True, False, 1), (False, True, 0))

def put(cpu, offset, value, width=2):
    cpu.mem_write(DS + offset, (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little"))

def get(cpu, offset, width=2):
    return int.from_bytes(cpu.mem_read(DS + offset, width), "little", signed=True)

def record_case(memory):
    cpu = engine(memory)
    index, sector, wall = 4, 7, 110
    x0, y0, x1, y1 = -311, 274, 922, 1381
    put(cpu, SCANS, index)
    cpu.reg_write(UC_X86_REG_ESI, index)
    cpu.reg_write(UC_X86_REG_EAX, index * 4)
    cpu.reg_write(UC_X86_REG_EBP, y0)
    for offset, value in ((0, sector), (4, x0), (12, x1), (16, y1), (0x34, wall)):
        cpu.mem_write(FRAME + offset, pack("<i", value))
    cpu.emu_start(0x4517c, 0x451cc, count=80)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x451cc
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert get(cpu, SCANS) == index + 1
    assert get(cpu, NEXT + index * 2) == index + 1
    assert get(cpu, 0x1dbde0 + index * 2) == sector
    assert get(cpu, WALL_INDEX + index * 2) == wall
    for offset, expected in ((0x1cd160, x0), (0x1cb160, x1), (0x1d1160, y0), (0x1cf160, y1)):
        assert get(cpu, offset + index * 4, 4) == expected

def bunch_case(memory, disconnected, touching, depth):
    cpu = engine(memory)
    put(cpu, SCANS, 6)
    put(cpu, BUNCHES, 1)
    put(cpu, STACK, depth)
    cpu.mem_write(FRAME + 0x20, pack("<ii", 3, 1))
    lefts = (0, 15, 24)
    rights = (15 if touching else 12, 22, 35)
    for i, scan in enumerate(range(3, 6)):
        wall = 110 + i
        nxt = (scan + 1) if scan < 5 else 3
        put(cpu, WALL_INDEX + scan * 2, wall)
        put(cpu, NEXT + scan * 2, nxt)
        put(cpu, LEFT + scan * 4, lefts[i], 4)
        put(cpu, RIGHT + scan * 4, rights[i], 4)
        next_wall = wall + 1 if wall < 112 else 110
        if disconnected and i == 0:
            next_wall = 200
        put(cpu, WALLS + 32 * wall + 8, next_wall)
    end, other = (0x44c25, 0x44764) if depth else (0x44764, 0x44c25)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x4522d, end, count=270)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    split = disconnected or touching
    assert get(cpu, BUNCHES) == (3 if split else 2)
    expected = ((4, 5), (3, 3)) if split else ((3, 5),)
    assert tuple((get(cpu, FIRST + 2 * i), get(cpu, LAST + 2 * i)) for i in range(1, 1 + len(expected))) == expected
    assert tuple(get(cpu, NEXT + 2 * i) for i in range(3, 6)) == (-1 if split else 4, 5, -1)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    record_case(raw)
    for case in CASES:
        bunch_case(raw, *case)
    mutations = ((0x45271, 0x7e, CASES[2]), (0x452d7, 0x7d, CASES[0]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            bunch_case(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=1 + len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
