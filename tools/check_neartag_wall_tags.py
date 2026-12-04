"""Check neartag wall endpoints and the separate wall and sector tag bits."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP

START, CANDIDATE, ADVANCE = 0x520e5, 0x521be, 0x5231d
FRAME = STACK - 0xd4 - 0x68
WALLS, SECTORS = DS + 0x2310a0, DS + 0x27c3a0
FIRST, SECOND = 17, 69
START_POINT, END_POINT = (185, -326), (-719, 905)

# Tag mode, neighboring sector, low and high neighbor tags, low and high wall tags.
CASES = (
    (1, -1, 0, 0, 0, 0),
    (1, -1, 0, 0, -4, 0),
    (1, 13, -57, 0, 0, 0),
    (2, 13, 3, 0, 0, 0),
    (2, 43, 0, 9, 111, 0),
    (2, -1, 0, 0, -1, -2),
    (3, 17, 11, 2, 3, 4),
    (3, 0, 0, 0, 0, 0),
)
MUTATIONS = (
    (0x52120, 2, 2), (0x52171, 2, 4), (0x5218d, 4, 1), (0x521a9, 4, 5),
    (0x521b9, 0x8d, 0),
)


def check(memory, mode, neighbor, sector_low, sector_high, wall_low, wall_high):
    frame, wall = bytearray(0x88), bytearray(32)
    frame[0x84] = mode
    pack_into("<h", frame, 0x50, 0x77)
    pack_into("<iihhh", wall, 0, *START_POINT, SECOND, -1, neighbor)
    pack_into("<hh", wall, 0x1a, wall_low, wall_high)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(WALLS + 32 * FIRST, bytes(wall))
    cpu.mem_write(WALLS + 32 * SECOND, pack("<2i", *END_POINT))
    if neighbor >= 0:
        cpu.mem_write(SECTORS + 40 * neighbor + 0x22, pack("<2h", sector_low, sector_high))
    cpu.reg_write(UC_X86_REG_EBP, WALLS + 32 * FIRST)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    reached = []

    def stop(emu, address, _size, _data):
        reached.append(address)
        emu.emu_stop()

    for addr in (CANDIDATE, ADVANCE):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(START, 0, count=150)
    sector_matches = neighbor >= 0 and bool((mode & 1 and sector_low) or (mode & 2 and sector_high))
    wall_matches = bool((mode & 1 and wall_low) or (mode & 2 and wall_high))
    expected_flags = int(sector_matches) | (int(wall_matches) << 1)
    expected_pc = CANDIDATE if neighbor >= 0 or expected_flags else ADVANCE
    if reached != [expected_pc] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong tag candidate or stack continuation")
    if unpack("<h", cpu.mem_read(FRAME + 0x50, 2))[0] != expected_flags:
        raise AssertionError("Wrong wall or neighbor tag bits")
    if unpack("<h", cpu.mem_read(FRAME + 0x58, 2))[0] != neighbor:
        raise AssertionError("Wrong signed neighbor")
    for offset, expected in ((0x10, START_POINT[0]), (0x38, START_POINT[1])):
        if unpack("<i", cpu.mem_read(FRAME + offset, 4))[0] != expected:
            raise AssertionError("Wrong wall start point")
    endpoints = (cpu.reg_read(UC_X86_REG_EDI), cpu.reg_read(UC_X86_REG_ESI))
    if endpoints != tuple(value & 0xffffffff for value in END_POINT):
        raise AssertionError("Wrong wall end point")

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
