"""Check rotated-sprite edge records, span arguments, and texture stepping."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd0
TOP, BOTTOM, SAMPLE, ADVANCE, SPAN = 0x58a25, 0x58a94, 0x58c10, 0x58c4f, 0x58b28
REVERSE = (0x58767, 0x588c1, 0x589fb, 0x58bbb)
RASTER = 0x75310
X, Y, TILE = 19, 8, 0x360000
TOP_EDGE, BOTTOM_EDGE, PREVIOUS = 5, 11, 3
U, V, SX, SY, DU, DV, HEIGHT = 0x19123, 0x2ce46, 500, -600, -4400, 9000, 61
LAST_X = DS + 0x197d50
CASES = ((TOP, 0), (BOTTOM, 0), (SAMPLE, 0), (SAMPLE, 8), (ADVANCE, 0),
         (SPAN, 0), (SPAN, 64), *((start, 0) for start in REVERSE))
MUTATIONS = ((0x58a3a, 0xfe, 0), (0x58aac, 2, 1), (0x58c28, 16, 3),
             (0x58b91, 0x20, 6), (0x58785, 0x09, 7))


def check(memory, start, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for pos, value in ((0x20, SY), (0x28, V), (0x2c, Y), (0x78, SX), (0x90, BOTTOM_EDGE),
                       (0x98, TOP_EDGE), (0xa0, DU), (0xa4, TILE), (0xa8, HEIGHT),
                       (0xac, DV), (0xb0, Y - 4), (0xb4, PREVIOUS), (0xb8, U), (0xe0, flags)):
        pack_into("<i", frame, pos, value)
    cpu.mem_write(FRAME, bytes(frame))
    for address, value in ((DS + 0x1a3e62 + 2 * X, 6), (DS + 0x1f13a2 + 2 * X, 9)):
        cpu.mem_write(address, pack("<h", value))
    cpu.mem_write(LAST_X, pack("<16i", *([4] * 16)))
    cpu.mem_write(DS + 0x286bb0 + 4 * Y, pack("<I", 0x1000))
    cpu.mem_write(DS + 0x286b74, pack("<I", 0x3c0000))
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_EBP, X), (UC_X86_REG_EAX, Y * 4),
                       (UC_X86_REG_EBX, TILE), (UC_X86_REG_EDX, 110), (UC_X86_REG_ESI, 360)):
        cpu.reg_write(reg, value)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    def local(offset):
        return unpack("<i", cpu.mem_read(FRAME + offset, 4))[0]

    ends = {TOP: 0x587e8, BOTTOM: 0x58c4f, SAMPLE: 0x58c4f, ADVANCE: 0x58c72, SPAN: 0x58ba5}
    end = RASTER if start in REVERSE else ends[start]
    cpu.hook_add(UC_HOOK_CODE, stop, begin=end, end=end)
    cpu.emu_start(start, 0, count=300)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    current_sp = cpu.reg_read(UC_X86_REG_ESP)
    if start in REVERSE:
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                UC_X86_REG_ESI, UC_X86_REG_EDI)
        assert tuple(cpu.reg_read(r) for r in regs) == (X - 4, TILE, 0, 0, 360, 0x3c1000 + X)
        assert current_sp == FRAME - 4
        return
    assert current_sp == FRAME
    if start in (TOP, BOTTOM):
        expected = [4] * 16
        rows = range(TOP_EDGE + 1, Y + 1) if start == TOP else range(PREVIOUS, BOTTOM_EDGE)
        for row in rows:
            expected[row] = X
        assert unpack("<16i", cpu.mem_read(LAST_X, 64)) == tuple(expected)
        assert (local(0x2c), local(0xb4)) == (
            (TOP_EDGE, PREVIOUS) if start == TOP else (Y, BOTTOM_EDGE))
    elif start == SAMPLE:
        assert local(0x2c) == local(0xb4) == (6 if flags & 8 else 9)
    elif start == ADVANCE:
        assert (local(0xb8), local(0x28), cpu.reg_read(UC_X86_REG_EBP)) == (U + SX, V + SY, X + 1)
    else:
        u, v = U + 4 * DU, V + 4 * DV
        assert (local(0xb8), local(0x28), local(0xb0)) == (u, v, Y)
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_ESI)
        assert tuple(cpu.reg_read(r) for r in regs) == (
            Y * 4, TILE + (u >> 16) * HEIGHT + (v >> 16), flags & 64,
            (u << 16) & 0xffffffff, (v << 16) & 0xffffffff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement, witness in MUTATIONS:
        mutated = bytearray(memory)
        assert mutated[address] != replacement
        mutated[address] = replacement
        try:
            check(bytes(mutated), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
