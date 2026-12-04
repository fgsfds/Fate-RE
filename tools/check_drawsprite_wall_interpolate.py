"""Check wall-sprite interpolation and the integer-to-x87 reciprocal handoff."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, CONTINUE = 0x4e54e, 0x4e634
SCRATCH, TABLE = DS + 0x286b20, DS + 0x1d3160


def check(memory, left_depth, right_depth, left_side, right_side, tile_width, viewport, half, first, last):
    frame = bytearray(range(0xc8))
    for off, value in (
        (0x24, right_depth), (0x28, right_side), (0x2c, left_depth),
        (0x30, left_side), (0x60, tile_width),
    ):
        pack_into('<i', frame, off, value)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    for off, value in ((0x140b5, viewport), (0x286b08, half), (0x1c715c, first), (0x1c515c, last)):
        cpu.mem_write(DS + off, pack('<i', value))
    table = [signed(i * 123456789 + 154347, 32) for i in range(2048)]
    cpu.mem_write(TABLE, pack('<2048i', *table))
    guard = bytearray(range(12))
    cpu.mem_write(SCRATCH - 4, bytes(guard))

    def stop(emu, addr, size, data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=CONTINUE, end=CONTINUE)
    cpu.emu_start(START, 0, count=160)

    def mul_shift(a, b, amount):
        return signed((a * b) >> amount, 32)

    width_step = signed(-mul_shift(left_depth, tile_width, 10), 32)
    x_offset = signed(first - half, 32)
    scaled_left = mul_shift(left_side, viewport, 10)
    scaled_depth = mul_shift(x_offset, left_depth, 9)
    numerator = signed((scaled_left - scaled_depth) * tile_width, 32) >> 3
    depth_step = signed(right_depth - left_depth, 32) >> 8
    side_step = mul_shift(signed(left_side - right_side, 32), viewport, 11)
    denominator = signed(side_step + mul_shift(x_offset, depth_step, 2), 32)
    pack_into('<i', frame, 0x20, numerator)
    pack_into('<i', frame, 0x38, signed(last + 3, 32))
    pack_into('<ii', frame, 0xb4, width_step, depth_step)

    bits = unpack('<I', pack('<f', denominator))[0]
    pack_into('<I', guard, 4, bits)
    exponent = ((bits - 0x3f800000) & MASK) >> 23
    coefficient = table[(bits & 0x7ff000) >> 12] >> (exponent & 31)
    if denominator < 0:
        coefficient = ~coefficient
    for reg, expected in (
        (UC_X86_REG_EIP, CONTINUE), (UC_X86_REG_EAX, numerator),
        (UC_X86_REG_EBX, coefficient), (UC_X86_REG_EDI, denominator),
        (UC_X86_REG_ECX, exponent), (UC_X86_REG_ESP, STACK),
    ):
        if cpu.reg_read(reg) != expected & MASK:
            raise AssertionError(f'Wrong interpolation handoff register {reg}')
    if cpu.mem_read(STACK, len(frame)) != frame or cpu.mem_read(SCRATCH - 4, len(guard)) != guard:
        raise AssertionError('Wrong interpolation frame or reciprocal bits')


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
        (10000, 13200, -207, 1119, 31, 320, 160, 0, 208),
        (10000, 13200, 1119, -207, 31, 320, 160, 319, 319),
        (64000, 64000, 0, 0, 31, 320, 160, 160, 160),
        (18000, 28000, -116, 255, 65, 640, 320, 17, 639),
        (6007, 3728, 28488, -21602, 175, 659, 329, -33, 629),
        (-2147483648, 2147483647, 2147483647, -2147483648, 32767, 193, 132, 0, 191),
        (2147483647, -2147483648, -2147483648, 2147483647, -32768, -3, 155, 0, 311),
        (920300, -1976689, 21998866, -21998866, 1, 1024, 512, 4, 898),
        (320, 768, 0, 0, 9, 320, 160, 160, 160),
        (256, 256, 4, -15, 9, 1024, 512, 63, 512),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4e5f0, 2, 0), (0x4e59a, 2, 1), (0x4e61a, 9, 4))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated interpolation code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
