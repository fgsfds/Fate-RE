"""Check masked-wall material stores and the retained animation handoff."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EDX,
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
    result = {'status': 'PASS', 'cases': len(CASES) + len(depth_cases),
              'material': len(CASES), 'depth': len(depth_cases)}
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
