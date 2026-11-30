"""Check neartag wall intersection arguments, tagged hits, and sector queue updates."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, INTERSECT, ADVANCE = 0x521be, 0x5261d, 0x5231d
FRAME = STACK - 0xd4 - 0x68
OUT_SECTOR, OUT_WALL, OUT_DISTANCE = FRAME - 0x38, FRAME - 0x34, FRAME - 0x30
QUEUE, SINE = DS + 0x195f50, DS + 0x2300a0
ORIGIN, RAY, WALL_START, WALL_END = (5, 6, 710), (32, -19, 700), (0, 0), (11, 0)
HIT = (17, -14, 791)
WALL_INDEX, ANGLE, SIN, COS = 81, -513, -12228, 10031

# Facing, intersection return, tag bits, next sector and the existing visit list.
CASES = (
    (False, 1, 3, 13, (4, 7)),
    (True, 0, 3, 13, (4, 7)),
    (True, 2, 3, 13, (4, 7)),
    (True, 1, 0, 13, (4, 7)),
    (True, 1, 1, 13, (4, 7)),
    (True, 1, 2, -1, (4, 7)),
    (True, 1, 3, 13, (4, 13, 8)),
    (True, 1, 0, 0, ()),
)
MUTATIONS = (
    (0x521eb, 0x8d, 0), (0x5222a, 0, 1), (0x52243, 2, 4),
    (0x522bf, 13, 4), (0x522f8, 0x75, 4),
)


def check(memory, front, return_value, flags, neighbor, queued):
    frame = bytearray(0x88)
    x, y, z = ORIGIN
    rx, ry, rz = RAY
    first, second = (WALL_START, WALL_END) if front else (WALL_END, WALL_START)
    for offset, value in (
        (0x10, first[0]), (0x20, z), (0x24, WALL_INDEX), (0x28, y), (0x2c, rz), (0x30, ry),
        (0x34, rx), (0x38, first[1]), (0x40, x), (0x44, len(queued)), (0x50, flags),
        (0x58, neighbor), (0x6c, ANGLE), (0x70, OUT_SECTOR), (0x74, OUT_WALL), (0x7c, OUT_DISTANCE),
    ):
        pack_into("<i", frame, offset, value)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (OUT_SECTOR, pack("<3i", -1, -1, -717)),
        (QUEUE, pack("<4h", *(queued + (-1,) * (4 - len(queued))))),
        (SINE + 2 * (ANGLE & 2047), pack("<h", SIN)),
        (SINE + 2 * ((ANGLE + 512) & 2047), pack("<h", COS)),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EDI, second[0] & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ESI, second[1] & 0xffffffff)
    calls, stops = [], []

    def observe(emu, address, _size, _data):
        if address == ADVANCE:
            stops.append(address)
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        regs = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        args = unpack("<I9i", emu.mem_read(sp, 40))
        if regs != (x, y, z, rx) or args != (0x52228, ry, rz, *first, *second, FRAME + 8, FRAME + 4, FRAME):
            raise AssertionError("Wrong wall-segment or lintersect arguments")
        calls.append(address)
        if return_value == 1:
            emu.mem_write(FRAME, pack("<3i", *HIT[::-1]))
        emu.reg_write(UC_X86_REG_EAX, return_value)
        emu.reg_write(UC_X86_REG_ESP, sp + 40)
        emu.reg_write(UC_X86_REG_EIP, args[0])

    for address in (INTERSECT, ADVANCE):
        cpu.hook_add(UC_HOOK_CODE, observe, begin=address, end=address)
    cpu.emu_start(START, 0, count=200)
    if stops != [ADVANCE] or calls != ([INTERSECT] if front else []) or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong facing, call, or stack continuation")
    hit = front and return_value == 1
    expected_sector = neighbor if hit and flags & 1 else -1
    expected_wall = WALL_INDEX if hit and flags & 2 else -1
    expected_distance = ((HIT[0] - x) * COS + (HIT[1] - y) * SIN) >> 14 if hit and flags else -717
    for addr, fmt, expected in (
        (OUT_SECTOR, "<h", expected_sector), (OUT_WALL, "<h", expected_wall), (OUT_DISTANCE, "<i", expected_distance)
    ):
        if cpu.mem_read(addr, len(pack(fmt, expected))) != pack(fmt, expected):
            raise AssertionError("Wrong published sector, wall, or projected distance")
    if unpack("<3i", cpu.mem_read(FRAME + 0x2c, 12)) != (HIT if hit and flags else RAY)[::-1]:
        raise AssertionError("Wrong ray endpoint")
    next_queue = queued + (neighbor,) if hit and neighbor >= 0 and neighbor not in queued else queued
    count, = unpack("<i", cpu.mem_read(FRAME + 0x44, 4))
    if count != len(next_queue) or unpack("<4h", cpu.mem_read(QUEUE, 8))[:count] != next_queue:
        raise AssertionError("Wrong visited sector or duplicate handling")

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
