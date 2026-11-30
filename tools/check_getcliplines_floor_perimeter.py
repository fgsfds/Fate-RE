"""Check floor-sprite facing-edge selection, box tests, and emitted collision lines."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, BOX, ADD_LINE, NEXT = 0x53939, 0x4c1b2, 0x53bed, 0x53baf
FRAME = STACK - 0xd4 - 0x8c
QUAD_X, QUAD_Y = DS + 0x1990b0, DS + 0x199110
MID_X, MID_Y, RADIUS, INDEX = 49, 38, 20, 17
QUAD = ((0, 0), (11, 0), (11, 13), (0, 13))
BOX_RETURNS = (0x53994, 0x53a2f, 0x53ad5, 0x53b6c)
CASES = (
    (QUAD, (-4, -3), 2, -5, {0, 1, 2, 3}),
    (QUAD, (6, 20), -6, 7, {1}),
    (QUAD, (16, 5), 7, 3, {2}),
    (QUAD, (-4, 5), 2, -6, {3}),
    (QUAD, (4, 5), 8, -2, set()),
    (QUAD, (11, 5), -4, 1, {0, 1, 2, 3}),
    (QUAD, (16, 20), -5, -9, {2}),
    (((16, -4), (21, 11), (4, 17), (0, 2)), (0, 19), 0, 8, {1, 2, 3}),
)
MUTATIONS = (
    (0x53997, 0x85, 0), (0x53a01, 0x7c, 1), (0x53ad8, 0x85, 2),
    (0x53ba7, 0xf0, 3), (0x53aa8, 0x7f, 5), (0x539bb, 0x80, 0),
)


def i32(value):
    return (value + 2**31) % 2**32 - 2**31


def check(memory, quad, origin, a, b, hits):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = quad
    origin_x, origin_y = origin
    frame = bytearray(0xa8)
    for offset, value in ((4, origin_y), (8, origin_x), (0x24, a), (0x50, MID_Y), (0x54, MID_X),
                          (0x58, RADIUS), (0x6c, INDEX)):
        pack_into("<i", frame, offset, value)
    starts = (quad[1], quad[3], quad[2], quad[0])
    ends = (quad[0], quad[2], quad[1], quad[3])
    offset_lines = (
        (x1 - b, y1 + a, x0 + a, y0 + b),
        (x3 + b, y3 - a, x2 - a, y2 - b),
        (x2 - a, y2 - b, x1 - b, y1 + a),
        (x0 + a, y0 + b, x3 + b, y3 - a),
    )

    def faces(i, j):
        x, y = quad[i]
        u, v = quad[j]
        return i32((x - origin_x) * (v - origin_y)) < i32((u - origin_x) * (y - origin_y))

    first = 0 if faces(0, 1) else 1 if faces(2, 3) else None
    second = 2 if faces(1, 2) else 3 if faces(3, 0) else None
    expected_calls = []
    for edge in (first, second):
        if edge is None:
            continue
        expected_calls.append((BOX, edge))
        if edge in hits:
            expected_calls.append((ADD_LINE, edge))

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(QUAD_X, pack("<4i", x0, x1, x2, x3))
    cpu.mem_write(QUAD_Y, pack("<4i", y0, y1, y2, y3))
    cpu.reg_write(UC_X86_REG_EAX, b & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EBP, origin_y & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls, stops = [], []

    def capture(emu, address, _size, _data):
        if address == NEXT:
            stops.append(address)
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        args = tuple(i32(emu.reg_read(reg)) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX
        ))
        call_index = len(calls)
        if call_index >= len(expected_calls) or address != expected_calls[call_index][0]:
            raise AssertionError("Unexpected floor-sprite call")
        edge = expected_calls[call_index][1]
        calls.append((address, edge))
        if address == BOX:
            if (ret, args, unpack("<3i", emu.mem_read(sp + 4, 12))) != (
                BOX_RETURNS[edge], (MID_X, MID_Y, *starts[edge]), (*ends[edge], RADIUS)
            ):
                raise AssertionError("Wrong floor-sprite box-test arguments or return")
            emu.reg_write(UC_X86_REG_EAX, int(edge in hits))
            release = 16
        else:
            tag, = unpack("<I", emu.mem_read(sp + 4, 4))
            if (ret, args, tag) != (0x53a72 if edge < 2 else NEXT, offset_lines[edge], 0xc000 + INDEX):
                raise AssertionError("Wrong floor-sprite collision line, tag, or return")
            release = 8
        emu.reg_write(UC_X86_REG_ESP, sp + release)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (BOX, ADD_LINE, NEXT):
        cpu.hook_add(UC_HOOK_CODE, capture, begin=address, end=address)
    cpu.emu_start(START, 0, count=250)
    if calls != expected_calls or stops != [NEXT] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong floor-sprite edge sequence or stack continuation")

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
