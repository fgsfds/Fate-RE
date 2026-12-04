"""Verify the sprite renderer's entry frame, material, and projected bounds."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256

STACK = 0x3ff000
MASK = 0xffffffff
ANIMATE, NORMAL, REVERSE = 0x50758, 0x743d0, 0x74450


def check_sprite_entry(memory, index, screen, depth):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for base, value in ((0x19c6e0, screen), (0x19d6e0, depth)):
        cpu.mem_write(DS + base + index * 4, struct.pack('<i', value))
    poison = ((UC_X86_REG_EBX, 0x33445566), (UC_X86_REG_ECX, 0x55667788),
              (UC_X86_REG_EDX, 0x99887766), (UC_X86_REG_ESI, 0xfedcba98),
              (UC_X86_REG_EDI, 0xabcdeff0), (UC_X86_REG_EBP, 0xabcdef11))
    for reg, value in (*poison, (UC_X86_REG_EAX, index), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value)
    frame = STACK - 0xe0
    guard = bytes(range(0xc8))
    cpu.mem_write(frame, guard)
    stop = 0x4d6fa
    cpu.emu_start(0x4d6ca, stop, count=50)
    pointer = DS + 0x2710a0 + 44 * index
    expected = guard[:0x68] + struct.pack('<iI', depth, pointer) + guard[0x70:]
    actual = cpu.mem_read(frame, 0xc8)
    if actual != expected:
        raise AssertionError('Sprite frame did not retain the two projected input fields')
    regs = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX,
        UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP))
    if regs != (stop, frame, depth & 0xffffffff, index, screen & 0xffffffff,
                0x55667788, 0xfedcba98, 0xabcdeff0, 0xabcdef11):
        raise AssertionError(f'Wrong sprite entry live registers: {regs!r}')
    saved = struct.unpack('<6I', cpu.mem_read(frame + 0xc8, 24))
    if saved != tuple(value for _, value in reversed(poison)):
        raise AssertionError('Original sprite save order or values changed')


def check_sprite_material(memory, tile, owner, flags, animation, step, size, repeats):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sprite = DS + 0x2710a0 + 4 * 44
    sector, palette, shade, screen = 17, 211, -128, -29
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EDX, screen & 0xffffffff)

    def put(address, fmt, value):
        cpu.mem_write(address, struct.pack(fmt, value))

    def get(address, fmt):
        return struct.unpack(fmt, cpu.mem_read(address, struct.calcsize(fmt)))[0]

    guard = bytes(range(0xc8))
    cpu.mem_write(STACK, guard)
    put(STACK + 0x6c, '<I', sprite)
    for offset, fmt, value in (
        (0xc, '<h', flags), (0xe, '<h', tile), (0x10, '<b', shade), (0x11, '<B', palette),
        (0x14, '<B', repeats[0]), (0x15, '<B', repeats[1]), (0x18, '<h', sector), (0x1e, '<h', owner),
    ):
        put(sprite + offset, fmt, value)
    put(DS + 0x1ed3a0 + 4 * tile, '<B', animation)
    raw_tile = ((sprite & 0xffff0000) | (tile & 0xffff)) + (step if animation & 0xc0 else 0)
    selected = raw_tile & 0xffff
    selected = selected - 0x10000 if selected >= 0x8000 else selected
    for table, value in zip((0x1f2020, 0x1f4020), size):
        put(DS + table + 2 * selected, '<h', value)
    # Invalid sprites must leave both renderer globals untouched.
    put(DS + 0x286adc, '<i', -77)
    put(DS + 0x286a88, '<i', -77)

    calls = []

    def stub(emu, address, size, data):
        if emu.reg_read(UC_X86_REG_ESP) != STACK - 4:
            raise AssertionError('Sprite material call used the wrong stack')
        if address == ANIMATE:
            args = (emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX))
            if args != (tile, owner + 32768):
                raise AssertionError(f'Unexpected sprite animation arguments {args!r}')
            emu.reg_write(UC_X86_REG_EAX, step & 0xffffffff)
        calls.append(address)

    def stop_at_exit(emu, address, size, data):
        emu.emu_stop()

    for address in (ANIMATE, NORMAL, REVERSE):
        cpu.mem_write(address, bytes((0xc3,)))
        cpu.hook_add(UC_HOOK_CODE, stub, begin=address, end=address)
    for address in (0x4d7f9, 0x50266):
        cpu.hook_add(UC_HOOK_CODE, stop_at_exit, begin=address, end=address)
    cpu.emu_start(0x4d6fa, 0, count=150)

    accepted = min(size) > 0 and owner >= 0 and all(repeats)
    stop = 0x4d7f9 if accepted else 0x50266
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, STACK):
        raise AssertionError('Wrong sprite material continuation or frame')
    expected_calls = [ANIMATE] if animation & 0xc0 else []
    if accepted and flags & 2:
        expected_calls.append(REVERSE if flags & 0x200 else NORMAL)
    if calls != expected_calls:
        raise AssertionError(f'Wrong sprite material call order {calls!r}')
    frame = bytearray(guard)
    for offset, fmt, value in (
        (0x6c, '<I', sprite), (0xa4, '<i', screen), (0xbc, '<I', raw_tile & 0xffffffff),
        (0xc0, '<I', (sprite & 0xffff0000) | (owner & 0xffff)),
    ):
        struct.pack_into(fmt, frame, offset, value)
    if accepted:
        struct.pack_into('<i', frame, 0x64, flags)
        struct.pack_into('<i', frame, 0x98, sector)
        struct.pack_into('<I', frame, 0xa0, DS + 0x27c3a0 + 40 * sector)
    if cpu.mem_read(STACK, 0xc8) != frame:
        raise AssertionError('Sprite material changed the wrong frame bytes')
    actual_color = get(DS + 0x286adc, '<i'), get(DS + 0x286a88, '<i')
    if actual_color != ((palette, shade) if accepted else (-77, -77)):
        raise AssertionError('Sprite material published the wrong palette or shade')


def signed(value, bits):
    return ((value + (1 << (bits - 1))) % (1 << bits)) - (1 << (bits - 1))


def check_sprite_projection(memory, flags, depth, animation, offsets, repeats, tile_size, base, aspect):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)

    def put(address, fmt, *values):
        cpu.mem_write(address, struct.pack(fmt, *values))

    tile, sprite, screen_x = 93, DS + 0x2710a0 + 4 * 44, 173
    frame = bytearray(range(0xc8))
    for offset, fmt, value in ((0x64, '<I', flags), (0x68, '<i', depth), (0x6c, '<I', sprite),
                               (0xa4, '<i', screen_x), (0xbc, '<I', 0xabcd0000 | tile)):
        struct.pack_into(fmt, frame, offset, value)
    cpu.mem_write(STACK, bytes(frame))
    put(sprite + 0x14, '<BBbb', *repeats, *offsets)
    put(DS + 0x1ed3a0 + 4 * tile, '<I', animation)
    put(DS + 0x1f2020 + 2 * tile, '<h', tile_size[0])
    put(DS + 0x1f4020 + 2 * tile, '<h', tile_size[1])
    put(DS + 0x286b00, '<i', base)
    put(DS + 0x286bac, '<i', aspect)

    def stop_at_exit(emu, address, size, data):
        emu.emu_stop()

    projection_registers = []
    guard_steps = []

    def observe_projection(emu, address, size, data):
        if address == 0x4d8fc:
            projection_registers.extend(emu.reg_read(reg) for reg in (
                UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_ESI))
        else:
            guard_steps.append(address)

    for address in (0x4d8fc, 0x4d916, 0x4d929):
        cpu.hook_add(UC_HOOK_CODE, observe_projection, begin=address, end=address)
    for address in (0x4d971, 0x4e133, 0x50266):
        cpu.hook_add(UC_HOOK_CODE, stop_at_exit, begin=address, end=address)
    cpu.emu_start(0x4d7f9, 0, count=160)
    x = signed(animation >> 8, 8) + offsets[0]
    y = signed(animation >> 16, 8) + offsets[1]
    struct.pack_into('<i', frame, 0xb0, y)

    if flags & 0x30 in (0x10, 0x20):
        stop = 0x4e133
    elif depth <= 1024:
        stop = 0x50266
    else:
        quotient = (abs(base) << 19) // depth
        if base < 0:
            quotient = -quotient
        x_scale = signed(repeats[0] * aspect, 32)
        width = (quotient * signed(x_scale * tile_size[0], 32)) >> 30
        height = (quotient * signed(repeats[1] * tile_size[1], 32)) >> 14
        for offset, fmt, value in (
            (0x60, '<i', tile_size[0]), (0x9c, '<i', tile_size[1]),
            (0x88, '<I', width & MASK), (0xa8, '<I', width & MASK), (0x94, '<I', height & MASK),
        ):
            struct.pack_into(fmt, frame, offset, value)
        if projection_registers != [height & MASK, height & MASK, x_scale & MASK, quotient & MASK]:
            raise AssertionError(f'Wrong sprite projection registers: {projection_registers!r}')
        width_failed = signed(width, 32) <= tile_size[0] >> 11
        height_failed = signed(height, 32) >> 1 <= tile_size[1]
        expected_steps = [] if width_failed else [0x4d916]
        if not width_failed and not height_failed:
            expected_steps.append(0x4d929)
        if guard_steps != expected_steps:
            raise AssertionError(f'Wrong sprite bounds check order: {guard_steps!r}')
        if width_failed or height_failed:
            stop = 0x50266
        else:
            stop = 0x4d971
            left = screen_x - (signed(width, 32) >> 1)
            if tile_size[0] & 1:
                left += (quotient * x_scale) >> 31
            delta = (quotient * signed(x_scale * x, 32)) >> 30
            left += delta if flags & 4 else -delta
            struct.pack_into('<I', frame, 0x5c, left & MASK)

    if cpu.mem_read(STACK, 0xc8) != frame:
        raise AssertionError('Wrong sprite projection frame fields or overwritten guards')
    regs = tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBP))
    if regs != (stop, STACK, x & MASK):
        raise AssertionError(f'Wrong orientation/depth exit or X offset: {regs!r}')


def check_sprite_vertical(memory, flags, quotient, z, camera, horizon, repeat, y_offset,
                          height, tile_height, left, width, viewport):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_ESI, quotient & MASK)
    cpu.reg_write(UC_X86_REG_EBX, 0x37373737)
    sprite = DS + 0x2710a0 + 5 * 44
    frame = bytearray(range(0xc8))
    for offset, fmt, value in (
        (0x5c, '<i', left), (0x64, '<I', flags), (0x6c, '<I', sprite),
        (0x94, '<i', height), (0x9c, '<i', tile_height),
        (0xa8, '<i', width), (0xb0, '<i', y_offset),
    ):
        struct.pack_into(fmt, frame, offset, value)
    cpu.mem_write(STACK, bytes(frame))
    for address, fmt, value in (
        (sprite + 8, '<i', z), (sprite + 0x15, '<B', repeat),
        (DS + 0x286ad8, '<i', camera), (DS + 0x286ae4, '<i', horizon), (DS + 0x140b5, '<i', viewport),
    ):
        cpu.mem_write(address, struct.pack(fmt, value))

    def stop_at_exit(emu, address, size, data):
        emu.emu_stop()

    for address in (0x4da7f, 0x50266):
        cpu.hook_add(UC_HOOK_CODE, stop_at_exit, begin=address, end=address)
    cpu.emu_start(0x4d971, 0, count=160)

    z_projected = (signed(z - camera, 32) * quotient) >> 16
    y_projected = (signed(repeat * y_offset, 32) * quotient) >> 14
    top = signed(z_projected - y_projected + (horizon << 8) - height, 32)
    if flags & 128:
        top = signed(top + (height >> 1), 32)
        if tile_height & 1:
            top = signed(top + ((repeat * quotient) >> 15), 32)
    bottom = signed(top + height - 1, 32)
    right = signed(left + width - 1, 32)
    for offset, value in ((0x50, bottom), (0x54, right), (0x58, top)):
        struct.pack_into('<i', frame, offset, value)
    stop = 0x50266
    if (top | 255) < (bottom | 255):
        first = max(0, (left >> 8) + 1)
        last = min(viewport - 1, right >> 8)
        struct.pack_into('<ii', frame, 0x48, last, first)
        if first <= last:
            stop = 0x4da7f
            args = tuple(cpu.reg_read(reg) for reg in (
                UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX))
            if args != (0, height & MASK, tile_height & MASK):
                raise AssertionError(f'Wrong signed height divide input registers: {args!r}')
    if cpu.mem_read(STACK, 0xc8) != frame:
        raise AssertionError('Wrong projected endpoints, viewport clamps, or guarded frame bytes')
    regs = tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_ESI))
    if regs != (stop, STACK, quotient & MASK):
        raise AssertionError(f'Wrong vertical projection continuation: {regs!r}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((0, 0, 0), (4, -10, 1024), (31, 17, 2147483647), (1023, -2147483648, -45))
    for case in cases:
        check_sprite_entry(memory, *case)
    material_cases = (
        (7, 3, 0, 0, 0, (8, 8), (4, 5)),
        (4094, 2, 2, 0x80, 1, (19, 21), (255, 1)),
        (199, 3, 0x202, 0x40, -1, (32, 37), (5, 18)),
        (17, 1, 0x200, 0, 1, (5, 7), (4, 8)),
        (5, 1, 0, 0, 0, (0, 7), (1, 1)),
        (5, 1, 0, 0, 0, (7, -1), (1, 1)),
        (5, -1, 2, 0, 0, (7, 7), (1, 1)),
        (5, 1, 2, 0, 0, (7, 7), (0, 1)),
        (5, 1, 2, 0, 0, (7, 7), (1, 0)),
        (16, -32768, 0x202, 0xc0, -2, (7, 7), (4, 5)),
    )
    for case in material_cases:
        check_sprite_material(memory, *case)
    projection_cases = (
        (0, 2048, 0x73807f01, (127, -128), (24, 35), (97, 51), 65536, 192),
        (0x30, 65536, 0xff7f8013, (-128, 127), (234, 255), (655, 179), -16400, 760),
        (0x10, 2048, 0x0140ff80, (18, -31), (0, 0), (0, 0), 0, 0),
        (0x20, 1025, 0x00221740, (23, 26), (0, 0), (0, 0), 0, 0),
        (0, 1024, 0x80341200, (-9, 63), (1, 1), (32, 16), 10, 80),
        (0, -1, 0xffffffff, (-127, -128), (1, 1), (1, 1), 1, 1),
        (0x2030, 1025, 0x00108000, (4, -8), (255, 3), (4096, 2048), 1024, -300),
        (0x34, 1025, 0x00108000, (4, -8), (255, 15), (4095, 2048), 8000, 300),
        (0, 1025, 0xf812ab01, (5, -3), (64, 1), (128, 21), 1, 65536),
    )
    for case in projection_cases:
        check_sprite_projection(memory, *case)
    vertical_cases = (
        (0, 512, 100, 0, 10, 1, 0, 512, 3, 256, 512, 320),
        (128, 65536, 2048, 1024, 20, 255, -127, 1024, 13, -700, 3000, 7),
        (128, -123456, -51, 47, -2, 41, 177, 4096, 64, 1793, 768, 20),
        (0, 512, 0, 0, 10, 1, 0, 1, 3, 256, 512, 320),
        (0, 1024, 0, 0, 10, 129, 55, 1024, 4, 2560, 512, 7),
        (0, 512, 0, 0, 10, 1, 0, 512, 3, -4096, 512, 9),
        (0, 262144, -2147483648, 1, 514, 255, -256, 1024, 32, 0, 513, 2),
        (128, 16777216, 0, 0, 30, 15, 55, 2048, 17, 102, 671, 5),
    )
    for case in vertical_cases:
        check_sprite_vertical(memory, *case)
    result = json.dumps({
        'status': 'PASS',
        'cases': len(cases) + len(material_cases) + len(projection_cases) + len(vertical_cases),
        'entry': len(cases), 'material': len(material_cases),
        'projection': len(projection_cases), 'vertical': len(vertical_cases),
    })
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
