"""Check the sprite renderer's sector-plane and visible-column clipping."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EFLAGS, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256

UPPER_WINDOW, LOWER_WINDOW = DS + 0x1f13a0, DS + 0x1f8020
UPPER_WALL, LOWER_WALL = DS + 0x19aa60, DS + 0x1a63e0
SECTOR_START, SECTOR_CONTINUE, SECTOR_REJECT = 0x4da81, 0x4db36, 0x50266
COLUMN_START, COLUMN_CONTINUE = 0x4dc13, 0x4dc17
TEXTURE_BEGIN, TEXTURE_END = 0x4db36, 0x4dc13
CLIP_COUNT_BEGIN, CLIP_COUNT_END = 0x4dc17, 0x4de18
DIVIDE_LEFT, DIVIDE_RIGHT = 0x4db59, 0x4db83
WINDOW_TOP, CLIP_COUNT = DS + 0x286b94, DS + 0x140b1


def check_sector(memory, flags, planes, camera, horizon, scale, sprite_top, sprite_bottom):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sector = DS + 0x26fde0
    frame = bytearray(range(0xc8))
    for offset, value in ((0x50, sprite_bottom), (0x58, sprite_top), (0xa0, sector)):
        pack_into('<I', frame, offset, value & MASK)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(sector + 4, pack('<iiHH', *planes, *flags))
    cpu.mem_write(DS + 0x286ad8, pack('<i', camera))
    cpu.mem_write(DS + 0x286ae4, pack('<i', horizon))
    for register, value in (
        (UC_X86_REG_EAX, 0x5c5c8484), (UC_X86_REG_ECX, 0xabab9595),
        (UC_X86_REG_ESI, scale), (UC_X86_REG_ESP, STACK),
    ):
        cpu.reg_write(register, value & MASK)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for address in (SECTOR_CONTINUE, SECTOR_REJECT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(SECTOR_START, 0, count=100)

    def project(z, bias):
        fixed = (signed(z - camera, 32) * scale) >> 24
        return signed(fixed + horizon + bias, 32)

    ceiling = 0 if flags[0] & 3 else project(planes[0], -1)
    floor = 0x7fffffff if flags[1] & 3 else project(planes[1], 1)
    top = max(-32768, ceiling, sprite_top >> 8)
    bottom = min(32767, floor, sprite_bottom >> 8)

    expected = (SECTOR_CONTINUE if top < bottom else SECTOR_REJECT, top, bottom, STACK)
    observed = tuple(cpu.reg_read(register) for register in (
        UC_X86_REG_EIP, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_ESP,
    ))
    if observed != tuple(value & MASK for value in expected):
        raise AssertionError(f'Wrong sector clipping results {observed!r}, expected {expected!r}')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Sector clipping modified the frame')


def check_columns(memory, first, last, view_x, current_view_y, saved_view_y, top, bottom):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(DS + 0x286b9c, pack('<i', view_x))
    cpu.mem_write(DS + 0x286b94, pack('<i', current_view_y))
    upper = tuple((i * 2471) % 65536 - 32768 for i in range(32))
    lower = tuple((i * 12319 + 62663) % 65536 - 32768 for i in range(32))
    cpu.mem_write(UPPER_WINDOW, pack('<32h', *upper))
    cpu.mem_write(LOWER_WINDOW, pack('<32h', *lower))
    expected_upper, expected_lower = bytearray(range(0x42)), bytearray(range(0x42, 0x84))
    cpu.mem_write(UPPER_WALL - 2, bytes(expected_upper))
    cpu.mem_write(LOWER_WALL - 2, bytes(expected_lower))
    live = (
        (UC_X86_REG_EBP, first), (UC_X86_REG_EDI, last),
        (UC_X86_REG_ECX, (0x9191 << 16) | (top & 0xffff)),
        (UC_X86_REG_ESI, (0xd0d0 << 16) | (bottom & 0xffff)),
        (UC_X86_REG_EBX, saved_view_y), (UC_X86_REG_ESP, STACK),
    )
    for register, value in ((UC_X86_REG_EAX, 0x33445566), (UC_X86_REG_EDX, 0x55667788), *live):
        cpu.reg_write(register, value & MASK)
    stack_guard = bytes(range(0xc8))
    cpu.mem_write(STACK, stack_guard)

    def stop(emu, addr, size, data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=COLUMN_CONTINUE, end=COLUMN_CONTINUE)
    cpu.emu_start(COLUMN_START, 0, count=1500)
    for column in range(first, last + 1):
        top_edge = signed(upper[view_x + column] - current_view_y, 32)
        bottom_edge = signed(lower[view_x + column] - saved_view_y, 32)
        pack_into('<h', expected_upper, column * 2 + 2, signed(max(top, top_edge), 16))
        pack_into('<h', expected_lower, column * 2 + 2, signed(min(bottom, bottom_edge), 16))
    if cpu.mem_read(UPPER_WALL - 2, len(expected_upper)) != expected_upper:
        raise AssertionError('Wrong clipped upper columns or upper guard')
    if cpu.mem_read(LOWER_WALL - 2, len(expected_lower)) != expected_lower:
        raise AssertionError('Wrong clipped lower columns or lower guard')
    if cpu.mem_read(STACK, len(stack_guard)) != stack_guard:
        raise AssertionError('Unexpected frame writes')
    for register, expect in (*live[1:], (UC_X86_REG_EIP, COLUMN_CONTINUE),
                             (UC_X86_REG_EBP, max(first, last + 1))):
        if cpu.reg_read(register) != expect & MASK:
            raise AssertionError(f'Wrong live register {register}: {cpu.reg_read(register):#x}')


def texture_emulator(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    return cpu


def run_to_continuation(cpu, start, end):
    def at_end(emu, addr, size, data):
        emu.emu_stop()
    cpu.hook_add(UC_HOOK_CODE, at_end, begin=end, end=end)
    cpu.emu_start(start, 0, count=150)
    if cpu.reg_read(UC_X86_REG_EIP) != end:
        raise AssertionError('Missing original continuation')


def check_texture(memory, first, last, left, right, tile_width, width, flags, window_top):
    cpu = texture_emulator(memory)
    frame = bytearray(range(0xac))
    for offset, value in ((0x48, last), (0x4c, first), (0x54, right), (0x5c, left),
                          (0x60, tile_width), (0x64, flags), (0xa8, width)):
        pack_into('<I', frame, offset, value & MASK)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(WINDOW_TOP, pack('<i', window_top))
    live = ((UC_X86_REG_ECX, 0x7181ac90), (UC_X86_REG_ESI, 0x31a1d7ff), (UC_X86_REG_ESP, STACK))
    for register, value in (*live, (UC_X86_REG_EDX, 0xa5a5003c)):
        cpu.reg_write(register, value)

    observed_divides = []

    def capture_divide(emu, addr, size, data):
        observed_divides.append((addr, *(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX))))

    for addr in (DIVIDE_LEFT, DIVIDE_RIGHT):
        cpu.hook_add(UC_HOOK_CODE, capture_divide, begin=addr, end=addr)
    run_to_continuation(cpu, TEXTURE_BEGIN, TEXTURE_END)

    mirrored = bool(flags & 4)
    if observed_divides != [(DIVIDE_RIGHT if mirrored else DIVIDE_LEFT,
                             (tile_width << 24) & MASK, (tile_width >> 8) & MASK, width & MASK)]:
        raise AssertionError(f'Wrong wide signed divide inputs: {observed_divides!r}')
    step = (abs(tile_width) << 24) // abs(width)
    if (tile_width < 0) != (width < 0):
        step = -step
    if mirrored:
        step = signed(-step, 32)
    delta = signed((first << 8) - (right if mirrored else left), 32)
    product = delta * step
    pack_into('<I', frame, 0x84, (product >> 8) & MASK)
    pack_into('<I', frame, 0x8c, step & MASK)
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong texture start, step, or frame guard')
    for register, value in (
        *live, (UC_X86_REG_EAX, flags & 8), (UC_X86_REG_EBX, window_top),
        (UC_X86_REG_EDX, product >> 32), (UC_X86_REG_EBP, first), (UC_X86_REG_EDI, last),
    ):
        if cpu.reg_read(register) != value & MASK:
            raise AssertionError(f'Wrong clip-loop handoff in register {register}')
    if bool(cpu.reg_read(UC_X86_REG_EFLAGS) & (1 << 6)) != (flags & 8 == 0):
        raise AssertionError('Wrong texture transparency zero flag')


def check_clipping_count(memory, count):
    cpu = texture_emulator(memory)
    frame = bytearray(range(0xac))
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(CLIP_COUNT, pack('<i', count))
    run_to_continuation(cpu, CLIP_COUNT_BEGIN, CLIP_COUNT_END)
    pack_into('<I', frame, 0x3c, (count - 1) & MASK)
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong first clipping index or frame guard')
    if cpu.reg_read(UC_X86_REG_EAX) != (count - 1) & MASK:
        raise AssertionError('Wrong first clipping index in EAX')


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
        ((0, 0), (-160, 160), 0, 100, 1 << 24, -512, 512),
        ((0, 0), (-160, 160), 0, 100, 1 << 24, -512, 256000),
        ((0, 0), (100, 110), 0, 0, 1 << 24, 0, 51200),
        ((0, 0), (100, 110), 0, 0, 1 << 24, 0, 256),
        ((0, 0), (-20000000, 20000000), 50, 100, 1 << 24, -0x1000000, 0x1000000),
        ((0x8104, 0xa001), (-4096, 4096), 32, -1, 1 << 24, -33000, 240000),
        ((0x8002, 0xf004), (120000, 4096), 32, 40, 1 << 24, -33000, 240000),
        ((1, 2), (120000, 4096), 32, 40, 1 << 24, -33000, 240000),
        ((0, 0), (-2147483648, -2147483640), 2147483647, 1, 1 << 24, -1024, 1024),
        ((0, 0), (-200, 200), 100, 30, -(1 << 22), -768, 102400),
        ((2, 3), (0, 0), 0, 1, 0, -256, -1),
        ((0, 0), (-120, 120), 0, 0, 1 << 24, 0, 255),
        ((1, 2), (-100, 100), 0, 0, 1 << 24, 0, 0x10000),
    )
    for case in cases:
        check_sector(memory, *case)
    mutations = (
        (0x4da8f, 1, 6, 'ceiling mode mask'),
        (0x4daca, 1, 12, 'floor mode mask'),
        (0x4dab7, 0, 2, 'ceiling projection bias'),
        (0x4daf2, 0, 1, 'floor projection bias'),
        (0x4db1d, 1, 4, 'signed lower row clamp'),
        (0x4db2a, 0xfe, 4, 'signed upper row clamp'),
    )
    for address, value, witness, name in mutations:
        altered = bytearray(memory)
        if altered[address] == value:
            raise AssertionError(f'{name} mutation left the instruction unchanged')
        altered[address] = value
        try:
            check_sector(bytes(altered), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture did not detect {name} mutation')
    column_cases = (
        (0, 0, 0, 0, 0, 0, 0),
        (4, 3, 1, 10, 30, -10, 52),
        (0, 31, 0, 2, 7, -4096, 9872),
        (2, 24, 4, 812, -711, 32767, -32768),
        (2, 24, 4, -811, 722, -32768, 32767),
        (1, 3, -1, 2147483647, -2147483648, -5, 6),
        (7, 17, 3, -2147483648, 2147483647, 5, -6),
        (31, 31, 0, 65535, -65536, 0, -1),
    )
    for case in column_cases:
        check_columns(memory, *case)
    texture_cases = (
        (0, 0, 0, 2048, 256, 2048, 0, 0),
        (2, 8, 50, 4100, 33, 4050, 4, 23),
        (0, 20, -1300, 7000, 51, 8300, 8, -43),
        (3, 16, 99, 4195, 1024, 4096, 12, 210),
        (15, 4, 4096, -5000, 13, -22, 0x84000004, 800),
        (52, 53, 13, 12000000, -9120, 131072, 0x80000008, -344),
        (3072, 3073, -2147483648, 2147483647, 65537, 70000, 0xfffffff7, 87),
        (641, 640, 400, 495, 0, 95, 0x4, 0),
        (0, 19, -128, 900310123, 32767, -262144, 0x738102cf, 1),
    )
    for case in texture_cases:
        check_texture(memory, *case)
    counts = (0, 1, 500, -2147483648, 2147483647)
    for count in counts:
        check_clipping_count(memory, count)
    result = json.dumps({
        'status': 'PASS',
        'cases': len(cases) + len(column_cases) + len(texture_cases) + len(counts),
        'sector': len(cases),
        'columns': len(column_cases),
        'texture': len(texture_cases),
        'clipping_count': len(counts),
        'mutations': len(mutations),
    })
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
