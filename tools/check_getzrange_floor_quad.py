"""Verify getzrange floor sprite projection and collision parity."""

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
    UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd4

START, DONE = 0x56b4f, 0x56df3
SPRITE, SINE_TABLE = DS + 0x2040a0 + 44 * 58, DS + 0x2300a0

# sin, cos, margin sin and cos, query X and Y, distance
CASES = (
    (0, 16384, -11585, 11585, 85, -90, 6),
    (0, 16384, -11585, 11585, -18, -120, 36),
    (8192, 14189, -4240, 15826, 128, 160, 9),
    (-11003, 12923, -16328, 1357, 277, 107, 11),
    (-11003, -12923, 1357, -16328, 75, -136, 50),
    (11585, 11585, 0, 16384, 104, 60, 3),
    (11585, 11585, 0, 16384, -373, 530, 0),
    (16384, 0, 11585, 11585, 250, -54, 61),
    (-11003, 12923, -16328, 1357, 70, -41, 9),
    (-11003, -12923, 1357, -16328, 137, -30, 80),
)
MUTATIONS = (
    (0x56c2c, 5, 2), (0x56c9a, 0xe5, 0),
    (0x56d70, 0x9d, 8), (0x56cd0, 0x9d, 4), (0x56dc7, 0x9d, 9),
)


def i32(value):
    return (value + 0x80000000) % 0x100000000 - 0x80000000


def projected_corners(sin, cos, margin_sin, margin_cos, query_x, query_y, distance):
    basis_x, basis_y = 187, -46
    width_scale, height_scale = 71 * 7, 19 * 11
    x = 137 - query_x + ((sin * basis_x + cos * basis_y) >> 16)
    y = -110 - query_y + ((sin * basis_y - cos * basis_x) >> 16)
    width_x, width_y = -(sin * width_scale >> 16), cos * width_scale >> 16
    height_x, height_y = -(cos * height_scale >> 16), -(sin * height_scale >> 16)
    mx, my = ((distance + 4) * margin_cos) >> 14, ((distance + 4) * margin_sin) >> 14
    return (
        (x + mx, y + my),
        (x + width_x - my, y + width_y + mx),
        (x + width_x + height_x - mx, y + width_y + height_y - my),
        (x + height_x + my, y + height_y - mx),
    )


def parity(corners):
    inside = False
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1], strict=True):
        if (y0 < 0) != (y1 < 0):
            crossing = x0 >= 0 if (x0 < 0) == (x1 < 0) else (
                (i32(x0 * y1) < i32(x1 * y0)) != (y0 < y1)
            )
            inside ^= crossing
    return inside


def check(memory, sin, cos, margin_sin, margin_cos, query_x, query_y, distance):
    angle = 215
    frame = bytearray(0xb0)
    for offset, value in ((4, query_y), (8, query_x), (0xc, 11), (0x10, 7), (0x14, 19),
                          (0x18, 71), (0x1c, sin), (0x20, cos), (0x3c, 187),
                          (0x6c, -46), (0x70, 137), (0xa8, distance)):
        pack_into("<i", frame, offset, value)
    writes = ((SPRITE + 0x1c, pack("<h", angle)),
              (SINE_TABLE + 2 * ((angle - 256) & 2047), pack("<h", margin_sin)),
              (SINE_TABLE + 2 * ((angle + 256) & 2047), pack("<h", margin_cos)))
    regs = ((UC_X86_REG_EAX, sin), (UC_X86_REG_EBX, 187), (UC_X86_REG_ECX, -110),
            (UC_X86_REG_EDI, -46), (UC_X86_REG_EBP, SPRITE), (UC_X86_REG_ESI, cos))
    cpu, _ = run(memory, frame, START, (DONE,), writes, regs)
    corners = projected_corners(sin, cos, margin_sin, margin_cos, query_x, query_y, distance)
    for offset, value in ((0x70, corners[0][0]), (0x34, corners[2][0]), (0x64, corners[2][1]),
                          (0x60, corners[3][0]), (0x38, corners[3][1])):
        if get_int(cpu, FRAME + offset) != value:
            raise AssertionError(f"Wrong expanded floor sprite corner at {offset:#x}")
    if cpu.mem_read(FRAME + 0x84, 1)[0] != parity(corners):
        raise AssertionError("Wrong floor sprite crossing parity")


def run(memory, frame, start, stops, writes, registers):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    for address, data in writes:
        cpu.mem_write(address, data)
    for register, value in registers:
        cpu.reg_write(register, value & 0xffffffff)
    reached = []

    def stop(emu, address, _size, _data):
        reached.append(address)
        emu.emu_stop()

    for address in stops:
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(start, 0, count=400)
    if len(reached) != 1 or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong getzrange continuation or stack pointer")
    return cpu, reached[0]


def get_int(cpu, address):
    return unpack("<i", cpu.mem_read(address, 4))[0]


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
