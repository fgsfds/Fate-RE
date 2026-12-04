"""Check face-sprite columns, renderer ABI, and visibility marking."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP,
    UC_X86_REG_ESP, UC_X86_REG_ESI, UC_X86_REG_EDI,
)

START, DONE, OPAQUE, TRANSLUCENT = 0x4e049, 0x50266, 0x49190, 0x49dd1
TEXTURE, DEPTH, UPPER, LOWER = (DS + offset for offset in (0x199150, 0x1a18e0, 0x19aa60, 0x1a63e0))
VISIBILITY = DS + 0x1ecfa0


def check(memory, first, width, phase, step, depth, viewing_range, flags, mode, owner):
    last = first + width - 1
    frame = bytearray(range(0xc8))
    for offset, value in (
        (0x48, last), (0x4c, first), (0x64, flags), (0x68, depth),
        (0x84, phase), (0x8c, step), (0xc0, owner),
    ):
        pack_into('<I', frame, offset, value & MASK)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(DS + 0x286b14, pack('<i', viewing_range))
    cpu.mem_write(DS + 0x2891d8, pack('<B', mode))
    cpu.mem_write(DS + 0x14029, bytes(1 << bit for bit in range(8)))
    owner = signed(owner, 16)
    vis_address = VISIBILITY + (owner >> 3) - 1
    visibility = bytearray((0x55, 0x81, 0x47))
    cpu.mem_write(vis_address, bytes(visibility))
    texture_address, depth_address = (base + (first - 1) * 4 for base in (TEXTURE, DEPTH))
    texture_expected = bytearray(b'\x35' * (4 * (width + 2)))
    depth_expected = bytearray(b'\xa1' * (4 * (width + 2)))
    cpu.mem_write(texture_address, bytes(texture_expected))
    cpu.mem_write(depth_address, bytes(depth_expected))
    depth_value = signed((depth * viewing_range) >> 19, 32)
    for column in range(width):
        pack_into('<i', texture_expected, 4 * (column + 1), signed(phase + column * step, 32) >> 16)
        pack_into('<i', depth_expected, 4 * (column + 1), depth_value)

    calls = []

    def hook(emu, address, size, data):
        if address == DONE:
            emu.emu_stop()
            return
        stack = emu.reg_read(UC_X86_REG_ESP)
        trace = (address, emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX), stack)
        extra = 0
        if address == OPAQUE:
            trace += (emu.reg_read(UC_X86_REG_EBX), emu.reg_read(UC_X86_REG_ECX))
            trace += unpack('<II', emu.mem_read(stack + 4, 8))
            extra = 8
        calls.append(trace)
        if emu.mem_read(texture_address, len(texture_expected)) != texture_expected:
            raise AssertionError('Texture columns were wrong at the renderer handoff')
        if emu.mem_read(depth_address, len(depth_expected)) != depth_expected:
            raise AssertionError('Depth columns were wrong at the renderer handoff')
        if emu.mem_read(vis_address, len(visibility)) != visibility:
            raise AssertionError('Visibility was marked before drawing')
        return_address = int.from_bytes(emu.mem_read(stack, 4), 'little')
        for register in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                         UC_X86_REG_ESI, UC_X86_REG_EDI):
            emu.reg_write(register, 0x39837180 + register)
        emu.reg_write(UC_X86_REG_ESP, stack + 4 + extra)
        emu.reg_write(UC_X86_REG_EIP, return_address)

    for address in (OPAQUE, TRANSLUCENT, DONE):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(START, 0, count=1200)
    if flags & 2:
        expected_call = (TRANSLUCENT, first, last, STACK - 4)
    else:
        expected_call = (OPAQUE, first, last, STACK - 12, UPPER, LOWER, DEPTH, TEXTURE)
    if calls != [expected_call]:
        raise AssertionError(f'Wrong raster call and stack ABI: {calls!r}')
    if mode == 1:
        visibility[1] |= 1 << (owner & 7)
    if cpu.mem_read(vis_address, len(visibility)) != visibility:
        raise AssertionError('Wrong sprite visibility byte or neighboring cells')
    pack_into('<I', frame, 0x70, first * 4)
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong sprite frame byte offset or guards')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (DONE, STACK):
        raise AssertionError('Wrong face-sprite continuation or caller stack')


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
        (0, 1, 0, 0x10000, 1025, 0x100000, 0, 1, 0),
        (2, 2, -65535, 0x10001, 1048576, -7011, 2, 1, 1),
        (7, 3, 147775, -65537, -16777216, 2097152, 0, 0, 7),
        (1, 4, -2147483648, 2147483647, 2147483647, 2147483647, 2, 3, 11),
        (6, 5, 2147483647, 2147483647, -2147483648, -2147483648, 4, 1, 4095),
        (8, 31, -77, -53335, 4072172, 3267, 0x80000002, 1, 0x12b3fffa),
        (13, 100, 0x1024, 6500, -200, 2147483647, 8, 1, 19),
        (309, 33, 0x17ff, 57, 2000, -34, 0x02, 255, 0x89a6fff8),
        (0, 9, 0, 0, 0, 0, 0x80, 0, -32768),
        (2, 6, -412, -789, -8123056, -230, 0x02, 1, 0x6fbb7fff),
    )
    for case in cases:
        check(memory, *case)
    mutations = (
        (0x4e083, 15, cases[2]),
        (0x4e0b6, 18, cases[0]),
        (0x4e0c5, 0, cases[1]),
        (0x4e113, 6, cases[1]),
    )
    for address, value, witness in mutations:
        changed = bytearray(memory)
        if changed[address] == value:
            raise AssertionError('Mutation left the instruction unchanged')
        changed[address] = value
        try:
            check(bytes(changed), *witness)
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated face-sprite code at {address:#x}')

    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
