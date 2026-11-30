"""Check wall-sprite mouse picking and both rasterizer handoffs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, NEXT_OCCLUDER, DONE = 0x4eead, 0x4ea73, 0x50266
OPAQUE, TRANSLUCENT = 0x49190, 0x49dd1
UPPER, LOWER, DEPTH, TEXTURE = 0x19aa60, 0x1a63e0, 0x1a18e0, 0x199150
FIRST, LAST = 49, 71


def check(memory, index, state, x, y, rows, flags):
    frame = bytearray((n * 7 + 32) & 255 for n in range(0xc8))
    sector, owner = -127039, 250608
    pack_into('<i', frame, 0x3c, index)
    pack_into('<I', frame, 0x64, flags)
    pack_into('<i', frame, 0x98, sector)
    pack_into('<i', frame, 0xc0, owner)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    for offset, value in ((0x14187, x), (0x2863cc, y), (0x1c715c, FIRST), (0x1c515c, LAST)):
        cpu.mem_write(DS + offset, pack('<i', value))
    if FIRST <= x <= LAST:
        cpu.mem_write(DS + UPPER + x * 2, pack('<h', rows[0]))
        cpu.mem_write(DS + LOWER + x * 2, pack('<h', rows[1]))
    selection = bytearray(range(16))
    pack_into('<h', selection, 10, state)
    cpu.mem_write(DS + 0x289120, bytes(selection))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    calls = []

    def hook(emu, address, size, data):
        if address in (NEXT_OCCLUDER, DONE):
            emu.emu_stop()
            return
        stack = emu.reg_read(UC_X86_REG_ESP)
        pc = unpack('<I', emu.mem_read(stack, 4))[0]
        args = tuple(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX))
        if address == OPAQUE:
            args += tuple(emu.reg_read(r) for r in (UC_X86_REG_EBX, UC_X86_REG_ECX))
            args += unpack('<2I', emu.mem_read(stack + 4, 8))
        calls.append((address, stack, pc, args))
        for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
            emu.reg_write(reg, 0xdebb1700 + reg)
        emu.reg_write(UC_X86_REG_ESP, stack + (12 if address == OPAQUE else 4))
        emu.reg_write(UC_X86_REG_EIP, pc)

    for pc in (NEXT_OCCLUDER, DONE, OPAQUE, TRANSLUCENT):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
    cpu.emu_start(START, 0, count=120)
    if index >= 0:
        destination, expected_calls = NEXT_OCCLUDER, []
    else:
        destination = DONE
        if state >= 1 and FIRST <= x <= LAST and rows[0] <= y <= rows[1]:
            pack_into('<H', selection, 2, 3)
            pack_into('<H', selection, 4, sector & 0xffff)
            pack_into('<H', selection, 8, owner & 0xffff)
            pack_into('<H', selection, 10, 1)
        if flags & 2:
            expected_calls = [(TRANSLUCENT, STACK - 4, 0x4ef6a, (FIRST, LAST))]
        else:
            expected_calls = [(OPAQUE, STACK - 12, 0x4ef55, (FIRST, LAST, DS + UPPER, DS + LOWER,
                                DS + DEPTH, DS + TEXTURE))]
    if cpu.reg_read(UC_X86_REG_EIP) != destination:
        raise AssertionError('Wrong wall-sprite drawing continuation')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong wall-sprite raster stack pointer')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong wall-sprite frame or guard')
    if cpu.mem_read(DS + 0x289120, len(selection)) != selection:
        raise AssertionError('Wrong wall-sprite picking state or guard')
    if calls != expected_calls:
        raise AssertionError(f'Wrong rasterizer handoff: {calls!r}')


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
        (0, 1, 61, 36, (19, 43), 0),
        (-1, 1, 61, 36, (19, 43), 0x80000000),
        (-1, 2, 71, 43, (19, 43), 0x90000002),
        (-3, 1, 49, -8, (-8, 43), 0x90000200),
        (-1, -2, 61, 36, (19, 43), 2),
        (-1, 1, 48, 36, (19, 43), 0),
        (-2, 1, 72, 36, (19, 43), 2),
        (-1, 1, 61, 18, (19, 43), 2),
        (-1, 1, 61, 49, (19, 43), 0),
    )
    for case in cases:
        check(memory, *case)

    mutations = ((0x4eeb4, b'\x8c', 0), (0x4eeec, b'\x7e', 1),
                 (0x4ef19, b'\x04', 1), (0x4ef2f, b'\x74', 2),
                 (0x4ef51, pack('<i', TRANSLUCENT - 0x4ef55), 1))
    for address, data, witness in mutations:
        changed = bytearray(memory)
        end = address + len(data)
        assert changed[address:end] != data
        changed[address:end] = data
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated wall picking code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
