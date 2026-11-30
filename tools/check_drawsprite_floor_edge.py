"""Check floor-polygon upper and lower edge scan conversion."""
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

SCREEN_X, SCREEN_Y = DS + 0x1990d0, DS + 0x1990f0
UPPER, LOWER = DS + 0x19aa60, DS + 0x1a63e0


def divide(dividend, divisor):
    quotient = abs(dividend) // abs(divisor)
    return -quotient if (dividend < 0) != (divisor < 0) else quotient


def check(memory, polygon, first, last, lower):
    start, end = (0x4fcf9, 0x4fd03) if lower else (0x4fb15, 0x4fc14)
    current, stop = (last, first) if lower else (first, last)
    guard = (LOWER if lower else UPPER) - 4
    frame = bytearray((n * 7 + 11) & 255 for n in range(0xc8))
    pack_into('<I', frame, 0x10, last)
    pack_into('<I', frame, 0x18, first)
    rows = bytearray((n * 13 + 31) & 255 for n in range(100))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    for addr, values in zip((SCREEN_X, SCREEN_Y), zip(*polygon)):
        cpu.mem_write(addr, pack(f'<{len(polygon)}i', *values))
    cpu.mem_write(guard, bytes(rows))
    cpu.reg_write(UC_X86_REG_EBP, len(polygon))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_ESI, current)
    cpu.emu_start(start, end, count=1000)
    while current != stop:
        nxt = (current + 1) % len(polygon)
        a, b = (nxt, current) if lower else (current, nxt)
        x, y = polygon[a]
        next_x, next_y = polygon[b]
        current = nxt
        pack_into('<I', frame, 0, nxt)
        x0, x1 = (x + 65535) >> 16, (next_x + 65535) >> 16
        pack_into('<I', frame, 8, x1)
        if x0 >= x1:
            continue
        slope = divide((next_y - y) << 16, next_x - x)
        value = signed(y + (((x0 << 16) - x) * slope >> 16), 32)
        pack_into('<i', frame, 4, value)
        for column in range(x0, x1):
            pack_into('<h', rows, 4 + 2 * column, value >> 16)
            value = signed(value + slope, 32)
    for addr, expected in ((STACK, frame), (guard, rows)):
        if cpu.mem_read(addr, len(expected)) != expected:
            raise AssertionError(f'Wrong scan conversion value or guard at {addr:#x}')
    for reg, value in ((UC_X86_REG_EIP, end), (UC_X86_REG_ESI, stop), (UC_X86_REG_ESP, STACK)):
        if cpu.reg_read(reg) != value & MASK:
            raise AssertionError('Wrong floor-edge continuation')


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
        (((0x16758, 0x20000), (0x96209, 0x66501), (0x96209, 0x82000)), 0, 1),
        (((0x2421, 0x24581), (0x5a723, 0x61117), (0xc2455, 0x37651), (0x10000, 0x10000)), 0, 2),
        (((0x30010, 0x18547), (0x9ff11, 0x32468), (0x90000, 0x30000), (0x1ff00, 0x13212)), 3, 1),
        (((0x10001, 0x18000), (0x10097, 0x19000), (0x20000, 0x48000)), 0, 2),
        (((0x15970, 0x1ee00), (0x2ffa3, 0x45b31), (0x36785, 0x78750)), 0, 2),
        (((0x12000, 0x20000), (0x12000, 0x90000), (0x12000, 0x71111)), 1, 1),
    )
    upper_mutations = ((0x4fb5b, 0x8c, 0), (0x4fbd0, 0x29, 1),
                       (0x4fbe9, 0xff, 0), (0x4fb85, 0x0f, 1))
    lower_mutations = ((0x4fc55, 0x8c, 1), (0x4fcbf, 0x29, 1),
                       (0x4fcd8, 0xff, 0), (0x4fc7b, 0x0f, 0))
    for lower, mutations in ((False, upper_mutations), (True, lower_mutations)):
        for case in cases:
            check(memory, *case, lower)
        for addr, byte, case in mutations:
            changed = bytearray(memory)
            assert changed[addr] != byte
            changed[addr] = byte
            try:
                check(bytes(changed), *cases[case], lower)
            except AssertionError:
                continue
            raise AssertionError(f'Fixture accepted mutated floor edge code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': 2 * len(cases), 'mutations': len(upper_mutations) + len(lower_mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
