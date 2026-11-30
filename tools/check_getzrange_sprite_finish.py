"""Verify getzrange sprite hits and clipped-sector traversal."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESP

FRAME = STACK - 0xd4

START, NEXT_SPRITE, NEXT_SECTOR, DONE = 0x56df3, 0x5673e, 0x56729, 0x56e84
OUTPUT = FRAME - 0x50
NEXT_LINKS = DS + 0x1f9ca0
SECTOR_COUNT = DS + 0x28912e
INDEX = 58
CEILING_HIT, FLOOR_HIT = 0x4003, 0x4004

# overlap, query Z, sprite floor and ceiling, previous ceiling and floor,
# next sprite link, sector cursor and scan length
CASES = (
    (True, 500, 600, 400, 300, 700, 57, 0, 4),
    (False, 500, 600, 400, 300, 700, -1, 0, 4),
    (True, 650, 600, 400, 300, 700, -1, 3, 4),
    (True, 350, 600, 400, 300, 700, 0, 3, 4),
    (True, 500, 600, 400, 400, 600, -1, 1, 2),
    (True, 500, 500, 500, 300, 700, -1, 1, 3),
    (True, -500, -400, -600, -550, -450, 32767, 0, 1),
)
MUTATIONS = ((0x56dfb, 0x75, 1), (0x56e06, 0x7c, 5), (0x56e3b, 0x7f, 4),
             (0x56e21, 0x08, 0), (0x56e56, 0xb7, 1), (0x56e7f, 0x8d, 4))


def check(memory, overlap, z, floor, ceiling, old_ceiling, old_floor, link, cursor, count):
    frame = bytearray(0xa8)
    pack_into("<i", frame, 0, z)
    pack_into("<2i", frame, 0x28, floor, ceiling)
    pack_into("<i", frame, 0x68, INDEX)
    pack_into("<i", frame, 0x78, cursor)
    pack_into("<B", frame, 0x84, overlap)
    pack_into("<4I", frame, 0x98, OUTPUT, OUTPUT + 4, OUTPUT + 8, OUTPUT + 12)
    outputs = (old_ceiling, CEILING_HIT, old_floor, FLOOR_HIT)
    writes = ((OUTPUT, pack("<4i", *outputs)), (NEXT_LINKS + 2 * INDEX, pack("<h", link)),
              (SECTOR_COUNT, pack("<h", count)))
    cpu, stop = run(memory, frame, START, (NEXT_SPRITE, NEXT_SECTOR, DONE), writes, ())
    hit = 0xc000 + INDEX
    expected_ceiling = (ceiling, hit) if overlap and old_ceiling < ceiling < z else outputs[:2]
    expected_floor = (floor, hit) if overlap and z < floor < old_floor else outputs[2:]
    if unpack("<4i", cpu.mem_read(OUTPUT, 16)) != expected_ceiling + expected_floor:
        raise AssertionError("Sprite height or encoded hit index differs")
    expected_cursor = cursor + (link < 0)
    expected_stop = NEXT_SPRITE if link >= 0 else NEXT_SECTOR if expected_cursor < count else DONE
    if (stop, get_int(cpu, FRAME + 0x68), get_int(cpu, FRAME + 0x78)) != (
        expected_stop, link, expected_cursor
    ):
        raise AssertionError("Wrong signed sprite link or sector cursor")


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
