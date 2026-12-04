"""Check inventory pickup, grouped replacements and input latching."""
import argparse
from pathlib import Path
from struct import pack, unpack
from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EIP,
)

CASES = (
    (1, 0, 0, 7, 0, (), 7, 0),
    (1, 1, 0, 8, 0, (), 8, 0),
    (1, 0, 1, 0, 0, (), 0, 0),
    (1, 0, 1, 70, 0, ((0, 1, 70),), 0, 70),
    (1, 1, 1, 70, 0, ((1, 2, 70),), 0, 70),
    (1, 0, 1, 70, 0, ((3, 4, 70),), 0, 70),
    (1, 0, 1, 70, 0, ((2, 3, 70), (2, 2, 40), (2, 1, 20)), 20, 40),
    (1, 0, 1, 99, 0, ((5, 7, 99), (5, 5, 55), (5, 2, 22)), 22, 55),
    (1, 0, 1, 123, 0, (), 0, 123),
    (1, 0, 1, 90, 0, ((4, 5, 90), (4, 3, 33), (4, 2, 22), (4, 1, 11)), 0, 11),
    (1, 0, 1, 77, 9, (), 9, 77),
    (0x100, 1, 1, 77, 0, (), 0, 77),
)

def check(memory, case):
    buttons, latch, mode, item, held, groups, result_held, result_item = case
    cpu = engine(memory)
    row, column = 4, 5
    grid = DS + 0x3b9d
    cpu.mem_write(grid, bytes(72))
    slot = (row * 6 + column) * 2
    cpu.mem_write(grid + slot, pack("<h", item))
    cpu.mem_write(STACK + 0x18, pack("<I", row))
    cpu.mem_write(STACK + 0x30, pack("<I", column))
    cpu.mem_write(DS + 0x13654, b"\x02")
    cpu.mem_write(DS + 0x6793c, bytes((mode ^ 1, mode ^ 1, mode)))
    cpu.mem_write(DS + 0x3e14, bytes(96))
    for group, index, value in groups:
        cpu.mem_write(DS + 0x3e14 + group * 16 + index * 2, pack("<h", value))
    for off, value in ((0x7dee2, buttons), (0x3e12, latch), (0x2bf6, held),
                       (0x7f8dc, 2), (0x7f8da, 1), (0x7f8d8, 88)):
        cpu.mem_write(DS + off, pack("<h", value))
    cpu.reg_write(UC_X86_REG_ESI, 0x12340000)
    cpu.reg_write(UC_X86_REG_EDI, 0)
    cpu.mem_write(0x34f79, b"\xc3")
    cpu.mem_write(0x57181, b"\xc2\x20\x00")
    calls = []
    def capture(emu, address, size, user):
        calls.append(tuple(emu.reg_read(r) for r in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)))
        for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX):
            emu.reg_write(r, 0x76543210)
    cpu.hook_add(UC_HOOK_CODE, capture, begin=0x34f79, end=0x34f79)
    cpu.emu_start(0x11b38, 0x11e16, count=2500)
    expected = bytearray(72)
    expected[slot:slot+2] = pack("<h", result_item)
    word = lambda off: unpack("<h", cpu.mem_read(DS + off, 2))[0]
    saved = (row, column, item) if buttons & 1 and held == 0 else (2, 1, 88)
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x11e16
            and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and bytes(cpu.mem_read(grid, 72)) == bytes(expected)
            and word(0x2bf6) == result_held
            and word(0x3e12) == (1 if buttons & 1 else 0)
            and tuple(word(o) for o in (0x7f8dc, 0x7f8da, 0x7f8d8)) == saved
            and calls == ([(11, 0, 0, 0)] if buttons & 1 and latch == 0 else []))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), case
    for address, before, after, case in (
        (0x11c8b, 0x31, 0x09, CASES[6]),
        (0x11c48, 0xe1, 0xe9, CASES[7]),
        (0x11b56, 11, 12, CASES[0]),
    ):
        assert memory[address] == before, (hex(address), memory[address])
        altered = memory[:address] + bytes([after]) + memory[address+1:]
        assert not check(altered, case), hex(address)
    print("PASS: twelve inventory-pickup cases and three mutation controls")

if __name__ == "__main__":
    main()
