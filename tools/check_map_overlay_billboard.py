"""Check the last overhead-map arrow edge and the billboard visibility handoff."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ARROW, DRAW_LINE, BILLBOARD, DRAW, SKIP = 0x32f53, 0x3374d, 0x32f92, 0x32ff8, 0x33752
ARROW_CASES = ((41, -208, 173, -112, 320, 200, 55987, 0x98),
               (-510, 93, -141, 133, 640, 480, 89932, 0x0c),
               (0, 0, 0, 0, 1024, 768, 65536, 0xff))
SECTOR, PLAYER, SPRITE_INDEX, ANGLE, HEADING = 13, 3, 150, -19, 371
BILLBOARD_CASES = ((True, 97, False, DRAW), (True, 124, True, DRAW),
                   (False, 124, True, SKIP), (True, 96, False, SKIP))


def engine(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    return cpu


def arrow_edge(memory, case):
    x, y, dx, dy, width, height, aspect, color = case
    sx, sy = dx * aspect >> 16, dy * aspect >> 16
    cx, cy = x + (width << 11), y + (height << 11)
    expected = (cx + dy, cy - sx, cx + dx, cy + sy, color)
    cpu = engine(memory)
    cpu.mem_write(DS + 0x287e90, pack("<I", width))
    cpu.mem_write(DS + 0x287e8c, pack("<I", height))
    cpu.reg_write(UC_X86_REG_EBP, sx & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ESI, (y + sy) & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EDI, color)
    for offset, value in ((0x30, x+dx), (0x90, dy), (0x9c, x), (0xa0, y)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    cpu.emu_start(ARROW, DRAW_LINE, count=48)
    assert cpu.reg_read(UC_X86_REG_EIP) == DRAW_LINE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK - 4
    regs = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
    actual = tuple(cpu.reg_read(reg) for reg in regs) + unpack("<I", cpu.mem_read(STACK - 4, 4))
    return actual == tuple(v & 0xffffffff for v in expected)


def billboard_selection(memory, case):
    visible, zoom, listener, expected = case
    cpu = engine(memory)
    sprite = DS + 0x2040a0 + 44 * SPRITE_INDEX
    cpu.reg_write(UC_X86_REG_EBP, sprite)
    cpu.reg_write(UC_X86_REG_EAX, PLAYER)
    cpu.mem_write(sprite + 0x1c, pack("<h", ANGLE))
    cpu.mem_write(DS + 0x62f2c + 2 * PLAYER, pack("<h", SPRITE_INDEX if listener else 12))
    cpu.mem_write(DS + 0x1ecd20 + SECTOR // 8, bytes([1 << (SECTOR % 8) if visible else 0]))
    cpu.mem_write(STACK, pack("<h", HEADING))
    for offset, value in ((4, zoom), (0x28, SPRITE_INDEX), (0x74, SECTOR), (0x9c, 51), (0xa0, -17)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    reached = []

    def stop(emu, address, _, __):
        reached.append(address)
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=DRAW, end=DRAW)
    cpu.hook_add(UC_HOOK_CODE, stop, begin=SKIP, end=SKIP)
    cpu.emu_start(BILLBOARD, 0x3307e, count=90)
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    if reached != [expected]:
        return False
    expected_position = (0, 0) if expected == DRAW and listener else (51, -17)
    if unpack("<ii", cpu.mem_read(STACK + 0x9c, 8)) != expected_position:
        return False
    return (expected == SKIP
            or cpu.reg_read(UC_X86_REG_ECX) == (0 if listener else (ANGLE - HEADING) & 2047))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for matcher, cases in ((arrow_edge, ARROW_CASES), (billboard_selection, BILLBOARD_CASES)):
        for case in cases:
            assert matcher(memory, case), case
    mutations = ((0x32f5a, 11, 10, arrow_edge, ARROW_CASES[0]),
                 (0x32fa1, 7, 3, billboard_selection, BILLBOARD_CASES[0]))
    for address, old, new, matcher, case in mutations:
        assert memory[address] == old
        altered = memory[:address] + bytes([new]) + memory[address+1:]
        assert not matcher(altered, case), f"accepted mutation at {address:#x}"
    count = len(ARROW_CASES) + len(BILLBOARD_CASES)
    args.output.write_text(json.dumps({"cases": count, "mutations_rejected": len(mutations)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {count} arrow and billboard cases and {len(mutations)} mutation controls")


if __name__ == "__main__":
    main()
