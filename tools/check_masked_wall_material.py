"""Check masked-wall material, frame, and raster handoffs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_ESI,
)

from check_start_hook import DS, image
from compare_exe import TARGET_SHA256

ENTRY, STOP, ANIMATE = 0x4d2cb, 0x4d36e, 0x50758
STACK, WALL, SECTOR = 0x3ff000, 0x3ff100, 0x3ff200
SCAN, WALL_ID = 4, 123
CASES = (
    (0, 0, 0, 0, 0),
    (4095, 0x80, -128, 255, 1),
    (4096, 0x80, 127, 35, 240),
    (-1, 0xc0, -17, 37, 255),
    (231, 0x40, -37, 76, 8),
    (317, 0x3f, 42, 121, 0),
)


def check(memory, tile, flags, shade, palette, visibility):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, SCAN)
    cpu.reg_write(UC_X86_REG_EDI, WALL)
    cpu.reg_write(UC_X86_REG_ESI, 0xa5a55a5a)
    cpu.mem_write(STACK + 12, struct.pack('<I', SECTOR))
    cpu.mem_write(SECTOR + 32, bytes((visibility,)))
    cpu.mem_write(WALL + 14, struct.pack('<hhhb5B', -32512, 4, tile, shade,
                                        palette, 10, 11, 190, 210))

    def put(offset, fmt, value):
        cpu.mem_write(DS + offset, struct.pack('<' + fmt, value))

    def get(offset, fmt):
        return struct.unpack('<' + fmt, cpu.mem_read(DS + offset, struct.calcsize('<' + fmt)))[0]

    actual_tile = tile if 0 <= tile < 4096 else 0
    put(0x1ed3a0 + 4 * actual_tile, 'I', flags)
    put(0x1c2160 + 2 * SCAN, 'h', WALL_ID)
    default_vis = -640 if shade < 0 else 512
    put(0x286a9c, 'i', default_vis)

    calls = []

    def animate(emu, address, size, data):
        calls.append(address)
        if (emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX)) != (
                actual_tile, WALL_ID + 16384):
            raise AssertionError('Wrong masked-wall animation arguments')
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = struct.unpack('<I', emu.mem_read(sp, 4))
        emu.reg_write(UC_X86_REG_EAX, 3)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, animate, begin=ANIMATE, end=ANIMATE)
    cpu.emu_start(ENTRY, STOP, count=120)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP),
            cpu.reg_read(UC_X86_REG_EBP), cpu.reg_read(UC_X86_REG_EDI)) != (
            STOP, STACK, SCAN, WALL):
        raise AssertionError('Wrong material continuation or live frame')
    expected_esi = 0xa5a55a5a if 0 <= tile < 4096 else 0
    if cpu.reg_read(UC_X86_REG_ESI) != expected_esi:
        raise AssertionError('Invalid-tile path did not preserve the expected ESI handoff')
    if calls != ([ANIMATE] if flags & 192 else []):
        raise AssertionError('Unexpected masked-wall animation calls')
    if flags & 192:
        actual_tile += 3
    expected_vis = default_vis if visibility == 0 else default_vis * ((visibility + 16) & 255) >> 4
    expected = ((0x286a84, 'i', -32512), (0x289144, 'h', actual_tile),
                (0x286abc, 'I', 190), (0x286ac0, 'I', 210), (0x286a88, 'i', shade),
                (0x286ab8, 'i', expected_vis), (0x286adc, 'I', palette))
    for offset, fmt, value in expected:
        if get(offset, fmt) != value:
            raise AssertionError(f'Masked-wall state differs at {offset:#x}')


def check_depth(memory, product, panning, scale, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, product)
    cpu.reg_write(UC_X86_REG_ESI, 0xababcdcd)
    cpu.reg_write(UC_X86_REG_EDI, 0xcafefeed)
    cpu.mem_write(DS + 0x286ac0, struct.pack('<I', panning))
    cpu.mem_write(DS + 0x286ab4, struct.pack('<I', scale))
    cpu.mem_write(DS + 0x286a85, bytes((flags,)))
    stop = 0x4d447
    cpu.emu_start(0x4d404, stop, count=40)
    if cpu.reg_read(UC_X86_REG_EIP) != stop or cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong masked-wall depth continuation or stack')
    depth = ((product << 8) + (panning << 24)) & 0xffffffff
    if flags & 1:
        depth = (-depth) & 0xffffffff
        scale = (-scale) & 0xffffffff
        expected_saves = (scale, depth)
    else:
        expected_saves = (0xababcdcd, 0xcafefeed)
    if (cpu.reg_read(UC_X86_REG_ESI), cpu.reg_read(UC_X86_REG_EDI)) != expected_saves:
        raise AssertionError('Wrong masked-wall live scale and depth registers')
    if (cpu.mem_read(DS + 0x286a8c, 4), cpu.mem_read(DS + 0x286ab4, 4)) != (
            struct.pack('<I', depth), struct.pack('<I', scale)):
        raise AssertionError('Wrong masked-wall depth or scale after vertical flip')


def check_picking(memory, state, x, y, accepted):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, SCAN)
    cpu.reg_write(UC_X86_REG_EBX, SCAN * 4)
    cpu.mem_write(STACK + 8, struct.pack('<I', 93))

    def put(offset, fmt, value):
        cpu.mem_write(DS + offset, struct.pack('<' + fmt, value))

    def word(offset):
        return struct.unpack('<h', cpu.mem_read(DS + offset, 2))[0]

    put(0x28912a, 'h', state)
    put(0x14187, 'i', x)
    put(0x2863cc, 'i', y)
    put(0x1c5160 + SCAN * 4, 'i', 10)
    put(0x1c3160 + SCAN * 4, 'i', 15)
    if 10 <= x <= 15:
        put(0x19aa60 + x * 2, 'h', -10)
        put(0x1a63e0 + x * 2, 'h', 20)
    put(0x1c2160 + SCAN * 2, 'h', WALL_ID)
    for offset in (0x289124, 0x289128, 0x289122):
        put(offset, 'h', -77)

    stop = 0x4d664
    cpu.emu_start(0x4d5f6, stop, count=54)
    registers = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBX, UC_X86_REG_EBP))
    if registers != (stop, STACK, SCAN * 4, SCAN):
        raise AssertionError('Wrong picking continuation or live frame')
    actual = tuple(word(offset) for offset in (0x289124, 0x289128, 0x289122, 0x28912a))
    expected = (93, WALL_ID, 4, 1) if accepted else (-77, -77, -77, state)
    if actual != expected:
        raise AssertionError(f'Wrong masked-wall picking result: {actual!r}')


def check_occlusion_merge(memory, upper, first, last, delta):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    profile = (300, -32768, 12, 200, 0, 32767, -12, 100)
    bounds = (-20, 80, -7, 0, 0, 6, -32768, 32767)
    cpu.mem_write(DS + 0x1a8960, struct.pack('<8h', *profile))
    dest = DS + (0x19aa60 if upper else 0x1a63e0)
    guard = b'\x3c\xc3'
    cpu.mem_write(dest - len(guard), guard + struct.pack('<8h', *bounds) + guard)
    for register, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, first),
                            (UC_X86_REG_ECX, delta & 0xffffffff), (UC_X86_REG_EDI, last),
                            (UC_X86_REG_EBP, SCAN), (UC_X86_REG_ESI, 0xabcdef01)):
        cpu.reg_write(register, value)
    entry, stop = (0x4d5a8, 0x4d5ac) if upper else (0x4d5dd, 0x4d5e1)
    cpu.emu_start(entry, stop, count=150)

    expected = list(bounds)
    combine = max if upper else min
    for x in range(first, last + 1):
        expected[x] = combine(expected[x], profile[delta + x])
    if cpu.mem_read(dest - len(guard), 20) != guard + struct.pack('<8h', *expected) + guard:
        raise AssertionError('Wrong signed occlusion merge or overwritten bounds guard')
    registers = tuple(cpu.reg_read(register) for register in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_ECX,
        UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESI))
    final_x = last + 1 if last >= first else first
    final_si = 0xabcd0000 | (profile[delta + last] & 0xffff) if last >= first else 0xabcdef01
    if registers != (stop, STACK, final_x, delta & 0xffffffff, last, SCAN, final_si):
        raise AssertionError('Wrong occlusion continuation or live frame')


def check_overlap(memory, left, right, other_left, other_right):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    slot, other = 2, 11
    for offset, value in ((0x1d5560 + slot * 4, other),
                          (0x1c5160 + SCAN * 4, left), (0x1c3160 + SCAN * 4, right),
                          (0x1c5160 + other * 4, other_left), (0x1c3160 + other * 4, other_right)):
        cpu.mem_write(DS + offset, struct.pack('<i', value))
    for register, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, slot),
                            (UC_X86_REG_EBX, SCAN * 4), (UC_X86_REG_EBP, SCAN),
                            (UC_X86_REG_EDI, 0xabcdeff0)):
        cpu.reg_write(register, value)

    def stop_before_next_phase(emu, address, size, data):
        emu.emu_stop()

    for address in (0x4d486, 0x4d5e1):
        cpu.hook_add(UC_HOOK_CODE, stop_before_next_phase, begin=address, end=address)
    cpu.emu_start(0x4d456, 0, count=60)
    stop = 0x4d5e1 if right < other_left or other_right < left else 0x4d486
    eax = slot if right < other_left else other_right & 0xffffffff
    registers = tuple(cpu.reg_read(register) for register in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
        UC_X86_REG_EDX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI))
    if registers != (stop, STACK, eax, SCAN * 4, other * 4,
                      right & 0xffffffff, SCAN, 0xabcdeff0, other):
        raise AssertionError(f'Wrong overlap branch or live registers: {registers!r}')


def check_intersection(memory, left, right, other_left, other_right):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    other = 11
    for offset, value in ((0x1c5160 + SCAN * 4, left), (0x1c3160 + SCAN * 4, right),
                          (0x1c5160 + other * 4, other_left), (0x1c3160 + other * 4, other_right)):
        cpu.mem_write(DS + offset, struct.pack('<i', value))
    for register, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, SCAN),
                            (UC_X86_REG_EBX, SCAN * 4), (UC_X86_REG_ECX, other * 4),
                            (UC_X86_REG_ESI, other)):
        cpu.reg_write(register, value)

    stop = 0x4d4c9
    cpu.emu_start(0x4d497, stop, count=30)
    registers = tuple(cpu.reg_read(register) for register in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_ECX,
        UC_X86_REG_EBX, UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EBP, UC_X86_REG_ESI))
    mask = 0xffffffff
    if registers != (stop, STACK, max(left, other_left) & mask, min(right, other_right) & mask,
                     other_right & mask, right & mask, SCAN * 4, SCAN, other):
        raise AssertionError(f'Wrong intersection endpoints or live registers: {registers!r}')


def check_clip_setup(memory, kind, left, right, scan_left, scan_right, other_left, origin):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    slot, other = 0x104, 11
    cpu.mem_write(STACK + 0x10, struct.pack('<I', slot))
    cpu.mem_write(DS + 0x1db5e0 + slot, bytes((kind,)))
    cpu.mem_write(DS + 0x1da560 + 2 * slot, struct.pack('<h', origin))
    for offset, value in ((0x1c5160 + 4 * SCAN, scan_left), (0x1c3160 + 4 * SCAN, scan_right),
                          (0x1c5160 + 4 * other, other_left)):
        cpu.mem_write(DS + offset, struct.pack('<i', value))
    for register, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, SCAN),
                            (UC_X86_REG_EAX, left & 0xffffffff), (UC_X86_REG_ECX, right & 0xffffffff),
                            (UC_X86_REG_EBX, 0x88776655), (UC_X86_REG_ESI, other),
                            (UC_X86_REG_EDI, 0x44332211)):
        cpu.reg_write(register, value)
    # Stop before the original fill, merge loop or next renderer phase.
    def stop_before_next_phase(emu, address, size, data):
        emu.emu_stop()

    for stop in (0x4d537, 0x4d5a8, 0x4d5dd, 0x4d5e1, 0x4d6c2):
        cpu.hook_add(UC_HOOK_CODE, stop_before_next_phase, begin=stop, end=stop)
    cpu.emu_start(0x4d4c9, 0, count=60)

    eax, ecx, edx, esi, edi = left, right, (slot & ~255) | kind, other, right
    if kind:
        esi, ecx = other * 4, slot * 2
        stop = 0x4d5e1
        if kind in (1, 2):
            ecx = origin - other_left
            stop = 0x4d5a8 if kind == 1 else 0x4d5dd
    elif left > right:
        stop = 0x4d5e1
    else:
        edx = SCAN * 4
        if (left, right) == (scan_left, scan_right):
            stop = 0x4d6c2
        else:
            stop = 0x4d537
            eax, ecx, edi = 0, 2 * (right - left + 1), DS + 0x1a63e0 + 2 * left
    registers = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EBX,
        UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI))
    expected = (stop, STACK, SCAN, 0x88776655, eax, ecx, edx, esi, edi)
    if registers != tuple(value & 0xffffffff for value in expected):
        raise AssertionError(f'Wrong clipping setup for kind {kind}: {registers!r}')


def check_portal_setup(memory, front_ceiling, front_floor, back_ceiling, back_floor):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    mask_slot, front_sector, back_sector, wall = 2, 7, 11, 13
    wall_address = DS + 0x2310a0 + wall * 32
    front_address = DS + 0x27c3a0 + front_sector * 40
    back_address = DS + 0x27c3a0 + back_sector * 40
    for address, value in ((DS + 0x19b6e0 + mask_slot * 2, SCAN),
                           (DS + 0x1dbde0 + SCAN * 2, front_sector),
                           (DS + 0x1c2160 + SCAN * 2, wall),
                           (wall_address + 12, back_sector)):
        cpu.mem_write(address, struct.pack('<h', value))
    cpu.mem_write(front_address + 4, struct.pack('<ii', front_ceiling, front_floor))
    cpu.mem_write(back_address + 4, struct.pack('<ii', back_ceiling, back_floor))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 0xbeef0000 | mask_slot)

    stop = 0x4d224
    cpu.emu_start(0x4d193, stop, count=70)
    frame = STACK - 44
    layout = struct.unpack('<iiII', cpu.mem_read(frame, 16))
    if layout != (max(front_ceiling, back_ceiling), min(front_floor, back_floor), front_sector, front_address):
        raise AssertionError(f'Wrong portal height or sector frame: {layout!r}')
    registers = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
        UC_X86_REG_EDX, UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI))
    if registers != (stop, frame, DS + 0x19aa60, front_sector, 0, SCAN, SCAN,
                     front_floor & 0xffffffff, wall_address):
        raise AssertionError(f'Wrong first wallmost handoff: {registers!r}')


def check_portal_clip(memory, upper, first, last):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    source = (300, -32768, 12, 200, 0, 32767, -12, 100)
    bounds = (-20, 80, -7, 0, 0, 6, -32768, 32767)
    sample, dest = (0x1a3e60, 0x19aa60) if upper else (0x19f360, 0x1a63e0)
    guard = bytes((0x3c, 0xc3))
    cpu.mem_write(DS + sample, struct.pack('<8h', *source))
    cpu.mem_write(DS + dest - 2, guard + struct.pack('<8h', *bounds) + guard)
    cpu.mem_write(DS + 0x1c5160 + SCAN * 4, struct.pack('<i', first))
    cpu.mem_write(DS + 0x1c3160 + SCAN * 4, struct.pack('<i', last))
    for reg, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, SCAN), (UC_X86_REG_EBX, 0xabcda987),
                       (UC_X86_REG_EDX, 0xdefa0000), (UC_X86_REG_ESI, 0x7777 if upper else SCAN * 4)):
        cpu.reg_write(reg, value)

    start, stop = (0x4d23b, 0x4d26c) if upper else (0x4d296, 0x4d2c2)
    cpu.emu_start(start, stop, count=160)
    expected = list(bounds)
    merge = max if upper else min
    for x in range(first, last + 1):
        expected[x] = merge(source[x], bounds[x])
    if cpu.mem_read(DS + dest - 2, 20) != guard + struct.pack('<8h', *expected) + guard:
        raise AssertionError('Wrong signed portal merge or overwritten bounds guard')
    if first <= last:
        eax, ebx, edx = last + 1, 0xabcd0000 | (source[last] & 0xffff), last * 2
    else:
        eax, ebx, edx = first, 0xabcda987, 0xdefa0000
    registers = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EAX, UC_X86_REG_EBX,
        UC_X86_REG_EDX, UC_X86_REG_ESI))
    if registers != (stop, STACK, SCAN, eax, ebx, edx, SCAN * 4):
        raise AssertionError(f'Wrong portal merge continuation or live registers: {registers!r}')


def check_raster_dispatch(memory, flags, high_flags, first, last):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(DS + 0x286a84, bytes((flags, high_flags)))
    cpu.mem_write(DS + 0x1c5160 + 4 * SCAN, struct.pack('<i', first))
    cpu.mem_write(DS + 0x1c3160 + 4 * SCAN, struct.pack('<i', last))
    cpu.reg_write(UC_X86_REG_EBP, SCAN)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 0xfffffff0)
    calls = []
    opaque, translucent, normal, reverse = 0x49190, 0x49dd1, 0x743d0, 0x74450

    def collect(emu, address, size, data):
        calls.append(address)
        if address not in (opaque, translucent):
            return
        regs = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX))
        if regs != (first & 0xffffffff, last & 0xffffffff):
            raise AssertionError(f'Wrong raster bounds: {regs!r}')
        if address == opaque:
            clip = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EBX, UC_X86_REG_ECX))
            texture = struct.unpack('<II', emu.mem_read(emu.reg_read(UC_X86_REG_ESP) + 4, 8))
            if (*clip, *texture) != (DS + 0x19aa60, DS + 0x1a63e0, DS + 0x1a18e0, DS + 0x199150):
                raise AssertionError(f'Wrong opaque raster arguments: {clip!r}, {texture!r}')

    # Stub the raster calls and retain the original stack conventions.
    cpu.mem_write(opaque, bytes((0xc2, 8, 0)))
    for address in (translucent, normal, reverse):
        cpu.mem_write(address, bytes((0xc3,)))
    for address in (opaque, translucent, normal, reverse):
        cpu.hook_add(UC_HOOK_CODE, collect, begin=address, end=address)
    stop = 0x4d6c2
    cpu.emu_start(0x4d664, stop, count=50)
    expected = [reverse if high_flags & 2 else normal, translucent] if flags & 0x80 else [opaque]
    if calls != expected:
        raise AssertionError(f'Wrong raster call sequence: {calls!r}')
    if tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBP)) != (stop, STACK, SCAN):
        raise AssertionError('Wrong raster continuation or frame')


def material_cpu(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    return cpu


def check_tile_scale(memory, exponent, height, repeat, flags, view, ceiling, floor):
    cpu = material_cpu(memory)
    mask = 0xffffffff
    tile, wall = 307, DS + 0x2310a0 + 3 * 32
    for address, fmt, value in (
        (DS + 0x289144, '<h', tile), (DS + 0x1e5fe0 + tile, '<B', (exponent << 4) | 5),
        (DS + 0x1f4020 + 2 * tile, '<h', height),
        (DS + 0x14031 + 4 * exponent, '<i', 1 << exponent),
        (DS + 0x286a84, '<B', flags), (DS + 0x286ad8, '<I', view & mask),
        (wall + 23, '<B', repeat), (STACK, '<I', ceiling & mask), (STACK + 4, '<I', floor & mask),
    ):
        cpu.mem_write(address, struct.pack(fmt, value))
    for reg, value in ((UC_X86_REG_ECX, 0xdead0123), (UC_X86_REG_EBX, 0x32101234),
                       (UC_X86_REG_EDX, 0x99887766), (UC_X86_REG_EDI, wall), (UC_X86_REG_ESI, 0x55667788)):
        cpu.reg_write(reg, value)
    stop = 0x4d404
    cpu.emu_start(0x4d36e, stop, count=66)
    inverted = 32 - exponent - (height != (1 << exponent))
    scale = (repeat << ((inverted - 19) & 31)) & mask
    actual_shift = struct.unpack('<h', cpu.mem_read(DS + 0x289146, 2))[0]
    actual_scale = struct.unpack('<I', cpu.mem_read(DS + 0x286ab4, 4))[0]
    if (actual_shift, actual_scale) != (inverted, scale):
        raise AssertionError(f'Wrong vertical scale: {actual_shift!r}, {actual_scale!r}')
    use_floor = bool(flags & 4)
    selected_height = floor if use_floor else ceiling
    expected = (stop, STACK, ((view - selected_height) * scale) & mask,
                (0x32101234 if use_floor else scale), ((inverted - 19) & 0xffffff00) | flags,
                ((height if use_floor else ceiling) & mask),
                (scale if use_floor else wall), ((floor & mask) if use_floor else 0x55667788))
    regs = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EBX,
        UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_ESI))
    if regs != expected:
        raise AssertionError(f'Wrong depth product or register handoff: {regs!r} != {expected!r}')


def check_visibility(memory, base, factor):
    cpu = material_cpu(memory)
    sector = DS + 0x27c3a0 + 2 * 40
    cpu.mem_write(STACK + 12, struct.pack('<I', sector))
    cpu.mem_write(sector + 32, bytes((factor,)))
    cpu.mem_write(DS + 0x286a9c, struct.pack('<i', base))
    cpu.reg_write(UC_X86_REG_EBX, 0x76543210)
    stop = 0x4d364
    cpu.emu_start(0x4d337, stop, count=30)
    coeff = (factor + 16) & 255
    expected = (base if factor == 0 else ((base * coeff) >> 4)) & 0xffffffff
    actual = struct.unpack('<I', cpu.mem_read(DS + 0x286ab8, 4))[0]
    if actual != expected or cpu.reg_read(UC_X86_REG_EIP) != stop or cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong masked-wall visibility or continuation')
    if cpu.reg_read(UC_X86_REG_EBX) != (coeff if factor else 0x76540010):
        raise AssertionError('Wrong visibility byte or coefficient register')


def check_portal_calls(memory, front, back, wall, first, last):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    mask_slot = 2
    wall_address = DS + 0x2310a0 + wall * 32
    for address, value in ((DS + 0x19b6e0 + mask_slot * 2, SCAN),
                           (DS + 0x1dbde0 + SCAN * 2, front),
                           (DS + 0x1c2160 + SCAN * 2, wall),
                           (wall_address + 12, back)):
        cpu.mem_write(address, struct.pack('<h', value))
    for sector, pair in zip((front, back), ((-500, 170), (-600, 130))):
        cpu.mem_write(DS + 0x27c3a0 + sector * 40 + 4, struct.pack('<ii', *pair))
    for table, value in ((0x1c5160, first), (0x1c3160, last)):
        cpu.mem_write(DS + table + SCAN * 4, struct.pack('<i', value))

    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 0xbeef0000 | mask_slot)

    samples = (7, -32768, -9, 5, 200, 300, 20, 1)
    bounds = (-6, 48, -18, 0, 0, -1, 330, 16)
    expected = [
        (DS + 0x19aa60, SCAN, front, 0), (DS + 0x1a3e60, SCAN, back, 0),
        (DS + 0x1a63e0, SCAN, front, 1), (DS + 0x19f360, SCAN, back, 1),
        (SCAN, wall_address),
    ]
    calls = []
    wallmost, prepwall = 0x5e824, 0x4751e
    cpu.mem_write(wallmost, bytes((0xc3,)))
    cpu.mem_write(prepwall, bytes((0xc3,)))

    def check_call(emu, address, size, data):
        eax, edx, ebx, ecx = (emu.reg_read(reg) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        args = (eax, edx, ebx, ecx) if address == wallmost else (eax, edx)
        if len(calls) >= len(expected) or args != expected[len(calls)]:
            raise AssertionError(f'Wrong portal call arguments: {args!r}')
        if emu.reg_read(UC_X86_REG_ESP) != STACK - 48:
            raise AssertionError('Portal call used the wrong stack frame')
        if address == wallmost:
            values = bounds if len(calls) % 2 == 0 else samples
            emu.mem_write(eax, struct.pack('<8h', *values))
        calls.append(address)

    for address in (wallmost, prepwall):
        cpu.hook_add(UC_HOOK_CODE, check_call, begin=address, end=address)
    stop = 0x4d2cb
    cpu.emu_start(0x4d193, stop, count=240)
    if calls != [wallmost] * 4 + [prepwall]:
        raise AssertionError(f'Wrong portal call sequence: {calls!r}')
    regs = tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EDI))
    if regs != (stop, STACK - 44, SCAN, wall_address):
        raise AssertionError(f'Wrong portal draw continuation: {regs!r}')
    for table, merge in ((0x19aa60, max), (0x1a63e0, min)):
        model = [merge(value, samples[x]) if first <= x <= last else value for x, value in enumerate(bounds)]
        if cpu.mem_read(DS + table, 16) != struct.pack('<8h', *model):
            raise AssertionError('Portal clip merge differs after projected samples')


def check_occlusion_frame(memory, initializing, value):
    cpu = material_cpu(memory)
    scan = 63
    guards = bytes(range(16)) + bytes((0x5a,))
    cpu.mem_write(STACK, guards[:16])
    cpu.mem_write(STACK + 20, guards[16:])
    cpu.mem_write(STACK + 16, struct.pack('<I', 0xaabbccdd if initializing else value))
    cpu.mem_write(DS + 0x140b1, struct.pack('<I', value if initializing else 0x77665544))
    cpu.reg_write(UC_X86_REG_EBP, scan)
    cpu.reg_write(UC_X86_REG_EBX, 0xaabbccdd)
    cpu.reg_write(UC_X86_REG_EAX, 0x12345678)

    def stop_at_successor(emu, address, size, data):
        emu.emu_stop()

    for address in (0x4d456, 0x4d5f6):
        cpu.hook_add(UC_HOOK_CODE, stop_at_successor, begin=address, end=address)
    cpu.emu_start(0x4d447 if initializing else 0x4d5e1, 0, count=20)
    slot = (value - 1) & 0xffffffff
    expected = (0x4d5f6 if slot & 0x80000000 else 0x4d456, STACK, scan, slot, scan * 4)
    actual = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EAX, UC_X86_REG_EBX))
    if actual != expected:
        raise AssertionError(f'Wrong occlusion loop branch or registers: {actual!r}')
    if cpu.mem_read(STACK, 21) != guards[:16] + struct.pack('<I', slot) + guards[16:]:
        raise AssertionError('Wrong occluder slot or overwritten frame guard')


def check_frame_release(memory):
    cpu = material_cpu(memory)
    stop = 0x4abbe
    cpu.emu_start(0x4d6c2, stop, count=4)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, STACK + 20):
        raise AssertionError('Masked-wall frame releases the wrong stack space')



def check_wallfront_gate(memory, result):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    other = 11
    for reg, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EBP, SCAN), (UC_X86_REG_ESI, other),
                       (UC_X86_REG_EBX, SCAN * 4), (UC_X86_REG_ECX, other * 4)):
        cpu.reg_write(reg, value)

    callee = 0x45313
    cpu.mem_write(callee, bytes((0xc3,)))
    seen = []

    def stub(emu, address, size, data):
        args = tuple(emu.reg_read(reg) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_ESP, UC_X86_REG_EBP))
        if args != (other, SCAN, STACK - 4, SCAN):
            raise AssertionError(f'Wrong wallfront arguments or stack: {args!r}')
        emu.reg_write(UC_X86_REG_EAX, result)
        seen.append(address)

    def stop_at_successor(emu, address, size, data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stub, begin=callee, end=callee)
    for address in (0x4d497, 0x4d5e1):
        cpu.hook_add(UC_HOOK_CODE, stop_at_successor, begin=address, end=address)
    cpu.emu_start(0x4d486, 0, count=20)
    stop = 0x4d5e1 if result else 0x4d497
    registers = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESI))
    if registers != (stop, STACK, SCAN * 4, other * 4, other) or seen != [callee]:
        raise AssertionError(f'Wrong wallfront successor: {registers!r}, calls={seen!r}')


def check_clip_fill(memory, offset, count):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    start = STACK + 0x100
    dest = start + 4 + offset
    guard = bytes(range(1, 81))
    cpu.mem_write(start, guard)
    for reg, value in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, 0),
                       (UC_X86_REG_EBX, 0x12345678), (UC_X86_REG_ECX, count),
                       (UC_X86_REG_EDI, dest)):
        cpu.reg_write(reg, value)
    stop = 0x4d5e1
    cpu.emu_start(0x4d537, stop, count=140)
    expected = guard[:4 + offset] + bytes(count) + guard[4 + offset + count:]
    if cpu.mem_read(start, len(guard)) != expected:
        raise AssertionError(f'Clip fill altered the wrong bytes for offset={offset}, count={count}')
    remaining = count - ((-dest) & 3)
    regs = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX,
        UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI))
    if regs != (stop, STACK, 0, remaining if count >= 4 else 0x12345678, 0, dest + count):
        raise AssertionError(f'Wrong clip fill continuation or live registers: {regs!r}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    for case in CASES:
        check(memory, *case)
    depth_cases = ((0, 0, 0, 0), (0xffffffff, 255, 0x80000000, 1),
                   (0xffffff, 1, 77, 3), (32, 256, 123, 2),
                   (0x800000, 0, 1, 255), (0x12345678, 33, 6, 2))
    for case in depth_cases:
        check_depth(memory, *case)
    picking_cases = ((-32768, 12, 0, False), (0, 12, 0, False),
                     (1, 9, 0, False), (1, 16, 0, False), (1, 12, -11, False),
                     (1, 12, 21, False), (1, 10, -10, True), (32767, 15, 20, True))
    for case in picking_cases:
        check_picking(memory, *case)
    ranges = ((2, 5, -2), (4, 3, 0), (1, 1, 3), (0, 7, 0))
    occlusion_cases = [(upper, *bounds) for upper in (True, False) for bounds in ranges]
    for case in occlusion_cases:
        check_occlusion_merge(memory, *case)
    overlap_cases = ((-10, -5, 2, 4), (1, 4, -5, -2), (-2, 4, 4, 9),
                     (4, 8, -3, 4), (1, 10, 3, 6), (-2147483648, -1, -1, 2147483647))
    for case in overlap_cases:
        check_overlap(memory, *case)
    intersection_cases = ((1, 10, 3, 6), (3, 6, 1, 10), (-11, -2, -7, -1),
                          (0, 4, 4, 7), (4, 7, 0, 4), (-4, 6, -4, 6),
                          (-2147483648, -1, -2, 2147483647))
    for case in intersection_cases:
        check_intersection(memory, *case)
    clip_cases = ((0, 8, 9, 8, 9, 4, 0), (0, 9, 9, 8, 9, 4, 0),
                  (0, 8, 9, 8, 11, 4, 0), (0, 9, 8, 8, 11, 4, 0),
                  (1, 8, 12, 6, 15, 9, -32768), (1, 8, 12, 6, 15, -7, 32767),
                  (2, 8, 12, 6, 15, 9, 3), (2, 8, 12, 6, 15, -6, 7),
                  (3, 8, 12, 6, 15, 9, 11), (255, 8, 12, 6, 15, 9, 11))
    for case in clip_cases:
        check_clip_setup(memory, *case)
    portal_setup_cases = ((-12, 9, -9, 6), (-9, 6, -12, 9), (-8, 9, -8, 9),
                          (-2147483648, 2147483647, -1, 1))
    for case in portal_setup_cases:
        check_portal_setup(memory, *case)
    portal_loop_cases = [(upper, first, last) for upper in (False, True)
                         for first, last in ((0, 7), (4, 3), (2, 2), (1, 5))]
    for case in portal_loop_cases:
        check_portal_clip(memory, *case)
    raster_cases = ((0, 0, 1, 2), (0x7f, 2, 6, 6), (0x80, 0, 8, 12),
                    (0xff, 1, -12, 7), (0x80, 2, 0, 0), (0xff, 0xff, 10, 11))
    for case in raster_cases:
        check_raster_dispatch(memory, *case)
    scale_cases = ((4, 16, 137, 0, 100, 7, 13), (4, 21, 218, 4, -101, 7, 13),
                   (13, 8192, 255, 0x80, -2147483648, 13, 7),
                   (14, 16384, 1, 0x84, 2147483647, -45, -57),
                   (15, 32767, 191, 4, -12, 3, 9), (0, 0, 0, 0, 4, -5, 0))
    for case in scale_cases:
        check_tile_scale(memory, *case)
    visibility_cases = ((-20, 0), (-2147483648, 1), (2147483647, 255), (-151, 240), (17, 241))
    for case in visibility_cases:
        check_visibility(memory, *case)
    portal_call_cases = ((7, 11, 13, 0, 7), (11, 7, 23, 2, 5), (3, 0, 1, 4, 3), (0, 4, 0, 2, 2))
    for case in portal_call_cases:
        check_portal_calls(memory, *case)
    occlusion_frame_cases = [(initializing, value) for initializing in (False, True)
                             for value in (0, 1, 2, 0x80000000, 0x80000001)]
    for case in occlusion_frame_cases:
        check_occlusion_frame(memory, *case)
    check_frame_release(memory)
    wallfront_cases = (0, 1, 0xffffffff, 0x80000000)
    for case in wallfront_cases:
        check_wallfront_gate(memory, case)
    fill_cases = [(offset, count) for offset in range(4) for count in range(13)]
    for case in fill_cases:
        check_clip_fill(memory, *case)
    result = {'status': 'PASS',
              'cases': len(CASES) + len(depth_cases) + len(picking_cases) + len(occlusion_cases) + len(overlap_cases) + len(intersection_cases) + len(clip_cases)
                       + len(portal_setup_cases) + len(portal_loop_cases) + len(raster_cases) + len(scale_cases) + len(visibility_cases)
                       + len(portal_call_cases) + len(occlusion_frame_cases) + 1 + len(wallfront_cases) + len(fill_cases),
              'material': len(CASES), 'depth': len(depth_cases), 'picking': len(picking_cases),
              'occlusion': len(occlusion_cases), 'overlap': len(overlap_cases),
              'intersection': len(intersection_cases), 'clip_setup': len(clip_cases), 'portal_setup': len(portal_setup_cases),
              'portal_loops': len(portal_loop_cases), 'raster': len(raster_cases),
              'scale': len(scale_cases), 'visibility': len(visibility_cases),
              'portal_calls': len(portal_call_cases), 'occlusion_frame': len(occlusion_frame_cases) + 1,
              'wallfront': len(wallfront_cases), 'fill': len(fill_cases)}
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
