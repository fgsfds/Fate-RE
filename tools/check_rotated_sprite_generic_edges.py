"""Check generic rotated-sprite column clipping and texture span inputs."""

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
INTRO, COLUMN, TEXTURE, REVERSE = 0x585cf, 0x58615, 0x586c7, 0x58815
REVERSE_DONE = 0x588ab
OPAQUE, MASKED = 0x75120, 0x75250
SPANS = {0x58791: OPAQUE, 0x587b7: MASKED, 0x588eb: OPAQUE, 0x5890e: MASKED}
INTRO_DONE, COLUMN_DONE, EMPTY, TOP_CHANGED, TEXTURE_DONE = (
    0x58c72, 0x586a0, 0x58b01, 0x5892f, 0x58759,
)
X = 19
U, V, DU, DV, Y, Y0, HEIGHT, TILE = 0x19123, 0x2ce46, -4400, 9000, 8, 4, 61, 0x360000
CLIP_ARRAYS = tuple(DS + off + 2 * X for off in (0x1a3e60, 0x19f360, 0x1f13a0, 0x1f8020))
CASES = (
    (INTRO, 0, (4, 29, 7, 21), 2),
    (INTRO, 8, (4, 29, 7, 21), 2),
    (COLUMN, 0, (4, 29, 7, 21), 4),
    (COLUMN, 8, (4, 29, 7, 21), 10),
    (COLUMN, 0, (4, 29, 7, 5), 4),
    (TEXTURE, 0, (4, 29, 7, 21), 2),
    (TEXTURE, 0x40, (4, 29, 7, 21), 2),
    (REVERSE, 0x40, (4, 29, 7, 21), 7),
    (REVERSE, 0, (4, 29, 7, 21), 2),
    *((start, 0, (4, 29, 7, 21), 2) for start in SPANS),
)
MUTATIONS = ((0x585e8, 16, 1), (0x58620, 0x42, 3),
             (0x58678, 0x98, 2), (0x58722, 0x20, 6),
             (0x5881f, 0xb4, 7), (0x587ab, 0x09, 9))


def check(memory, start, flags, bounds, previous_top):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for pos, value in ((0x28, V), (0x2c, Y), (0x70, X), (0xa0, DU), (0xa4, TILE),
                       (0xa8, HEIGHT), (0xac, DV), (0xb0, Y0), (0xb4, previous_top),
                       (0xb8, U), (0xe0, flags)):
        pack_into("<i", frame, pos, value)
    cpu.mem_write(FRAME, bytes(frame))
    for address, value in zip(CLIP_ARRAYS, bounds):
        cpu.mem_write(address, pack("<h", value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, X)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    for address in (INTRO_DONE, COLUMN_DONE, EMPTY, TOP_CHANGED, TEXTURE_DONE, REVERSE_DONE):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    if start in SPANS:
        line, left, page = 0x1000, 4, 0x3c0000
        for address, value in ((DS + 0x286bb0 + 4 * Y, line),
                               (DS + 0x197d50 + 4 * Y, left),
                               (DS + 0x286b74, page)):
            cpu.mem_write(address, pack("<I", value))
        for reg, value in ((UC_X86_REG_EAX, 4 * Y), (UC_X86_REG_EBX, TILE),
                           (UC_X86_REG_EDX, 110), (UC_X86_REG_ESI, 360)):
            cpu.reg_write(reg, value)
        target = SPANS[start]
        cpu.hook_add(UC_HOOK_CODE, stop, begin=target, end=target)
        cpu.emu_start(start, 0, count=100)
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                UC_X86_REG_ESI, UC_X86_REG_EDI)
        assert tuple(cpu.reg_read(r) for r in regs) == (X - left, TILE, 0, 110, 360, page + line + X)
        assert cpu.reg_read(UC_X86_REG_ESP) == FRAME - 4
        assert cpu.reg_read(UC_X86_REG_EIP) == target
        return
    cpu.emu_start(start, 0, count=200)
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def local(offset):
        return unpack("<i", cpu.mem_read(FRAME + offset, 4))[0]

    top, bottom, clip_top, clip_bottom = bounds
    if start == INTRO:
        expected = top if flags & 8 else max(top, clip_top)
        assert local(0x2c) == local(0xb4) == expected
        end = INTRO_DONE
    elif start == COLUMN:
        if not flags & 8:
            top, bottom = max(top, clip_top), min(bottom, clip_bottom)
        assert (local(0x98), local(0x90)) == (top - 1, bottom)
        end = EMPTY if bottom <= top else TOP_CHANGED if top - 1 < previous_top else COLUMN_DONE
    else:
        row = previous_top if start == REVERSE else Y
        u, v = U + (row - Y0) * DU, V + (row - Y0) * DV
        index = local(0x7c) if start == REVERSE else local(0x80)
        assert (local(0xb8), local(0x28), local(0xb0)) == (u, v, row)
        assert index == (u >> 16 if start == REVERSE else v >> 16)
        expected = (
            (UC_X86_REG_EAX, row * 4), (UC_X86_REG_EBX, TILE + (u >> 16) * HEIGHT + (v >> 16)),
            (UC_X86_REG_ECX, flags & 64), (UC_X86_REG_ESI, (v << 16) & 0xffffffff),
            (UC_X86_REG_EDX, (u << 16) & 0xffffffff),
        )
        for register, value in expected:
            assert cpu.reg_read(register) == value
        end = REVERSE_DONE if start == REVERSE else TEXTURE_DONE
    assert cpu.reg_read(UC_X86_REG_EIP) == end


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
