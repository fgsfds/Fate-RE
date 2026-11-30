"""Verify the sprite renderer's entry frame and initial material decisions."""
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
    result = json.dumps({'status': 'PASS', 'cases': len(cases) + len(material_cases),
                         'entry': len(cases), 'material': len(material_cases)})
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
