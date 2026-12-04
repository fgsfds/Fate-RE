"""Verify polygon scanline mapping and removal of the next left/right sample pair."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import DESCENDING, FRAME, POOL
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

SETUP = 0x74110
MAP_CASES = ((0, 6, 200), (1, 18, 243), (4, 0, 202))
PAIR_CASES = (((7, 9, 2), (31, 15, 29), 0), ((4, 27, 4, 12), (17, 45, 31, 18), 1),
              ((22, 9, 5), (43, 16, 34), 2), ((32, 19), (10, 12), 0))


def engine(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    return cpu


def scanline_mapping(memory, chain, row, height):
    cpu = engine(memory)
    ax, ay, ratio = -619717, 1199047, 113052
    pos_x, pos_y = 149, -61611
    step_x, step_y = 33849, -7771
    for off, value in ((0x286a80, ax), (0x286a58, ay), (0x286bac, ratio),
                       (0x286ad0, pos_x), (0x286ad4, pos_y), (0x287e8c, height),
                       (0x286aa4, step_x), (0x286aa8, step_y)):
        cpu.mem_write(DS + off, pack("<i", value))
    cpu.mem_write(DS + 0x14003, bytes([chain]))
    cpu.mem_write(FRAME, pack("<i", row))
    calls = []

    def setup(emu, _address, _size, _user):
        calls.append((emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EBX)))
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, setup, begin=SETUP, end=SETUP)
    cpu.emu_start(0x5c1ca, 0x5c26f, count=400)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5c26f
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    scale = 4 if chain else 1
    assert calls == [(step_x * scale & 0xffffffff, step_y * scale & 0xffffffff)]
    ax, ay = ax * ratio >> 16, ay * ratio >> 16
    center = row + 1 - height // 2
    for off, expected in ((0x286a80, ax), (0x286a58, ay), (0x286ad0, pos_x + ax * center),
                          (0x286ad4, pos_y + ay * center)):
        assert unpack("<i", cpu.mem_read(DS + off, 4)) == (expected,)
    for off, expected in ((0x24, row), (0x28, center), (0x30, DS + POOL)):
        assert unpack("<i", cpu.mem_read(FRAME + off, 4)) == (expected,)


def span_pair(memory, descending, ascending, mode):
    cpu = engine(memory)
    row = 13
    base, other = DS + POOL, DS + POOL + 42
    pos_x, pos_y, step_x, step_y, width = 419, -616, 381, -774, 320
    cpu.mem_write(FRAME + 0x30, pack("<I", base))
    cpu.mem_write(FRAME + 0x24, pack("<i", row))
    cpu.mem_write(DS + DESCENDING + 4 * row, pack("<I", base + 2 * len(descending)))
    cpu.mem_write(base, pack(f"<{len(descending)}h", *descending))
    cpu.mem_write(other, pack(f"<{len(ascending)}h", *ascending))
    for off, value in ((0x286ad0, pos_x), (0x286ad4, pos_y), (0x286aa4, step_x),
                       (0x286aa8, step_y), (0x287e90, width)):
        cpu.mem_write(DS + off, pack("<i", value))
    cpu.mem_write(DS + 0x2891d7, bytes([mode]))
    left, right = min(descending), min(ascending) - 1
    endpoints = (0x5c73c, 0x5c375, 0x5c48e)
    end = endpoints[0 if left > right else 1 if mode == 0 else 2]
    for alternate in endpoints:
        if alternate != end:
            cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                         begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_EAX, row)
    cpu.emu_start(0x5c274, end, count=1200)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<i", cpu.mem_read(FRAME + 0x4c, 4)) == (left,)
    assert unpack("<i", cpu.mem_read(FRAME + 0x48, 4)) == (right,)
    for addr, samples in ((base, descending), (other, ascending)):
        expected = list(samples)
        order = (0, *range(len(expected) - 1, 0, -1))
        index = min(order, key=lambda i: expected[i])
        expected[index] = expected[-1]
        assert unpack(f"<{len(expected)}h", cpu.mem_read(addr, 2 * len(expected))) == tuple(expected)
    if left <= right:
        offset = left + 1 - width // 2
        for off, expected in ((0x18, right - left), (0x2c, offset), (0x50, pos_x + offset * step_x)):
            assert unpack("<i", cpu.mem_read(FRAME + off, 4)) == (expected,)
        assert cpu.reg_read(UC_X86_REG_EBP) == (offset * step_y - pos_y) & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_EAX) == row * 4
        assert cpu.reg_read(UC_X86_REG_EBX) == mode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in MAP_CASES:
        scanline_mapping(raw, *case)
    for case in PAIR_CASES:
        span_pair(raw, *case)
    mutations = ((0x5c249, 1, scanline_mapping, MAP_CASES[1]),
                 (0x5c2ac, 0x7f, span_pair, PAIR_CASES[1]),
                 (0x5c30f, 0x4c, span_pair, PAIR_CASES[3]))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(MAP_CASES) + len(PAIR_CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
