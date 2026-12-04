"""Check rotated-sprite entry tile offsets, angle basis, and scaled clip center."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, UNSCALED, SCALED = 0x573ac, 0x5754b, 0x574d1
FRAME = STACK - 0xd0
WIDTH, HEIGHT, SINE, ANIM = (DS + n for n in (0x1f2020, 0x1f4020, 0x2300a0, 0x1ed3a0))
TILE, W, H = 61, 37, 51
X, Y, ZOOM = 0x1240000, 0x3c8000, 0x16000
LEFT, RIGHT = 3, 317
CASES = (
    (0, 71, (-12, 9)), (16, 1799, (13, -10)), (4, -1, (5, -8)),
    (20, 2031, (8, 19)), (2, 630, (5, -3)), (10, 511, (-5, -17)),
)
MUTATIONS = ((0x573f1, 32, 1), (0x57449, 8, 2),
             (0x57466, 3, 0), (0x57499, 1, 4), (0x574c6, 14, 5))


def check(memory, flags, angle, animation):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for offset, value in ((0xd4, TILE), (0xe0, flags), (0xe4, LEFT), (0xec, RIGHT)):
        pack_into("<I", frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    rx, ry = animation
    cpu.mem_write(ANIM + TILE * 4, pack("<I", ((rx & 255) << 8) | ((ry & 255) << 16)))
    cpu.mem_write(WIDTH + TILE * 2, pack("<h", W))
    cpu.mem_write(HEIGHT + TILE * 2, pack("<h", H))
    cpu.mem_write(SINE + ((angle & 2047) * 2), pack("<h", -4747))
    cpu.mem_write(SINE + (((angle + 512) & 2047) * 2), pack("<h", 15900))
    for reg, value in (
        (UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, X), (UC_X86_REG_EDX, Y),
        (UC_X86_REG_EBX, ZOOM), (UC_X86_REG_ECX, angle),
    ):
        cpu.reg_write(reg, value & 0xffffffff)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    for address in (UNSCALED, SCALED):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(ENTRY, 0, count=160)
    scaled = bool(flags & 2)
    assert cpu.reg_read(UC_X86_REG_EIP) == (SCALED if scaled else UNSCALED)
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    local = lambda pos: unpack("<i", cpu.mem_read(FRAME + pos, 4))[0]
    assert (local(0x40), local(0x44), local(0x4c), local(0xa8)) == (-4747, 15900, W, H)
    assert (local(0x50), local(0x58), local(0xbc)) == (Y, ZOOM, angle)
    anchor_x, anchor_y = (0, 0) if flags & 16 else (W // 2 + rx, H // 2 + ry)
    if flags & 4:
        anchor_y = H - anchor_y
    assert local(0x54) == anchor_x and cpu.reg_read(UC_X86_REG_ESI) == (anchor_y & 0xffffffff)
    assert cpu.reg_read(UC_X86_REG_EDI) == X - (0xa00000 if scaled else 0)
    if scaled:
        assert local(0x48) == (LEFT + RIGHT + 2) << 15
        assert cpu.reg_read(UC_X86_REG_EAX) == flags & 8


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
