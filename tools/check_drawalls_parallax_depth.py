"""Check flat and cosine-corrected parallax depths on both planes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

FRAME = STACK - 0x74
SCAN, FIRST = 9, 7
TYPE, ANGLES, SINE, VIEW_RANGE, DEPTH, LEFT, RIGHT, NEXT = (
    DS + value for value in (0x2891da, 0x1dcde0, 0x2300a0, 0x286b14, 0x1a4ae0, 0x1c5160,
                             0x1c3160, 0x1d8560)
)
DWORD = 0xffffffff
COLUMN_ANGLES = (-719, 581, -39, 99)
SINE_VALUES = (6300, -16384, 16384, -3)


def check(memory, floor, parallax_type, count, view_range, next_scan):
    start, stop = (0x4603b, 0x461e3) if floor else (0x459ff, 0x45ba9)
    frame = bytearray(b'\xaf' * 0x74)
    pack_into('<i', frame, 0x40, SCAN)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    poison = b'\xda' * (4 * (count + 2))
    for addr, data in (
        (0, memory), (FRAME, bytes(frame)), (TYPE, pack('<B', parallax_type)),
        (LEFT + 4 * SCAN, pack('<i', FIRST)), (RIGHT + 4 * SCAN, pack('<i', FIRST + count - 1)),
        (ANGLES + 2 * FIRST, pack('<4h', *COLUMN_ANGLES)), (VIEW_RANGE, pack('<i', view_range)),
        (NEXT + 2 * SCAN, pack('<h', next_scan)), (DEPTH + 4 * (FIRST - 1), poison)
    ):
        cpu.mem_write(addr, data)
    for angle, value in zip(COLUMN_ANGLES, SINE_VALUES, strict=True):
        cpu.mem_write(SINE + 2 * ((angle + 512) & 2047), pack('<h', value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(start, stop, count=210)
    values = ((view_range,) * count if parallax_type != 2
              else tuple(view_range * sine >> 14 for sine in SINE_VALUES[:count]))
    expected = poison[:4] + pack(f'<{count}I', *(depth & DWORD for depth in values)) + poison[-4:]
    if cpu.mem_read(DEPTH + 4 * (FIRST - 1), len(expected)) != expected:
        raise AssertionError('Wrong sky depth values or column bounds')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong sky depth frame')
    regs = (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP), cpu.reg_read(UC_X86_REG_EAX))
    if regs != (stop, FRAME, next_scan & DWORD):
        raise AssertionError('Wrong next scan after sky depths')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    inputs = ((0, 1, 16132, -1), (1, 4, 0x389823aa, 27), (2, 4, 0x389823aa, 27),
              (2, 1, -0x312823aa, -1))
    for floor in (False, True):
        for case in inputs:
            check(memory, floor, *case)
    mutations = ((0x45a0f, 1, False, 2), (0x460b2, 0, True, 1), (0x4607d, 13, True, 2))
    for address, replacement, floor, witness in mutations:
        altered = bytearray(memory)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), floor, *inputs[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated sky depth at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=2 * len(inputs), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
