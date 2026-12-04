"""Check the rotated sprite's final scanlines and timer cadence."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd0
BEGIN, END, TIMER = 0x58c7c, 0x590f2, 0x31ec4
SOLID, MASKED, REVERSE = 0x75120, 0x75250, 0x75310
U, V, DU, DV, HEIGHT = 0x28051, 0x39418, -3200, 4900, 61
PAGE, TILE, STRIDE, RIGHT = 0x390000, 0x350000, 400, 19
LEFT = 3
CASES = ((31, 35, 0, False), (31, 35, 64, False), (29, 34, 64, True),
         (6, 7, 0, False), (30, 33, 64, False))
MUTATIONS = ((0x58c87, 0x40, 3), (0x58c9b, 0, 4),
             (0x58d04, 15, 0), (0x58d24, 3, 1), (0x58d51, 0x09, 2))


def check(memory, first, stop, flags, reversed_span):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for offset, value in ((0x24, RIGHT), (0x28, V), (0x2c, first),
                          (0x9c, int(reversed_span)), (0xa0, DU), (0xa4, TILE),
                          (0xa8, HEIGHT), (0xac, DV), (0xb0, first),
                          (0xb4, stop), (0xb8, U), (0xe0, flags)):
        pack_into("<i", frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    for y in range(first, stop + 3):
        cpu.mem_write(DS + 0x286bb0 + 4 * y, pack("<I", y * STRIDE))
        cpu.mem_write(DS + 0x197d50 + 4 * y, pack("<I", LEFT))
    cpu.mem_write(DS + 0x286b74, pack("<I", PAGE))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    events = []
    regs = UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI

    def call(emu, address, _size, _data):
        if address == TIMER:
            y = unpack("<i", emu.mem_read(FRAME + 0x2c, 4))[0]
            events.append((address, y))
        else:
            events.append((address, tuple(emu.reg_read(r) for r in regs)))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (TIMER, SOLID, MASKED, REVERSE):
        cpu.hook_add(UC_HOOK_CODE, call, begin=address, end=address)
    cpu.emu_start(BEGIN, END, count=1700)

    expected, u, v = [], U, V
    target = MASKED if not flags & 64 else REVERSE if reversed_span else SOLID
    for y in range(first + 1, stop):
        u, v = u + DU, v + DV
        if y % 32 == 0:
            expected.append((TIMER, y))
        args = (RIGHT - LEFT, TILE + (u >> 16) * HEIGHT + (v >> 16), 0,
                (u << 16) & 0xffffffff if target != REVERSE else 0, (v << 16) & 0xffffffff,
                PAGE + y * STRIDE + RIGHT)
        expected.append((target, args))
    assert events == expected, (events, expected)
    assert unpack("<i", cpu.mem_read(FRAME + 0xb8, 4)) == (u,)
    assert unpack("<i", cpu.mem_read(FRAME + 0x28, 4)) == (v,)
    assert unpack("<i", cpu.mem_read(FRAME + 0xb0, 4)) == (stop - 1,)
    assert cpu.reg_read(UC_X86_REG_EIP) == END and cpu.reg_read(UC_X86_REG_ESP) == FRAME


def check_setup(memory, flags, x_step):
    begin, end = 0x5854c, 0x585cf
    reverse, solid, masked = 0x752b0, 0x75080, 0x75230
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    y_step, lookup = -7000, 0x380000
    for pos, value in ((0xe0, flags), (0x78, x_step), (0xa8, HEIGHT), (0x20, y_step),
                       (0x5c, lookup), (0x9c, 11)):
        pack_into("<i", frame, pos, value)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    events = []
    regs = UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI

    def call(emu, address, _size, _data):
        events.append((address, tuple(emu.reg_read(r) for r in regs)))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (reverse, solid, masked):
        cpu.hook_add(UC_HOOK_CODE, call, begin=address, end=address)
    cpu.emu_start(begin, end, count=250)
    target = masked if not flags & 64 else solid if x_step & 65535 else reverse
    args = (0 if target == reverse else x_step << 16, y_step << 16,
            (x_step >> 16) * HEIGHT + (y_step >> 16), lookup, 0 if target == reverse else HEIGHT, 0)
    assert events == [(target, tuple(n & 0xffffffff for n in args))]
    assert unpack("<I", cpu.mem_read(FRAME + 0x9c, 4)) == (11 if target == masked else int(target == reverse),)
    assert cpu.reg_read(UC_X86_REG_EIP) == end and cpu.reg_read(UC_X86_REG_ESP) == FRAME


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
    for flags, x_step in ((64, 0x20000), (64, 0x19234), (0, 0x19234)):
        check_setup(memory, flags, x_step)
    changed = bytearray(memory)
    assert changed[0x58554] == 64
    changed[0x58554] = 32
    try:
        check_setup(bytes(changed), 64, 0x20000)
    except (AssertionError, UcError):
        pass
    else:
        raise AssertionError("Fixture accepted the horizontal material flag mutation")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + 3, mutations=len(MUTATIONS) + 1))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
