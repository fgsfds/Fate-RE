"""Verify the overhead-map billboard's coordinates and rotatesprite arguments."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ENTRY, ROTATE, RETURN, CONTINUE = 0x32ff8, 0x57181, 0x33079, 0x33752
SPRITE = DS + 0x2040a0 + 44 * 9
CASES = ((41, -108, 208, 783, 0x8082, 156, -21, 192, 49, 320, 200, 55115),
         (-85, 93, 273, 1561, 0x7071, 202, 29, 12, 255, 640, 480, 98304),
         (0, 0, 97, 0, 0, 300, 0, 0, 1, 1024, 768, 32768))
CLIP = (11, 13, 295, 188)
MUTATIONS = ((0x33013, 2, 1), (0x33039, 0x24, 0x28))


def check(memory, case):
    x, y, zoom, angle, flags, tile, shade, palette, repeat, width, height, aspect = case
    expected = ((x << 4) + (width << 15), (y << 4) + (height << 15),
                (repeat * zoom * aspect) >> 16, angle,
                tile, shade, palette, (flags >> 1) & 1, *CLIP)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, SPRITE)
    cpu.reg_write(UC_X86_REG_EAX, 0xcab7f395)
    cpu.reg_write(UC_X86_REG_ECX, angle)
    cpu.mem_write(SPRITE + 0xc, pack("<HhbB", flags, tile, shade, palette))
    cpu.mem_write(SPRITE + 0x15, bytes([repeat]))
    for offset, value in ((0x286b9c, CLIP[0]), (0x286b94, CLIP[1]),
                          (0x286b98, CLIP[2]), (0x286b90, CLIP[3]),
                          (0x287e90, width), (0x287e8c, height), (0x287e7c, aspect)):
        cpu.mem_write(DS + offset, pack("<I", value))
    for offset, value in ((4, zoom), (8, 37), (0x9c, x), (0xa0, y)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    calls = []

    def record(emu, _, __, ___):
        reg_order = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        sp = emu.reg_read(UC_X86_REG_ESP)
        assert sp == STACK - 36
        ip, *rest = unpack("<9I", emu.mem_read(sp, 36))
        assert ip == RETURN
        calls.append(tuple(emu.reg_read(reg) for reg in reg_order) + tuple(rest))
        emu.reg_write(UC_X86_REG_EIP, ip)
        emu.reg_write(UC_X86_REG_ESP, sp + 36)

    cpu.hook_add(UC_HOOK_CODE, record, begin=ROTATE, end=ROTATE)
    cpu.emu_start(ENTRY, CONTINUE, count=120)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    return calls == [tuple(value & 0xffffffff for value in expected)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), case
    for address, old, new in MUTATIONS:
        assert memory[address] == old
        altered = memory[:address] + bytes([new]) + memory[address+1:]
        assert not check(altered, CASES[0]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} billboard draw cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
