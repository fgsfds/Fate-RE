"""Check overhead-map sprite traversal state, visibility and signed classification."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EFLAGS,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

LISTENER = DS + 0x3cfa
PLAYER_SPRITES = DS + 0x62f2c
VISIBILITY = DS + 0x1ecfa0
TYPE_BY_STATUS = DS + 0x3ccb
SPRITES = DS + 0x2040a0


def engine(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    return cpu


def run(cpu, address, stop):
    cpu.emu_start(address, stop, count=64)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK


def frame_value(cpu, offset):
    return unpack("<i", cpu.mem_read(STACK + offset, 4))[0]


def begin_sprite_pass(memory, player, index):
    cpu = engine(memory)
    cpu.mem_write(LISTENER, pack("<h", player))
    cpu.mem_write(PLAYER_SPRITES + 2 * player, pack("<h", index))
    cpu.mem_write(STACK + 0x74, pack("<i", 98))
    cpu.mem_write(STACK + 0xa4, pack("<i", 149))
    run(cpu, 0x32b64, 0x32b80)
    return (frame_value(cpu, 0x74), frame_value(cpu, 0xa4)) == (0, index)


def sprite_visibility(memory, index, bits):
    cpu = engine(memory)
    cpu.reg_write(UC_X86_REG_EBP, index)
    cpu.mem_write(VISIBILITY + index // 8, bytes([bits]))
    run(cpu, 0x32b92, 0x32bb2)
    expected = bits & (1 << (index % 8))
    return (expected == cpu.reg_read(UC_X86_REG_EAX)
            and bool(cpu.reg_read(UC_X86_REG_EFLAGS) & 0x40) == (expected == 0))


def sprite_position(memory, status, kind, x, y):
    cpu = engine(memory)
    sprite = SPRITES + 44 * 90
    cpu.reg_write(UC_X86_REG_EBP, sprite)
    cpu.mem_write(sprite, pack("<ii", x, y))
    cpu.mem_write(sprite + 0x1a, pack("<h", status))
    cpu.mem_write(TYPE_BY_STATUS + status, pack("<b", kind))
    run(cpu, 0x32c01, 0x32c2a)
    return ((frame_value(cpu, 0x78), frame_value(cpu, 0x7c), frame_value(cpu, 0xa4))
            == (x, y, kind)
            and cpu.reg_read(UC_X86_REG_ECX) == kind & 0xffffffff
            and bool(cpu.reg_read(UC_X86_REG_EFLAGS) & 0x80) == (kind < 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for function, cases in (
        (begin_sprite_pass, ((3, 51), (11, -1))),
        (sprite_visibility, ((37, 0x20), (65, 0x80), (71, 0x80))),
        (sprite_position, ((3, 7, -688, 892), (9, -128, 2147483647, -18294))),
    ):
        for case in cases:
            assert function(memory, *case), (function.__name__, case)
    mutations = ((0x32b70, 0x45, 0x85, begin_sprite_pass, (3, 51)),
                 (0x32c06, 0xbe, 0xb6, sprite_position, (9, -128, 177, -188)))
    for address, old, new, function, case in mutations:
        assert memory[address] == old
        altered = memory[:address] + bytes([new]) + memory[address + 1:]
        assert not function(altered, *case), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": 7, "mutations_rejected": len(mutations)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: 7 sprite traversal cases and {len(mutations)} mutation controls")


if __name__ == "__main__":
    main()
