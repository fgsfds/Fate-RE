"""Check projected floor-sprite corners, clipping offsets, and sprite scan traversal."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_getcliplines_sprite_gates import FRAME, execute
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import UcError
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_ESI,
)

START, FIRST_EDGE, REVERSE_EDGE = 0x53819, 0x53969, 0x539d7
NEXT, NEXT_SPRITE, HEAD, DONE = 0x53baf, 0x53216, 0x53201, 0x53be2
SPRITE, SINE, QUAD_X, QUAD_Y, LINKS, SECTOR_COUNT = (
    DS + address for address in (0x2040a0 + 44 * 17, 0x2300a0, 0x1990b0, 0x199110, 0x1f9ca0, 0x28912e)
)
ANGLE = 715
X, Y = 271, -144
W, H, X_REPEAT, Y_REPEAT = 71, 33, 31, 11
XB, YB = 731, -359

QUAD_CASES = (
    (-12923, 11003, -1690, 16296, -30, -359, 11),
    (0, 16384, -11585, 11585, 451, -161, 14),
    (0, 16384, -11585, 11585, 81, -150, 14),
    (16384, 0, 11585, 11585, 271, -144, 0),
    (11585, -11585, 16384, 0, 362, -112, 99),
)
SCAN_CASES = ((1, 2, 3), (32767, 0, 4), (-1, 0, 4), (-32768, 2, 3), (-1, 0, 0))
QUAD_MUTATIONS = ((0x53839, 0xd8, 0), (0x538d2, 15, 0), (0x538f6, 2, 0), (0x53967, 0x7c, 2))
SCAN_MUTATIONS = ((0x53bb4, 0xb7, 2), (0x53bdd, 0x8d, 3))


def i32(value):
    return (value + 2**31) % 2**32 - 2**31


def check_quad(memory, sine, cosine, margin_a, margin_b, origin_x, origin_y, distance):
    frame = bytearray(0xa8)
    for offset, value in ((4, origin_y), (8, origin_x), (0xc, Y_REPEAT), (0x10, sine), (0x14, cosine),
                          (0x18, H), (0x1c, W), (0x20, YB), (0x24, XB), (0x70, Y), (0x74, X),
                          (0x98, distance)):
        pack_into("<i", frame, offset, value)
    cpu, continuation = execute(
        memory, START, (FIRST_EDGE, REVERSE_EDGE),
        ((FRAME, bytes(frame)), (SPRITE + 0x1c, pack("<h", ANGLE)),
         (SINE + 2 * ((ANGLE + 0x100) & 2047), pack("<h", margin_a)),
         (SINE + 2 * ((ANGLE - 0x100) & 2047), pack("<h", margin_b))),
        ((UC_X86_REG_EAX, sine), (UC_X86_REG_EBX, XB), (UC_X86_REG_ECX, X_REPEAT), (UC_X86_REG_EDX, YB),
         (UC_X86_REG_ESI, cosine), (UC_X86_REG_EDI, YB), (UC_X86_REG_EBP, SPRITE)),
    )
    x0 = X + ((sine * XB + cosine * YB) >> 16)
    y0 = Y + ((sine * YB - cosine * XB) >> 16)
    x1 = x0 - ((sine * W * X_REPEAT) >> 16)
    y1 = y0 + ((cosine * W * X_REPEAT) >> 16)
    dx, dy = -((cosine * H * Y_REPEAT) >> 16), -((sine * H * Y_REPEAT) >> 16)
    if unpack("<4i", cpu.mem_read(QUAD_X, 16)) != (x0, x1, x1 + dx, x0 + dx):
        raise AssertionError("Wrong projected X corners")
    if unpack("<4i", cpu.mem_read(QUAD_Y, 16)) != (y0, y1, y1 + dy, y0 + dy):
        raise AssertionError("Wrong projected Y corners")
    if unpack("<2i", cpu.mem_read(FRAME + 0x20, 8)) != (margin_b * distance >> 14, margin_a * distance >> 14):
        raise AssertionError("Wrong clipping offsets")
    front = i32((y1 - origin_y) * (x0 - origin_x)) < i32((x1 - origin_x) * (y0 - origin_y))
    if continuation != (FIRST_EDGE if front else REVERSE_EDGE):
        raise AssertionError("Wrong initial floor-quad edge facing")


def check_scan(memory, link, cursor, count):
    frame = bytearray(0xa8)
    index = 17
    pack_into("<i", frame, 0x6c, index)
    pack_into("<i", frame, 0x78, cursor)
    cpu, continuation = execute(
        memory, NEXT, (NEXT_SPRITE, HEAD, DONE),
        ((FRAME, bytes(frame)), (LINKS + 2 * index, pack("<h", link)), (SECTOR_COUNT, pack("<h", count))), (),
    )
    expected_cursor = cursor + (link < 0)
    expected_target = NEXT_SPRITE if link >= 0 else HEAD if expected_cursor < count else DONE
    if (continuation, unpack("<i", cpu.mem_read(FRAME + 0x6c, 4))[0],
            unpack("<i", cpu.mem_read(FRAME + 0x78, 4))[0]) != (expected_target, link, expected_cursor):
        raise AssertionError("Wrong signed sprite link, sector cursor, or scan continuation")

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
    verify_cases(memory, check_quad, QUAD_CASES, QUAD_MUTATIONS)
    verify_cases(memory, check_scan, SCAN_CASES, SCAN_MUTATIONS)
    result = json.dumps(dict(status="PASS", cases=len(QUAD_CASES) + len(SCAN_CASES),
                             mutations=len(QUAD_MUTATIONS) + len(SCAN_MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
