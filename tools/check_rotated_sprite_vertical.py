"""Check vertical rotated-sprite clipping and the raster call ABI."""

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
SETUP, BOUNDS, DRAW, PLANAR, LINEAR = 0x58db7, 0x58e63, 0x59035, 0x58ff7, 0x59019
RESTORE, RESTORE_DONE, VESA = 0x590f2, 0x5912a, 0x4417c
SETUP_DONE, BOUNDS_DONE, EMPTY, DRAW_DONE = 0x58e5a, 0x58fb7, 0x590e7, 0x590e2
OPAQUE, MASKED, TRANSLUCENT = 0x7492c, 0x749a0, 0x749f0
SET_OPAQUE, SET_MASKED, SET_TRANSLUCENT = 0x748e0, 0x74950, 0x749c0
NORMAL, REVERSE = 0x743d0, 0x74450
X, TOP, BOTTOM, HEIGHT = 19, 8, 21, 61
U, V, SX, SY, DU, DV = 0x19123, 0x2ce46, 500, -600, -4400, 9000
TILE, DESTINATION, LOOKUP = 0x360000, 0x300407, 0x380000
AREA = DS + 0x14008
CASES = (
    *((SETUP, flags, TOP, 15) for flags in (0, 64, 1, 33)),
    (BOUNDS, 0, 5, 17), (BOUNDS, 8, 5, 17), (BOUNDS, 0, 6, 17),
    (BOUNDS, 0, 7, 17), (BOUNDS, 0, 9, 17), (BOUNDS, 0, 5, 5),
    *((DRAW, flags, TOP, 15) for flags in (64, 0, 1)),
    (PLANAR, 0, TOP, 15), (LINEAR, 0, TOP, 15),
    (RESTORE, 128, 1, 0), (RESTORE, 128, 1, 1), (RESTORE, 128, 2, 0),
)
MUTATIONS = ((0x58dc1, 2, 2), (0x58def, 0x20, 1), (0x58ea9, 16, 5),
             (0x5907e, 0x49, 10), (0x590a4, 0x20, 10), (0x59106, 0x40, 15))


def check(memory, start, flags, old_y, window_bottom):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for pos, value in ((0x20, SY), (0x28, V), (0x2c, TOP), (0x3c, 9), (0x5c, LOOKUP), (0x78, SX),
                       (0x94, DESTINATION), (0xa0, DU), (0xa4, TILE), (0xa8, HEIGHT),
                       (0xac, DV), (0xb0, old_y), (0xb4, BOTTOM), (0xb8, U), (0xe0, flags)):
        pack_into("<i", frame, pos, value)
    cpu.mem_write(FRAME, bytes(frame))
    for offset, value in ((0x1a3e60, 4), (0x19f360, 29), (0x1f13a0, 6), (0x1f8020, window_bottom)):
        cpu.mem_write(DS + offset + 2 * X, pack("<h", value))
    for address, value in ((AREA, 123), (DS + 0x286bb0 + 4 * TOP, 0x407),
                           (DS + 0x286b4c, 0x2c0000), (DS + 0x286b74, 0x300000)):
        cpu.mem_write(address, pack("<I", value))
    if start == RESTORE:
        cpu.mem_write(DS + 0x2891db, bytes((old_y,)))
        for offset, value in ((0x286b54, window_bottom), (0x286b50, 7), (0x286b84, 0)):
            cpu.mem_write(DS + offset, pack('<I', value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, X)
    regs = UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI
    calls = []

    def call(emu, address, _size, _data):
        calls.append((address, tuple(emu.reg_read(r) for r in regs)))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    def local(offset):
        return unpack("<i", cpu.mem_read(FRAME + offset, 4))[0]

    for address in (OPAQUE, MASKED, TRANSLUCENT, SET_OPAQUE, SET_MASKED, SET_TRANSLUCENT, NORMAL, REVERSE, VESA):
        cpu.hook_add(UC_HOOK_CODE, call, begin=address, end=address)
    for end in (SETUP_DONE, BOUNDS_DONE, EMPTY, DRAW_DONE, DRAW, RESTORE_DONE):
        if end != start:
            cpu.hook_add(UC_HOOK_CODE, stop, begin=end, end=end)
    cpu.emu_start(start, 0, count=300)
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if start == SETUP:
        raster = SET_TRANSLUCENT if flags & 1 else SET_OPAQUE if flags & 64 else SET_MASKED
        args = (LOOKUP, (DU >> 16) * HEIGHT, DU << 16, HEIGHT, DV, 0)
        assert calls[0] == (raster, tuple(v & 0xffffffff for v in args))
        expected = [raster]
        if flags & 1:
            expected.append(REVERSE if flags & 32 else NORMAL)
        assert [addr for addr, _ in calls] == expected
        end = SETUP_DONE
    elif start == BOUNDS:
        top, bottom = (4, 29) if flags & 8 else (6, min(29, window_bottom))
        dy = top - old_y if bottom > top else 0
        assert (local(0x2c), local(0xb4), local(0xb8), local(0x28)) == (
            top, bottom, U + SX + dy * DU, V + SY + dy * DV)
        assert local(0xb0) == (top if bottom > top else old_y)
        end = BOUNDS_DONE if bottom > top else EMPTY
    elif start == DRAW:
        raster = TRANSLUCENT if flags & 1 else OPAQUE if flags & 64 else MASKED
        count = BOTTOM - TOP
        source = TILE + (U >> 16) * HEIGHT + (V >> 16)
        args = (0, V << 16, count + 1, U << 16, source, DESTINATION)
        assert calls == [(raster, tuple(v & 0xffffffff for v in args))]
        assert unpack("<I", cpu.mem_read(AREA, 4)) == (123 + (count if flags & 1 else 0),)
        end = DRAW_DONE
    elif start == RESTORE:
        restored = old_y == 1 and flags & 128 and window_bottom == 0
        assert [address for address, _ in calls] == ([VESA] if restored else [])
        assert unpack('<I', cpu.mem_read(DS + 0x286b84, 4)) == (9 if restored else 0,)
        if restored:
            assert calls[0][1][0] == 7
        end = RESTORE_DONE
    else:
        assert local(0x94) == ((0x2c0000 + (X >> 2) if start == PLANAR else 0x300000 + X) + 0x407)
        end = DRAW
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
