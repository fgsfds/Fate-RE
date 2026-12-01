"""Verify inventory held-item and cursor renderer call contracts."""
import argparse
from pathlib import Path
from struct import pack, unpack
from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

def check(memory, held, x, y):
    cpu = engine(memory)
    bounds = (17, 311, 9, 181)
    cpu.mem_write(STACK, pack("<4I", *bounds))
    cpu.mem_write(DS + 0x2bf0, pack("<hh", x, y))
    cpu.reg_write(UC_X86_REG_ESI, 0xabcd0190)
    draw = 0x57181
    cpu.mem_write(draw, b"\xc2\x20\x00")
    calls = []
    def capture(emu, address, size, user):
        regs = tuple(emu.reg_read(r) for r in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        sp = emu.reg_read(UC_X86_REG_ESP)
        calls.append((regs, unpack("<9I", emu.mem_read(sp, 36))))
    cpu.hook_add(UC_HOOK_CODE, capture, begin=draw, end=draw)
    cpu.emu_start(0x11cd0 if held else 0x11e16, 0x11e54, count=200)
    regs = ((x << 16) & 0xffffffff, (y << 16) & 0xffffffff, 32767, 0)
    expected = [(regs, (0x11d0d, 0x190, 0, 0, 2, *reversed(bounds)))] if held else []
    expected.append((regs, (0x11e54, 0x174, 0, 0, 2, *reversed(bounds))))
    return (calls == expected and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and cpu.reg_read(UC_X86_REG_EIP) == 0x11e54)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for held in (False, True):
        for x, y in ((0, 0), (319, 199), (-17, -31), (32767, -32768)):
            assert check(memory, held, x, y), (held, x, y)
    altered = bytearray(memory)
    assert altered[0x11e47:0x11e4c] == b"\x68\x74\x01\x00\x00"
    altered[0x11e48] = 0x75
    assert not check(bytes(altered), False, 17, 31)
    print("PASS: eight held-item/cursor ABI cases and one mutation control")

if __name__ == "__main__":
    main()
