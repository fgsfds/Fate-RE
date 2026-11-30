"""Check neartag output reset, signed direction projection, and first-sector bounds."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_ESP,
)

START, WALL_GATE, RETURN = 0x51fc1, 0x52329, 0x52612
ENTRY, FRAME = STACK - 0xd4, STACK - 0xd4 - 0x68
QUEUE, SINES, SECTORS, WALLS = (DS + address for address in (0x195f50, 0x2300a0, 0x27c3a0, 0x2310a0))
SECTOR, WALL, SPRITE, DISTANCE = (FRAME - offset for offset in (0x30, 0x2c, 0x28, 0x24))
X, Y, Z, FIRST_WALL, WALL_COUNT = -193, 271, 719, 81, 8
CASES = (
    (-1, 1, 20, 5000, 15009, 2356),
    (2, 0, 20, 5000, 15009, 2356),
    (2, 4, 20, 5000, 15009, 2356),
    (4, 1, 190, 11, -15947, 3742),
    (49, 2, -390, 70000, -12197, 10929),
    (3, 3, 1874, 9076, 10803, -12529),
    (30, 0x181, 271, 0, -9781, -13201),
)
MUTATIONS = (
    (0x52003, 0x8d, 0), (0x52015, 0x8e, 3), (0x5201e, 0x8d, 5),
    (0x52043, 13, 4), (0x520c9, 0x40, 3),
)


def check(memory, sector, tags, angle, reach, cosine, sine):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for addr, data in (
        (ENTRY, pack("<8I", 0, angle & 0xffffffff, SECTOR, WALL, SPRITE, DISTANCE, reach, tags)),
        (SECTOR, pack("<4i", 880, 881, 882, 883)),
        (QUEUE, pack("<h", 93)),
        (SINES + 2 * ((angle + 0x200) & 2047), pack("<h", cosine)),
        (SINES + 2 * (angle & 2047), pack("<h", sine)),
    ):
        cpu.mem_write(addr, data)
    if sector >= 0:
        cpu.mem_write(SECTORS + 40 * sector, pack("<hh", FIRST_WALL, WALL_COUNT))
    for reg, val in (
        (UC_X86_REG_EAX, X), (UC_X86_REG_EBX, Z), (UC_X86_REG_ECX, sector),
        (UC_X86_REG_EDX, Y), (UC_X86_REG_ESP, ENTRY),
    ):
        cpu.reg_write(reg, val & 0xffffffff)
    stops = []

    def stop(emu, addr, _size, _data):
        stops.append(addr)
        emu.emu_stop()

    for addr in (RETURN, WALL_GATE):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(START, 0, count=180)
    accepted = sector >= 0 and 1 <= tags & 255 <= 3
    if stops != [WALL_GATE if accepted else RETURN] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong tag-mode or sector continuation")
    for addr in (SECTOR, WALL, SPRITE):
        if unpack("<h", cpu.mem_read(addr, 2))[0] != -1:
            raise AssertionError("Tag result was not cleared")
    if unpack("<i", cpu.mem_read(DISTANCE, 4))[0] != 0:
        raise AssertionError("Hit distance was not cleared")
    if unpack("<h", cpu.mem_read(QUEUE, 2))[0] != (sector if accepted else 93):
        raise AssertionError("Wrong initial sector queue")
    if not accepted:
        return
    dx, dy = cosine * reach >> 14, sine * reach >> 14
    for offset, value in (
        (0xc, dy), (0x1c, 0), (0x20, Z), (0x24, FIRST_WALL), (0x28, Y), (0x2c, 0), (0x30, Y + dy),
        (0x34, X + dx), (0x3c, dx), (0x40, X), (0x44, 1), (0x48, FIRST_WALL + WALL_COUNT - 1),
        (0x4c, 0), (0x54, sector),
    ):
        if unpack("<i", cpu.mem_read(FRAME + offset, 4))[0] != value:
            raise AssertionError(f"Wrong trace or wall-scan field at {offset:#x}")
    if cpu.reg_read(UC_X86_REG_EBP) != WALLS + 32 * FIRST_WALL:
        raise AssertionError("Wrong first wall address")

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
