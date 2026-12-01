"""Verify wall-sprite endpoint projection and the shared line handoff."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

ENTRY, CONTINUE = 0x33148, 0x3374d
CASES = (
    ((9877, -920), (31934, -49754), 67, 14, (28119, -31900), (55661, 21587, -45702, 61911), (320, 200), 0x1f),
    ((680, 49080), (-62143, 13278), 48, 99, (15110, 30168), (44117, 16135, 37966, 56712), (640, 480), 0x98),
    ((-1700, 881), (0, 0), 1, 0, (-1700, 881), (80661, -51120, 41701, 16000), (1024, 768), 0xff),
)
MUTATIONS = ((0x332b3, 11, 10), (0x331ae, 0xc, 8))


def check(memory, case):
    (x, y), (sx, sy), width, side, (camera_x, camera_y), basis, viewport, color = case
    y0, y1, x0, x1 = basis
    view_x, view_y = (size << 11 for size in viewport)
    start = (x - (sx*side >> 16), y - (sy*side >> 16))
    stop = (start[0] + (sx*width >> 16), start[1] + (sy*width >> 16))

    def project(point):
        dx, dy = point[0] - camera_x, point[1] - camera_y
        return (((dx*x1 - dy*x0) >> 16) + view_x, ((dy*y1 + dx*y0) >> 16) + view_y)

    expected = (*project(start), *project(stop), color)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(DS + 0x287e90, pack("<I", viewport[0]))
    cpu.mem_write(DS + 0x287e8c, pack("<I", viewport[1]))
    for reg, value in ((UC_X86_REG_EAX, sx), (UC_X86_REG_EBX, side), (UC_X86_REG_ECX, sx),
                       (UC_X86_REG_EBP, x), (UC_X86_REG_ESI, sy), (UC_X86_REG_EDI, x0),
                       (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value & 0xffffffff)
    for offset, value in ((8, camera_y), (0xc, camera_x), (0xa0, y), (0x98, width), (0xa4, side)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    cpu.mem_write(STACK + 0x80, pack("<4i", *basis))
    cpu.mem_write(STACK + 0xac, bytes([color]))
    cpu.emu_start(ENTRY, CONTINUE, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == CONTINUE
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK - 4
    regs = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
    values = tuple(cpu.reg_read(reg) for reg in regs) + unpack("<I", cpu.mem_read(STACK-4, 4))
    return values == tuple(value & 0xffffffff for value in expected)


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
        changed = memory[:address] + bytes([new]) + memory[address+1:]
        assert not check(changed, CASES[0]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)} wall-sprite projection cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
