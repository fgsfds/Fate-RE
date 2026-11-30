"""Verify automap floor sprite ordering and transformed sprite inputs."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

SORTED_OWNER, SPRITES = 0x2710be, 0x2040a0
SPRITE_ID, QUEUE_INDEX, TILE, ANGLE = 19, 6, 137, 1961
X_OFFSET, Y_OFFSET, TILE_X, TILE_Y = -9, 7, -121, 107
COSINE, SINE, WIDTH = -8431, 7114, 83
SORT_CASES = (
    ((7, 13, 2, 18, 8), (820, -21, 8, 170, -116)),
    ((1, 5, 9, 11, 17, 19, 3, 26), (12, 12, -333, 441, 0, 7, 9, -99)),
    ((12,), (-470,)),
    ((), ()),
)
GEOMETRY_CASES = (0x20, 0x24, 0x28, 0x2c, 0x10)


def ordered_sprite(memory, owners, depth):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME + 0x88, pack("<I", len(owners)))
    for slot, (owner, z) in enumerate(zip(owners, depth, strict=True)):
        cpu.mem_write(DS + SORTED_OWNER + 44 * slot, pack("<h", owner))
        cpu.mem_write(DS + SPRITES + 44 * owner + 8, pack("<i", z))
    cpu.mem_write(DS + SORTED_OWNER + 44 * len(owners), pack("<h", -7))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(0x5a75a, 0x5b21a, count=1600)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5b21a
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<i", cpu.mem_read(FRAME + 0x78, 4)) == (len(owners) - 1,)
    ordered = [unpack("<h", cpu.mem_read(DS + SORTED_OWNER + 44 * slot, 2))[0]
               for slot in range(len(owners))]
    assert sorted(ordered) == sorted(owners)
    expected_depth = dict(zip(owners, depth, strict=True))
    assert [expected_depth[owner] for owner in ordered] == sorted(depth)
    assert unpack("<h", cpu.mem_read(DS + SORTED_OWNER + 44 * len(owners), 2)) == (-7,)


def sprite_offsets(memory, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sprite = DS + SPRITES + 44 * SPRITE_ID
    cpu.mem_write(DS + SORTED_OWNER + 44 * QUEUE_INDEX, pack("<h", SPRITE_ID))
    cpu.mem_write(sprite + 0x0c, pack("<hh", flags, TILE))
    cpu.mem_write(sprite + 0x16, pack("<bb", X_OFFSET, Y_OFFSET))
    cpu.mem_write(sprite + 0x1c, pack("<h", ANGLE))
    cpu.mem_write(DS + 0x1ed3a0 + 4 * TILE, pack("<BbbB", 0, TILE_X, TILE_Y, 0))
    cpu.mem_write(DS + 0x2300a0 + 2 * ((ANGLE + 512) & 2047), pack("<h", COSINE))
    cpu.mem_write(DS + 0x2300a0 + 2 * ANGLE, pack("<h", SINE))
    cpu.mem_write(DS + 0x1f2020 + 2 * TILE, pack("<h", WIDTH))
    cpu.reg_write(UC_X86_REG_EDX, QUEUE_INDEX)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    stop, alternate = (0x5a8ca, 0x5b216) if flags & 0x30 == 0x20 else (0x5b216, 0x5a8ca)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.emu_start(0x5a804, stop, count=300)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<I", cpu.mem_read(FRAME + 0x7c, 4)) == (sprite,)
    if stop == 0x5a8ca:
        for offset, value in ((0x0c, COSINE), (0x38, SINE), (0x10, WIDTH)):
            assert unpack("<i", cpu.mem_read(FRAME + offset, 4)) == (value,)
        x = (X_OFFSET + TILE_X) * (-1 if flags & 4 else 1)
        y = (Y_OFFSET + TILE_Y) * (-1 if flags & 8 else 1)
        assert cpu.reg_read(UC_X86_REG_EBX) == x & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_EDX) == y & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_EAX) == TILE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in SORT_CASES:
        ordered_sprite(raw, *case)
    for flags in GEOMETRY_CASES:
        sprite_offsets(raw, flags)
    mutations = (
        (0x5a7a8, 0x7d, ordered_sprite, SORT_CASES[0]),
        (0x5a876, 8, sprite_offsets, (0x24,)),
        (0x5a89c, 1, sprite_offsets, (0x20,)),
    )
    for address, replacement, check, case in mutations:
        memory = bytearray(raw)
        assert memory[address] != replacement
        memory[address] = replacement
        try:
            check(bytes(memory), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(SORT_CASES) + len(GEOMETRY_CASES),
                             mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
