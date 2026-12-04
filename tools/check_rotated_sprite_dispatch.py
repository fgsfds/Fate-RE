"""Check rotated-sprite texture flips, renderer choice, and raster setup."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

FRAME = STACK - 0xd0
ENTRY, VESA, SOLID, MASKED = 0x57aba, 0x4417c, 0x742d0, 0x742f0
COLUMNS, GENERIC, CHAINED = 0x5853b, 0x5854c, 0x58db7
PAGE, BANK_LOCK, FRAMEBUFFER = DS + 0x286b50, DS + 0x286b54, DS + 0x286b84
BACKEND, CHAIN = DS + 0x2891db, DS + 0x14003
PALETTES, DELTAS = DS + 0x199010, DS + 0x199020
PAGE_INDEX, SOFT, LOOKUP = 7, 19, 0x380000
TEX_V, SINE_STEP, COS_STEP = 0x43210, -1002, 0x1100
SENTINEL = (11, 22, 33, 44)
CASES = (
    (0, 0, 80, 0, 0, 0),
    (0x44, 0, 256, 0, 0, 0),
    (0x80, 0, 150, 1, 0, 0),
    (0xc0, 0, 120, 1, 1, 0),
    (0x80, 0, 140, 2, 0, 0),
    (1, 0, 140, 0, 0, 0),
    (0, 0, 140, 0, 0, 1),
    (0, 512, 140, 0, 0, 0),
    (0, 1024, 257, 0, 0, 0),
)
MUTATIONS = ((0x57ac8, 8, 1), (0x57b0a, 0x40, 2), (0x57b1a, 0x74, 2),
             (0x57b82, 0x20, 1), (0x57b8b, 23, 1), (0x57bb5, 7, 1))


def check(memory, flags, angle, height, video, lock, chained):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for offset, value in ((0x20, SINE_STEP), (0x5c, LOOKUP), (0x70, 20),
                          (0xa8, height), (0xac, COS_STEP), (0xbc, angle), (0xe0, flags)):
        pack_into("<i", frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    for address, value in ((PAGE, PAGE_INDEX), (BANK_LOCK, lock), (FRAMEBUFFER, SOFT)):
        cpu.mem_write(address, pack("<I", value))
    cpu.mem_write(BACKEND, bytes((video,)))
    cpu.mem_write(CHAIN, bytes((chained,)))
    for address in (PALETTES, DELTAS):
        cpu.mem_write(address, pack("<4I", *SENTINEL))
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_EAX, TEX_V), (UC_X86_REG_EDI, COS_STEP)):
        cpu.reg_write(reg, value)
    calls = []

    def call(emu, address, _size, _data):
        argument = emu.reg_read(UC_X86_REG_EAX)
        calls.append((address, argument))
        if address == VESA:
            assert unpack("<I", emu.mem_read(FRAMEBUFFER, 4)) == (0,)
            assert unpack("<I", emu.mem_read(FRAME + 0x3c, 4)) == (SOFT,)
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    for address in (VESA, SOLID, MASKED):
        cpu.hook_add(UC_HOOK_CODE, call, begin=address, end=address)
    for address in (COLUMNS, GENERIC, CHAINED):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(ENTRY, 0, count=500)

    end = CHAINED if chained or flags & 1 else GENERIC if angle & 0x3ff or height > 256 else COLUMNS
    page_changed = video == 1 and flags & 0x80 and not lock
    expected_calls = [(VESA, PAGE_INDEX)] if page_changed else []
    if end == COLUMNS:
        expected_calls.append((SOLID if flags & 0x40 else MASKED, 24))
    assert calls == expected_calls and cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<I", cpu.mem_read(FRAMEBUFFER, 4)) == (0 if page_changed else SOFT,)

    v, sine, cosine = TEX_V, SINE_STEP, COS_STEP
    if flags & 4:
        v, sine, cosine = (height << 16) - 1 - v, -sine, -cosine
    if end == COLUMNS:
        v <<= 8
        cosine <<= 8
    for offset, value in ((0x20, sine), (0x28, v), (0xac, cosine)):
        assert unpack("<I", cpu.mem_read(FRAME + offset, 4)) == (value & 0xffffffff,)
    assert unpack("<4I", cpu.mem_read(PALETTES, 16)) == ((LOOKUP,) * 4 if end == COLUMNS else SENTINEL)
    expected_deltas = (cosine & 0xffffffff,) * 4 if end == COLUMNS else SENTINEL
    assert unpack("<4I", cpu.mem_read(DELTAS, 16)) == expected_deltas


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
