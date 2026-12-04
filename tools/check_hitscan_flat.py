"""Check flat hitscan planes, nearest-hit gating and the inside call."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME, OUTPUTS = STACK - 0x8c, 0x3e0000
SECTOR_INDEX, SECTORS = 9, DS + 0x27c3a0
INSIDE = 0x4c88f

# Is floor, origin Z, plane Z, ray Z, previous XY, inside result.
CASES = (
    (False, 30, -20, -61, (10000, -10000), True),
    (False, 30, -20, -61, (10000, -10000), False),
    (False, 30, -20, -61, (0, 0), True),
    (True, -30, 20, 61, (10000, -10000), True),
    (True, -30, 20, 61, (10000, -10000), False),
    (True, -30, 20, 25, (10000, -10000), True),
    (False, -30, 20, -61, (10000, -10000), True),
    (False, 30, -20, 61, (10000, -10000), True),
    (True, 30, -20, 61, (10000, -10000), True),
    (True, -30, 20, -61, (10000, -10000), True),
)
MUTATIONS = (
    (0x51160, 0x7c, 0), (0x51435, 0x7f, 3),
    (0x5118e, 3, 0), (0x5146a, 3, 3),
    (0x5120f, 0x7c, 0), (0x514eb, 0x7c, 3),
)


def check(memory, floor, start_z, plane_z, ray_z, best, inside):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xb4)
    sector = SECTORS + 40 * SECTOR_INDEX
    offsets = ((0, start_z), (0x40, sector), (0x6c, 0x3fffffff),
               (0x74, SECTOR_INDEX), (0x90, 601), (0x94, -407), (0x98, ray_z))
    for offset, value in offsets:
        pack_into("<i", frame, offset, value)
    for i in range(6):
        pack_into("<I", frame, 0x9c + i * 4, OUTPUTS + i * 4)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(sector + (8 if floor else 4), pack("<i", plane_z))
    before = (-1, 9, 44, *best, -77)
    cpu.mem_write(OUTPUTS, pack("<6i", *before))

    def outputs():
        return unpack("<h2xh2xh2x3i", cpu.mem_read(OUTPUTS, 24))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, 0x3fffffff)
    calls = []

    def mock_inside(emu, _address, _size, _data):
        calls.append(tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX)))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)
        emu.reg_write(UC_X86_REG_EAX, int(inside))

    begin, end = (0x5142d, 0x5154a) if floor else (0x51157, 0x5126e)
    cpu.hook_add(UC_HOOK_CODE, mock_inside, begin=INSIDE, end=INSIDE)
    cpu.emu_start(begin, end, count=160)
    assert cpu.reg_read(UC_X86_REG_EIP) == end and cpu.reg_read(UC_X86_REG_ESP) == FRAME
    dz = plane_z - start_z
    direction = (ray_z > 0 and dz >= 0) if floor else (ray_z < 0 and dz <= 0)
    if not direction or abs(dz >> 1) >= abs(ray_z):
        assert calls == []
        assert outputs() == before
        return
    fraction = (abs(dz) << 30) // abs(ray_z)
    x, y = (601 * fraction) >> 30, (-407 * fraction) >> 30
    if abs(x) + abs(y) < abs(best[0]) + abs(best[1]):
        assert calls == [(x & 0xffffffff, y & 0xffffffff, SECTOR_INDEX)]
        if inside:
            observed = outputs()
            assert observed == (SECTOR_INDEX, -1, -1, x, y, plane_z)
            return
    else:
        assert not calls
    assert outputs() == before


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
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
