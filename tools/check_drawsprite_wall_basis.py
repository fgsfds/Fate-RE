"""Check wall-sprite signed offsets, trigonometric basis, and endpoint frame."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP,
    UC_X86_REG_ESP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
)

START, WALL, FLOOR = 0x4e133, 0x4e236, 0x4ef6f
PROJECTED, REJECT = 0x4e2d2, 0x50266
SPRITE, SINE = DS + 0x2710a0 + 123 * 44, DS + 0x2300a0


def check(memory, orientation, flags, tile_bits, offset, offsets_y, width, height,
          x, y, angle, repeat, camera_x, camera_y, sine_values, ray, *, project=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(range(0xc8))
    for at, value in ((0x64, flags), (0x6c, SPRITE), (0xb0, offsets_y), (0xbc, tile_bits)):
        pack_into('<I', frame, at, value & MASK)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE, pack('<ii', x, y))
    cpu.mem_write(SPRITE + 0x14, pack('<B', repeat))
    cpu.mem_write(SPRITE + 0x1c, pack('<h', angle))
    for reg, value in (
        (UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, orientation), (UC_X86_REG_EBP, offset),
        (UC_X86_REG_ECX, 0xa8134ea7), (UC_X86_REG_EDX, 0xc0009918),
    ):
        cpu.reg_write(reg, value & MASK)
    tile = signed(tile_bits, 16)
    for address, fmt, item in (
        (DS + 0x1f2020 + tile * 2, '<h', width),
        (DS + 0x1f4020 + tile * 2, '<h', height),
        (DS + 0x286ad0, '<i', camera_x), (DS + 0x286ad4, '<i', camera_y),
        (DS + 0x286ac8, '<i', ray[0]), (DS + 0x286af8, '<i', ray[1]),
        (SINE + (angle & 2047) * 2, '<h', sine_values[0]),
        (SINE + ((angle - 512) & 2047) * 2, '<h', sine_values[1]),
    ):
        cpu.mem_write(address, pack(fmt, item))

    def stop(emu, address, size, data):
        emu.emu_stop()

    for address in ((PROJECTED, REJECT) if project else (WALL,)) + (FLOOR,):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=240)

    if orientation == 16:
        center = signed((-offset if flags & 4 else offset) + (width >> 1), 32)
        if flags & 8:
            pack_into('<I', frame, 0xb0, -offsets_y & MASK)
        x_basis, y_basis = (value * repeat for value in sine_values)
        first_x = signed(x - camera_x - ((x_basis * center) >> 16), 32)
        first_y = signed(y - camera_y - ((y_basis * center) >> 16), 32)
        last_x = signed(first_x + ((x_basis * width) >> 16), 32)
        last_y = signed(first_y + ((y_basis * width) >> 16), 32)
        for at, value in ((0x50, last_y), (0x54, last_x), (0x58, first_y), (0x5c, first_x),
                          (0x60, width), (0x9c, height)):
            pack_into('<i', frame, at, value)
        if project:
            def depth(x, y):
                return signed((x * ray[0] + y * ray[1]) >> 6, 32)

            def side(x, y):
                return signed((y * ray[0] + signed(-x, 32) * ray[1]) >> 6, 32)

            left_depth, right_depth = depth(first_x, first_y), depth(last_x, last_y)
            pack_into('<i', frame, 0x24, right_depth)
            pack_into('<i', frame, 0x2c, left_depth)
            pack_into('<i', frame, 0x3c, center)
            if left_depth <= 0 and right_depth <= 0:
                stop = REJECT
                eax, ecx = right_depth, left_depth
            else:
                stop = PROJECTED
                eax, ecx = side(last_x, last_y), side(first_x, first_y)
                pack_into('<i', frame, 0x30, ecx)
            handoff = (
                (UC_X86_REG_EIP, stop), (UC_X86_REG_EAX, eax),
                (UC_X86_REG_ECX, ecx), (UC_X86_REG_EBP, center),
            )
        else:
            handoff = (
                (UC_X86_REG_EIP, WALL), (UC_X86_REG_EAX, first_x), (UC_X86_REG_EBX, ray[0]),
                (UC_X86_REG_ECX, y_basis), (UC_X86_REG_EDX, last_y), (UC_X86_REG_ESI, first_y),
                (UC_X86_REG_EDI, ray[1]), (UC_X86_REG_EBP, center),
            )
    else:
        handoff = ((UC_X86_REG_EIP, FLOOR), (UC_X86_REG_EAX, orientation), (UC_X86_REG_EBP, offset))
    for reg, value in (*handoff, (UC_X86_REG_ESP, STACK)):
        if cpu.reg_read(reg) != value & MASK:
            raise AssertionError(f'Wrong wall-sprite handoff in register {reg}')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong wall-sprite endpoint or overwritten frame guard')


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
        (16, 0, 0, 0, 0, 8, 32, 1024, 116, 0, 19, 103, -23, (0, 16384), (0, 1)),
        (16, 4, 123, 23, 19, 65, 9, 4000, 30, 1025, 64, -412, 911, (-16384, 100), (3, -8)),
        (16, 8, 15, -30, 15, 80, -1, -137, 80999, -234, 200, 7777, -72477, (181, -32768), (1938, -22)),
        (16, 12, 0xcd550323, -23, -2147483648, -15, 902, -2147483648, 2147483647, -32768,
         255, 2147483647, -2147483648, (32767, -32768), (2147483647, -2147483648)),
        (16, 12, 0xee8f0001, -2147483648, 2147483647, 32767, 32767, 310, -300, 32767,
         255, -700, 120, (1648, -701), (4290, -15101)),
        (16, 0x80000004, 404, 2097151, 73, 27, 915, 188900, -883000, 2048,
         1, -8933, 17, (28001, 9154), (-1787, 6517)),
        (16, 8, 1023, 10, -21, 123, 58, 38, 98, 2047, 0, 81, 91, (1327, -781), (1, 2)),
        (32, 12, 0, 2314, -10, 0, 0, 1, 1, 0, 1, 0, 0, (0, 1), (0, 1)),
        (48, 0, 0, 89, 12, 30, 23, 1, 1, 0, 1, 0, 0, (0, 1), (0, 1)),
        (16, 0, 0, 0, 0, 9, 9, -8192, -8224, 0, 0, 0, 0, (0, 1), (64, 64)),
    )
    for case in cases:
        check(memory, *case)
        check(memory, *case, project=True)
    mutations = (
        (0x4e142, 0, cases[1]),
        (0x4e14f, 0, cases[2]),
        (0x4e168, 0xb7, cases[3]),
        (0x4e1da, 15, cases[1]),
    )
    for address, value, witness in mutations:
        altered = bytearray(memory)
        if altered[address] == value:
            raise AssertionError('Unchanged mutation')
        altered[address] = value
        try:
            check(bytes(altered), *witness)
        except AssertionError:
            continue
        raise AssertionError(f'Fixture did not detect mutation at {address:#x}')
    altered = bytearray(memory)
    assert altered[0x4e278] == 0x7f
    altered[0x4e278] = 0xeb
    try:
        check(bytes(altered), *cases[-1], project=True)
    except AssertionError:
        pass
    else:
        raise AssertionError('Fixture did not detect a bypassed behind-camera rejection')
    report = json.dumps({'status': 'PASS', 'cases': 2 * len(cases), 'mutations': len(mutations) + 1})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
