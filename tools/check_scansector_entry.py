"""Check sector scan entry, sprite filtering, and the first wall bounds."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

SECTOR, VISIBLE, SPRITES, HEADS, NEXT = 0x27c3a0, 0x2710a0, 0x2040a0, 0x28891e, 0x1f9ca0
COUNTER, SHOWN, SEEN = 0x287e84, 0x1ec6a0, 0x1ecd20
CASES = ((1, 0, 0), (0, 1, 0), (1, 1, 1024))
SPRITE_CASES = ((1, 44, 8, 0, 21, 17), (3, 26, 10, 0x8000, 21, 17),
                (5, -128, 4, 0, 9, 9), (7, -90, 1, 0x10, 9, 9),
                (9, 31, 0, 0, 0, 15), (11, 31, 0, 0, 9, 0))

def write(cpu, offset, value, width=4):
    cpu.mem_write(DS + offset, (value & ((1 << (width * 8)) - 1)).to_bytes(width, "little"))

def read(cpu, offset, width=4):
    return int.from_bytes(cpu.mem_read(DS + offset, width), "little")

def sprite_case(memory, automap, allow_hidden, used):
    cpu = engine(memory)
    sector, wall_begin, wall_count = 19, 321, 18
    cpu.mem_write(FRAME, pack("<I", sector))
    cpu.reg_write(UC_X86_REG_EAX, sector)
    write(cpu, 0x2891d8, automap, 1)
    write(cpu, 0x2891d9, allow_hidden, 1)
    write(cpu, COUNTER, used)
    write(cpu, 0x286ad0, 100)
    write(cpu, 0x286ad4, -171)
    write(cpu, 0x286ac8, 123)
    write(cpu, 0x286af8, -78)
    write(cpu, SHOWN + sector // 8, 0x40, 1)
    write(cpu, SEEN + sector // 8, 0x20, 1)
    write(cpu, HEADS + sector * 2, SPRITE_CASES[0][0], 2)
    cpu.mem_write(DS + 0x14029, bytes([1 << i for i in range(8)]))
    cpu.mem_write(DS + SECTOR + sector * 40, pack("<hh", wall_begin, wall_count))
    write(cpu, 0x289130, 143, 2)
    write(cpu, 0x289132, 86, 2)
    expected = []
    for i, (index, x, y, flags, xr, yr) in enumerate(SPRITE_CASES):
        raw = bytearray([index] * 44)
        raw[:14] = pack("<iiiH", x + 100, y - 171, 898, flags)
        raw[20:22] = bytes([xr, yr])
        cpu.mem_write(DS + SPRITES + index * 44, bytes(raw))
        next_sprite = SPRITE_CASES[i + 1][0] if i + 1 < len(SPRITE_CASES) else -1
        write(cpu, NEXT + 2 * index, next_sprite, 2)
        if used < 1024 and xr and yr and (allow_hidden or not flags & 0x8000):
            if flags & 0x30 or x * 123 - y * 78 > 0:
                raw[30:32] = pack("<H", index)
                expected.append(bytes(raw))
    cpu.emu_start(0x44be0, 0x4521e, count=1200)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x4521e
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert read(cpu, SHOWN + sector // 8, 1) == 0x40 | ((1 << (sector & 7)) if automap else 0)
    assert read(cpu, SEEN + sector // 8, 1) == 0x20 | (1 << (sector & 7))
    assert read(cpu, 0x289138, 2) == 0
    assert read(cpu, COUNTER) == used + len(expected)
    for slot, record in enumerate(expected, used):
        assert cpu.mem_read(DS + VISIBLE + slot * 44, 44) == record
    for off, value in ((0x20, 143), (0x24, 86), (0x28, wall_begin + wall_count),
                       (0x2c, wall_begin), (0x30, 143), (0x34, wall_begin)):
        assert unpack("<H", cpu.mem_read(FRAME + off, 2)) == (value,)
    assert unpack("<I", cpu.mem_read(FRAME + 0x1c, 4)) == (DS + 0x2310a0 + wall_begin * 32,)

def negative_case(memory):
    cpu = engine(memory)
    cpu.mem_write(FRAME, pack("<I", 0x0000ffff))
    cpu.reg_write(UC_X86_REG_EAX, 0x0000ffff)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=0x44c10, end=0x44c10)
    cpu.emu_start(0x44be0, 0x44764, count=20)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x44764
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    negative_case(raw)
    for case in CASES:
        sprite_case(raw, *case)
    mutations = ((0x44c63, 0, CASES[0]), (0x44cc9, 0x7f, CASES[0]),
                 (0x44c8e, 5, CASES[2]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            sprite_case(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=1 + len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
