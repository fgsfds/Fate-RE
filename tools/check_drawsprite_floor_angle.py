"""Check wrapped floor-sprite angles and texture-origin products, and rotated pivots."""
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
    UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, END = 0x4f05a, 0x4f139
DEPTH, SIDE = DS + 0x199130, DS + 0x1990b0
SPRITE, SINE = DS + 0x1e4300, DS + 0x2300a0


def check(memory, sprite_angle, view_angle, widths, origins, repeats):
    frame = bytearray((7 * i + 27) & 255 for i in range(0xc8))
    pack_into('<i', frame, 0x60, widths[0])
    pack_into('<i', frame, 0x9c, widths[1])
    pack_into('<I', frame, 0x6c, SPRITE)
    pack_into('<i', frame, 0xb0, origins[1])
    table = [((i * 519 + 419) & 65535) - 32768 for i in range(2048)]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE + 0x14, pack('<BB6xh', *repeats, sprite_angle))
    cpu.mem_write(DS + 0x289148, pack('<h', view_angle))
    cpu.mem_write(SINE, pack('<2048h', *table))
    depth, side = 0x9c742c91, 0x3807412b
    cpu.mem_write(DEPTH, pack('<I', depth))
    cpu.mem_write(SIDE, pack('<I', side))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, origins[0] & MASK)
    cpu.reg_write(UC_X86_REG_EDX, SPRITE)
    cpu.emu_start(START, END, count=100)

    angle = (sprite_angle - view_angle) & 2047
    cosine, sine = table[(angle + 512) & 2047], table[angle]
    pack_into('<I', frame, 0x3c, angle)
    pack_into('<i', frame, 0x80, sine)
    pack_into('<i', frame, 0x90, cosine)
    x = signed(((widths[0] >> 1) + origins[0]) * repeats[0], 32)
    y = signed(((widths[1] >> 1) + origins[1]) * repeats[1], 32)
    pack_into('<i', frame, 0x1c, x)
    depth += (sine * x + cosine * y) >> 12
    side += (sine * y - cosine * x) >> 12
    for reg, expected in (
        (UC_X86_REG_EIP, END), (UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, origins[1]),
        (UC_X86_REG_EDX, SPRITE), (UC_X86_REG_ECX, y),
    ):
        if cpu.reg_read(reg) != expected & MASK:
            raise AssertionError('Wrong floor angle or origin handoff')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong floor angle frame or guard')
    for address, value in ((DEPTH, depth), (SIDE, side)):
        if cpu.mem_read(address, 4) != pack('<I', value & MASK):
            raise AssertionError('Wrong floor pivot coordinate')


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
        (0, 0, (13, 256), (2, -17), (31, 71)),
        (-1, 0, (-27, -32), (43, 14), (31, 69)),
        (2047, -5, (35, 33), (-19, -10), (207, 255)),
        (32767, -32768, (2147483647, -2147483648), (2147483647, -2147483648), (239, 201)),
        (-16301, 31798, (1, 2), (-5, 18), (0, 255)),
    )
    for case in cases:
        check(memory, *case)

    mutations = ((0x4f079, 0x80, 0), (0x4f0a5, 0xe8, 1), (0x4f0c9, 0x14, 0),
                 (0x4f0f3, 13, 2), (0x4f108, 0xd6, 3))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor angle at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
