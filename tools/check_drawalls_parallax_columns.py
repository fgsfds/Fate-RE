"""Check the parallax neighbor gate and both sky-angle column loops."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

FRAME = STACK - 0x74
SCAN_WALL, WALL, SECTOR, LEFT, RIGHT = (
    DS + value for value in (0x1c2160, 0x2310a0, 0x27c3a0, 0x1c5160, 0x1c3160)
)
PARALLAX_TYPE, VIEW_ANGLE, CENTER, SCALE, ANGLE_TABLE, COLUMNS = (
    DS + value for value in (0x2891da, 0x289148, 0x286b08, 0x286b04, 0x1dcde0, 0x19ffe0)
)
FIRST, LAST, SCAN, WALL_ID, SECTOR_ID = 4, 8, 11, 13, 3
ANGLES = (-17, 4, 166, -116, 2039)


def check(memory, floor, neighbor, flags, one_way, table, shift, original_left):
    start, after, skip = (0x45f49, 0x4603b, 0x460c2) if floor else (0x4590e, 0x459ff, 0x45a86)
    view_angle, center, scale = -81, 6, 0x3a23751
    frame = bytearray(b'\xa8' * 0x74)
    pack_into('<i', frame, 0x40, SCAN)
    pack_into('<i', frame, 0x08, shift)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    poison = b'\xde' * (4 * (LAST - FIRST + 3))
    cpu.mem_write(COLUMNS + 4 * (FIRST - 1), poison)
    for address, fmt, value in (
        (SCAN_WALL + 2 * SCAN, '<h', WALL_ID),
        (WALL + 32 * WALL_ID + 12, '<h', neighbor),
        (WALL + 32 * WALL_ID + 14, '<h', 0x201 | int(one_way) * 32),
        (SECTOR + 40 * SECTOR_ID + (14 if floor else 12), '<h', flags),
        (SECTOR + 40 * SECTOR_ID + (12 if floor else 14), '<h', flags ^ 1),
        (LEFT + 4 * SCAN, '<i', FIRST),
        (RIGHT + 4 * SCAN, '<i', LAST),
        (PARALLAX_TYPE, '<B', table),
        (VIEW_ANGLE, '<h', view_angle),
        (CENTER, '<i', center),
        (SCALE, '<i', scale),
    ):
        cpu.mem_write(address, pack(fmt, value))
    cpu.mem_write(ANGLE_TABLE + FIRST * 2, pack('<5h', *ANGLES))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBX, SCAN)
    cpu.reg_write(UC_X86_REG_ESI, original_left & 0xffffffff)
    hidden = neighbor >= 0 and flags & 1 and not one_way
    stop = skip if hidden else after
    cpu.emu_start(start, stop, count=260)
    expected_left = original_left
    contents = poison
    if not hidden:
        if original_left == -1:
            expected_left = FIRST
        if table:
            deltas = ANGLES
        else:
            deltas = tuple((x - center) * scale >> 23 for x in range(FIRST, LAST + 1))
        values = tuple(((view_angle + delta) & 2047) >> (shift & 31) for delta in deltas)
        contents = poison[:4] + pack('<5i', *values) + poison[-4:]
    pack_into('<i', frame, 0x20, neighbor)
    pack_into('<i', frame, 0x28, WALL_ID)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong sky neighbor or wall index')
    if cpu.mem_read(COLUMNS + 4 * (FIRST - 1), len(contents)) != contents:
        raise AssertionError('Wrong parallax angle values or column bounds')
    regs = ((UC_X86_REG_EIP, stop), (UC_X86_REG_ESP, FRAME), (UC_X86_REG_ESI, expected_left & 0xffffffff))
    for reg, value in regs:
        if cpu.reg_read(reg) != value:
            raise AssertionError(f'Wrong sky scan continuation register {reg}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    inputs = (
        (-1, 1, False, 0, 3, -1), (SECTOR_ID, 1, False, 1, 0, -1),
        (SECTOR_ID, 1, True, 1, 3, 2), (SECTOR_ID, 0, False, 2, -2, -1),
        (SECTOR_ID, 0x200, True, 0, 0, 1),
    )
    for floor in (False, True):
        for case in inputs:
            check(memory, floor, *case)
    mutations = ((0x45951, 0x40, False, 2), (0x46025, 0xd1, True, 2), (0x459ab, 0x08, False, 0))
    for address, replacement, floor, witness in mutations:
        altered = bytearray(memory)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), floor, *inputs[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated angle builder at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=2 * len(inputs), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
