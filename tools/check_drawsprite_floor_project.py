"""Check floor-sprite screen projection, clamping, and strict extrema selection."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

START, END = 0x4fa00, 0x4fb15
SIDE, HEIGHT, DEPTH = DS + 0x1990b0, DS + 0x199110, DS + 0x199130
OUTPUT = DS + 0x1990d0
CAPACITY = 8


def i32(value):
    return signed(value, 32)


def divide(dividend, divisor):
    quotient = abs(dividend) // abs(divisor)
    return -quotient if (dividend < 0) != (divisor < 0) else quotient


def check(memory, viewport, horizon, polygon):
    frame = bytearray((n * 13 + 9) & 255 for n in range(0xc8))
    width, height = viewport
    expected = bytearray((n * 7 + 17) & 255 for n in range(8 * CAPACITY))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(OUTPUT, bytes(expected))
    for dest, point_values in zip((SIDE, HEIGHT, DEPTH), zip(*polygon)):
        cpu.mem_write(dest, pack(f'<{len(polygon)}i', *point_values))
    for offset, value in ((0x140b5, width), (0x286af4, height), (0x286ae4, horizon)):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, len(polygon))
    cpu.emu_start(START, END, count=650)
    minimum, maximum, first, last = 2147483647, -2147483648, -1, -1
    scale = i32(width << 15)
    for i, (x, y, z) in enumerate(polygon):
        projected_x = i32(divide(x * scale, z) + scale)
        projected_y = i32(divide(y * scale, z) + (horizon << 16))
        screen_x = min(i32(width << 16), max(0, projected_x))
        screen_y = min(i32(height << 16), max(0, projected_y))
        pack_into('<i', expected, 4 * i, screen_x)
        pack_into('<i', expected, 4 * (CAPACITY + i), screen_y)
        if screen_x < minimum:
            minimum, first = screen_x, i
        if screen_x > maximum:
            maximum, last = screen_x, i
    pack_into('<4i', frame, 0xc, maximum, last, minimum, first)
    for addr, data in ((STACK, frame), (OUTPUT, expected)):
        if cpu.mem_read(addr, len(data)) != data:
            raise AssertionError(f'Wrong projected coordinate, extrema, or guard at {addr:#x}')
    for reg, value in (
        (UC_X86_REG_ESI, len(polygon)), (UC_X86_REG_ESP, STACK), (UC_X86_REG_EIP, END),
    ):
        if cpu.reg_read(reg) != value & MASK:
            raise AssertionError('Wrong floor polygon projection continuation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = (
        ((320, 200), 100, ()),
        ((320, 200), 100, ((19, 17, 75), (21, 45, 75), (107, 85, 601), (-11, -4, 80))),
        ((320, 200), 100, ((-931, 73, 77), (-1180, -99, 81), (438, 69, 32), (605, -168, 71))),
        ((239, 191), 129, ((-95, -21, 95), (95, 119, 95), (126, -91, 126), (-139, 31, 139))),
        ((621, 401), 172, ((9217, -412, 13017), (-7510, 935, 19113), (10341, -6678, 13117))),
        ((619, 399), -28, ((112, -99, -80), (267, 45, -99), (-18, 71, -44))),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4fa7e, 0x7c, 2), (0x4fa95, 15, 2),
                 (0x4fae7, 0x7f, 2), (0x4fb02, 0x7c, 3))
    for addr, byte, witness in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor projection code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
