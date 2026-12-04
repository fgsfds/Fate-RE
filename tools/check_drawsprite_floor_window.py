"""Check floor-sprite scan bounds against the active viewport."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EIP,
    UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, END = 0x4fd03, 0x50017
UPPER, LOWER = DS + 0x19aa60, DS + 0x1a63e0
WINDOW_TOP, WINDOW_BOTTOM = DS + 0x1f13a0, DS + 0x1f8020
COUNT = 32


def check(memory, bounds, origin, occluders):
    frame = bytearray((13 * n + 63) & 255 for n in range(0xc8))
    pack_into('<i', frame, 0xc, bounds[1])
    pack_into('<i', frame, 0x14, bounds[0])
    upper = [27 + i * 3 % 114 for i in range(COUNT)]
    lower = [189 - i * 11 % 143 for i in range(COUNT)]
    top = [i * 13 % 119 + 5 for i in range(COUNT)]
    bottom = [175 - i * 17 % 131 for i in range(COUNT)]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    for dest, values in ((UPPER, upper), (LOWER, lower),
                         (WINDOW_TOP + origin[0] * 2, top), (WINDOW_BOTTOM + origin[0] * 2, bottom)):
        cpu.mem_write(dest, pack(f'<{COUNT}h', *values))
    for offset, value in (
        (0x286b9c, origin[0]), (0x286b94, origin[1]), (0x140b1, occluders),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.emu_start(START, END, count=1000)
    left, right = (signed(coord + 65535, 32) >> 16 for coord in bounds)
    pack_into('<2i', frame, 0x48, right, left)
    pack_into('<I', frame, 0x3c, (occluders - 1) & MASK)
    for i in range(left, right + 1):
        upper[i] = signed(max(upper[i], signed(top[i] - origin[1], 32)), 16)
        lower[i] = signed(min(lower[i], signed(bottom[i] - origin[1], 32)), 16)
    for address, expected in (
        (STACK, frame), (UPPER, pack(f'<{COUNT}h', *upper)), (LOWER, pack(f'<{COUNT}h', *lower)),
    ):
        if cpu.mem_read(address, len(expected)) != expected:
            raise AssertionError(f'Wrong viewport clip row or guard at {address:#x}')
    for reg, value in (
        (UC_X86_REG_EBP, max(left, right + 1)), (UC_X86_REG_ECX, right),
        (UC_X86_REG_EDI, origin[1]), (UC_X86_REG_ESI, origin[1]),
        (UC_X86_REG_EIP, END), (UC_X86_REG_ESP, STACK),
    ):
        if cpu.reg_read(reg) != value & MASK:
            raise AssertionError('Wrong viewport clipping continuation')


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
        ((0x11908, 0x101281), (33, 17), 19),
        ((0x60000, 0x60000), (17, 31), 0),
        ((0xa6719, 0x92310), (51, 77), -2147483648),
        ((0x40000, 0x144432), (177, -54), 2147483647),
        ((0x42161, 0x154801), (119, 65736), 166),
        ((0x15, 0x35), (257, -199121), 78),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4fd54, 0x7c, 0), (0x4fd7c, 0x7c, 0),
                 (0x4fd85, 0xe0, 0), (0x4fd92, 0x40, 1))
    for addr, byte, witness in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor window code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
