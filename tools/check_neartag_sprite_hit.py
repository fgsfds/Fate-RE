"""Check neartag sprite distance, closest hit, and signed scan continuation."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, NEXT, SPRITE_PATH, SECTOR_PATH, RETURN = 0x52493, 0x525e0, 0x5234a, 0x5209c, 0x52614
FRAME = STACK - 0xd4 - 0x68
SPRITE, WIDTHS, SINE, LINKS = (
    DS + offset for offset in (0x2040a0 + 44 * 17, 0x1f2020, 0x2300a0, 0x1f9ca0)
)
OUT_SPRITE, OUT_DISTANCE = FRAME - 0x28, FRAME - 0x24
X, Y, Z, INDEX, TILE, ANGLE = -391, 182, 3405, 17, 90, 743
WIDTH, REPEAT, SIN, COS = 25, 12, 10892, -12301

# Ray planar delta, sprite and old endpoint relative to the origin.
HIT_CASES = (
    ((128, 64), (64, 32), (128, 64)),
    ((128, 64), (64, 100), (128, 64)),
    ((128, 64), (64, 32), (48, 24)),
    ((128, 64), (64, 32), (64, 32)),
    ((-147, 81), (-61, 31), (-147, 81)),
    ((-117, -24), (-31, -12), (-117, -24)),
    ((0, -200), (0, -92), (0, -200)),
)
SCAN_CASES = ((8, 2, 3), (-1, 0, 2), (-32768, 2, 3), (32767, 0, 1), (-1, 0, 0))
HIT_MUTATIONS = ((0x524f6, 0x8c, 0), (0x52564, 0x7f, 3), (0x525c2, 13, 0), (0x5256d, 0x48, 0))
SCAN_MUTATIONS = ((0x525f7, 0x8c, 0), (0x5260d, 0x8e, 2))


def divide(value, divisor):
    mag = abs(value) // divisor
    return -mag if value < 0 else mag


def execute(memory, start, stops, writes, registers):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in writes:
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    for register, value in registers:
        cpu.reg_write(register, value & 0xffffffff)
    reached = []

    def stop(emu, addr, _size, _data):
        reached.append(addr)
        emu.emu_stop()

    for addr in stops:
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(start, 0, count=180)
    if len(reached) != 1 or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong near-tag sprite continuation or stack")
    return cpu, reached[0]


def check_hit(memory, ray, sprite_delta, old_end):
    dx, dy = ray
    sx, sy = sprite_delta
    ox, oy = old_end
    norm = dx * dx + dy * dy
    dot = dx * sx + dy * sy
    cross = sy * dx - sx * dy
    px, py = divide(cross * dx, norm), divide(cross * dy, norm)
    in_radius = px * px + py * py <= (WIDTH * REPEAT) ** 2 >> 7
    hx, hy = divide(dot * dx, norm), divide(dot * dy, norm)
    hit = in_radius and abs(hx) + abs(hy) < abs(ox) + abs(oy)
    frame, sprite = bytearray(0x88), bytearray(44)
    for offset, value in (
        (0, Z), (0xc, dy), (0x10, X + sx), (0x24, INDEX), (0x28, Y), (0x2c, 719),
        (0x30, Y + oy), (0x34, X + ox), (0x38, Y + sy), (0x3c, dx), (0x40, X),
        (0x6c, ANGLE), (0x78, OUT_SPRITE), (0x7c, OUT_DISTANCE),
    ):
        pack_into("<i", frame, offset, value)
    pack_into("<h", sprite, 0x0e, TILE)
    sprite[0x14] = REPEAT
    cpu, _ = execute(
        memory, START, (NEXT,),
        ((FRAME, bytes(frame)), (SPRITE, bytes(sprite)), (WIDTHS + 2 * TILE, pack("<h", WIDTH)),
         (OUT_SPRITE, pack("<2i", -1, -717)), (SINE + 2 * ANGLE, pack("<h", SIN)),
         (SINE + 2 * ((ANGLE + 512) & 2047), pack("<h", COS))),
        ((UC_X86_REG_EBP, norm), (UC_X86_REG_EDI, dot), (UC_X86_REG_ESI, SPRITE)),
    )
    expect_distance = (hx * COS + hy * SIN) >> 14 if hit else -717
    if cpu.mem_read(OUT_SPRITE, 2) != pack("<h", INDEX if hit else -1) or cpu.mem_read(OUT_DISTANCE, 4) != pack(
        "<i", expect_distance
    ):
        raise AssertionError("Wrong closest sprite tag or distance")
    expected_end = (Z, Y + hy, X + hx) if hit else (719, Y + oy, X + ox)
    if unpack("<3i", cpu.mem_read(FRAME + 0x2c, 12)) != expected_end:
        raise AssertionError("Wrong shortened ray endpoint")


def check_scan(memory, link, cursor, count):
    frame = bytearray(0x88)
    for offset, value in ((0x24, INDEX), (0x44, count), (0x4c, cursor)):
        pack_into("<i", frame, offset, value)
    cpu, target = execute(
        memory, NEXT, (SPRITE_PATH, SECTOR_PATH, RETURN),
        ((FRAME, bytes(frame)), (LINKS + 2 * INDEX, pack("<h", link))), (),
    )
    expected_cursor = cursor + (link < 0)
    expected_target = SPRITE_PATH if link >= 0 else SECTOR_PATH if expected_cursor < count else RETURN
    if (target, unpack("<i", cpu.mem_read(FRAME + 0x24, 4))[0],
            unpack("<i", cpu.mem_read(FRAME + 0x4c, 4))[0]) != (expected_target, link, expected_cursor):
        raise AssertionError("Wrong signed sprite link or sector scan")
    if expected_target == RETURN and cpu.reg_read(UC_X86_REG_EAX) != 0:
        raise AssertionError("Wrong normal search result")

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
    verify_cases(memory, check_hit, HIT_CASES, HIT_MUTATIONS)
    verify_cases(memory, check_scan, SCAN_CASES, SCAN_MUTATIONS)
    result = json.dumps(dict(status="PASS", cases=len(HIT_CASES) + len(SCAN_CASES),
                             mutations=len(HIT_MUTATIONS) + len(SCAN_MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
