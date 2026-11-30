"""Check wall-sprite plane clamps, raster call ABI, and depth columns."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_EDI, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, CONTINUE, OWALLMOST = 0x4e97a, 0x4eead, 0x5e350
SCRATCH, TABLE = DS + 0x286b20, DS + 0x1d3160
UPPER, LOWER, DEPTH = DS + 0x19aa60, DS + 0x1a63e0, DS + 0x1a18e0


def check(memory, planes, modes, origin, bottom, camera, first, last, scale, step, count):
    frame = bytearray(range(0xc8))
    sector = DS + 0x26fde0 + 37 * 40
    pack_into('<I', frame, 0xa0, sector)
    pack_into('<i', frame, 0x34, bottom)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(sector + 4, pack('<iiHH', *planes, *modes))
    for offset, value in ((0x286ad8, camera), (0x1c715c, first), (0x1c515c, last), (0x140b1, count)):
        cpu.mem_write(DS + offset, pack('<i', value))
    table = tuple(signed(54617123 + 65061379 * j, 32) for j in range(2048))
    cpu.mem_write(TABLE, pack('<2048i', *table))
    float_guard = bytearray(range(12))
    cpu.mem_write(SCRATCH - 4, bytes(float_guard))
    size = max(0, last - first + 1) + 2
    rows = bytearray(range(4 * size))
    row_address = DEPTH + 4 * (first - 1)
    cpu.mem_write(row_address, bytes(rows))
    for reg, value in (
        (UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, origin),
        (UC_X86_REG_ESI, scale), (UC_X86_REG_EDI, step),
    ):
        cpu.reg_write(reg, value & MASK)
    trace = []

    def hook(emu, addr, size, data):
        if addr == CONTINUE:
            emu.emu_stop()
            return
        stack = emu.reg_read(UC_X86_REG_ESP)
        trace.append(tuple(emu.reg_read(reg) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ESP)))
        pc = int.from_bytes(emu.mem_read(stack, 4), 'little')
        for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX):
            emu.reg_write(reg, 0xaf368600 + reg)
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, pc)

    for address in (CONTINUE, OWALLMOST):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(START, 0, count=2200)
    if not modes[0] & 1:
        bottom = max(bottom, planes[0])
    if not modes[1] & 1:
        origin = min(origin, planes[1])
    if trace != [(UPPER, 2047, (bottom - camera) & MASK, STACK - 4),
                 (LOWER, 2047, (origin - camera) & MASK, STACK - 4)]:
        raise AssertionError(f'Wrong owallmost argument registers or call order: {trace!r}')
    for column in range(first, last + 1):
        bits = unpack('<I', pack('<f', scale))[0]
        exponent = ((bits - 0x3f800000) & MASK) >> 23
        inverse = table[(bits & 0x7ff000) >> 12] >> (exponent & 31)
        if scale < 0:
            inverse = ~inverse
        pack_into('<I', rows, 4 * (column - first + 1), (inverse << 2) & MASK)
        pack_into('<I', float_guard, 4, bits)
        scale = signed(scale + step, 32)
    pack_into('<i', frame, 0x34, bottom)
    pack_into('<i', frame, 0x3c, signed(count - 1, 32))
    for address, expected in ((STACK, frame), (row_address, rows), (SCRATCH - 4, float_guard)):
        if cpu.mem_read(address, len(expected)) != expected:
            raise AssertionError(f'Wrong wall depth columns or guard at {address:#x}')
    for reg, expected in (
        (UC_X86_REG_EIP, CONTINUE), (UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, origin),
        (UC_X86_REG_ESI, scale), (UC_X86_REG_EDI, step),
    ):
        if cpu.reg_read(reg) != expected & MASK:
            raise AssertionError(f'Wrong wall depth continuation register {reg}')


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
        ((0, 1024), (0, 0), 2048, -36, 631, 8, 8, 50019, 243, 0),
        ((0, 1024), (2, 2), 2048, -36, 631, 0, 3, -50019, 243, 1),
        ((0, 1024), (1, 1), 2048, -36, 631, 9, 8, 4602, -123, 913),
        ((-502, 503), (0xa402, 0x4103), 1890, -8310, 0, 13, 29, -29998, 16000, 38),
        ((-2147483648, 2147483647), (0xa0, 0xf00), 2147483647, -2147483648, -1,
         309, 324, -2147483648, 2147483647, -2147483648),
        ((-2147483648, -2147483648), (3, 0), 2147483647, -2147483648, 2147483647,
         0, 21, 0, 0, 2147483647),
        ((-15, 4096), (0x8000, 0x9000), -14, 36, 531, 64, 81, 123456789, -64231111, 17),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4e988, 2, 1), (0x4e9b2, 2, 1), (0x4ea49, 3, 1))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated Z-band code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
