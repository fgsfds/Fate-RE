"""Exercise inventory release paths with sound and selection calls stubbed."""
import argparse
from pathlib import Path
from struct import pack, unpack
from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

GRID = DS + 0x3b9d
CASES = (
    (0, 0, 0, 0, None),
    (91, 0, 0, 0, 13),
    (91, 17, 42, 0, 12),
    (91, 17, 0x29f, 10, 3),
    (91, 17, 0x29f, 32760, 3),
    (91, 17, 0, 0, 14),
)

def check(memory, case):
    held, cell, replacement, stock, event = case
    cpu = engine(memory)
    cpu.mem_write(GRID, bytes(72))
    row, column, old_row, old_column = 5, 4, 1, 2
    slot = GRID + 2 * (row * 6 + column)
    old_slot = GRID + 2 * (old_row * 6 + old_column)
    cpu.mem_write(slot, pack("<h", cell))
    cpu.mem_write(STACK + 0x18, pack("<I", row))
    cpu.mem_write(STACK + 0x30, pack("<I", column))
    for off, value in ((0x2bf6, held), (0x3e12, 1), (0x7f8dc, old_row),
                       (0x7f8da, old_column), (0x7f8d8, 77), (0x227d, stock),
                       (0x226d, 0)):
        cpu.mem_write(DS + off, pack("<H", value & 0xffff))
    cpu.mem_write(DS + 0x770c8, pack("<I", 99))
    cpu.reg_write(UC_X86_REG_EDI, 0xabcd0000 | replacement)
    calls = []
    for address in (0x34f79, 0x380d8):
        cpu.mem_write(address, b"\xc3")
    def capture(emu, address, size, user):
        args = tuple(emu.reg_read(r) for r in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        sp = emu.reg_read(UC_X86_REG_ESP)
        calls.append((address, args, unpack("<I", emu.mem_read(sp, 4))[0]))
        for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
            emu.reg_write(r, 0xdead1234)
    for address in (0x34f79, 0x380d8):
        cpu.hook_add(UC_HOOK_CODE, capture, begin=address, end=address)
    cpu.emu_start(0x11d12, 0x11e16, count=250)
    expected_calls = []
    if event is not None:
        site, ret = ((0x380d8, 0x11dae) if event == 3 else
                     (0x34f79, {13:0x11d5f, 12:0x11dc0, 14:0x11dd9}[event]))
        if event == 3:
            # Only EAX is an input to selection. Capture it independently.
            expected_calls = [(site, calls[0][1], ret)] if calls else []
            if not calls or calls[0][1][0] != 3:
                return False
        else:
            expected_calls = [(site, (event, 0, 0, 0), ret)]
    expected = bytearray(72)
    expected[(row * 6 + column) * 2: (row * 6 + column) * 2 + 2] = pack("<H",
        (held if event == 13 else replacement if event == 12 else cell if event != 3 else 0))
    if event == 14:
        expected[(old_row * 6 + old_column) * 2: (old_row * 6 + old_column) * 2 + 2] = pack("<H", 77)
    word = lambda off: unpack("<H", cpu.mem_read(DS + off, 2))[0]
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x11e16
            and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and bytes(cpu.mem_read(GRID, 72)) == bytes(expected)
            and calls == expected_calls and word(0x2bf6) == 0 and word(0x3e12) == 0
            and word(0x227d) == ((stock + 50) & 0xffff if event == 3 else stock)
            and word(0x226d) == (1 if event == 3 else 0)
            and unpack("<I", cpu.mem_read(DS + 0x770c8, 4))[0] == (3 if event == 3 else 99))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, case), case
    for address, before, after, case in (
        (0x11d8f, 50, 49, CASES[3]),
        (0x11d56, 13, 12, CASES[1]),
        (0x11df1, 0xe2, 0xe1, CASES[5]),
    ):
        assert memory[address] == before, (hex(address), memory[address])
        altered = memory[:address] + bytes([after]) + memory[address+1:]
        assert not check(altered, case), hex(address)
    print("PASS: six release/drop cases and three mutation controls")

if __name__ == "__main__":
    main()
