"""Check camera-relative wall endpoints and the original winding handoffs."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EBP, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, CONTINUE, REJECT = 0x4e2d2, 0x4e396, 0x50266


def check(memory, first, last, camera, left_depth, right_depth, left_side, right_side, flags):
    frame = bytearray(range(0xc8))
    for off, value in (
        (0x24, right_depth), (0x28, 0x1abcff0), (0x2c, left_depth), (0x30, left_side),
        (0x50, last[1]), (0x54, last[0]), (0x58, first[1]), (0x5c, first[0]), (0x64, flags),
    ):
        pack_into('<I', frame, off, value & MASK)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(DS + 0x286ad0, pack('<ii', *camera))
    for reg, value in (
        (UC_X86_REG_EAX, right_side), (UC_X86_REG_ECX, left_side), (UC_X86_REG_ESP, STACK),
        (UC_X86_REG_EBP, 0xfdfdec98), (UC_X86_REG_EBX, 0xfaf92958),
    ):
        cpu.reg_write(reg, value & MASK)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for address in (CONTINUE, REJECT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=120)

    first = tuple(signed(x + y, 32) for x, y in zip(first, camera, strict=True))
    last = tuple(signed(x + y, 32) for x, y in zip(last, camera, strict=True))
    determinant = signed(left_side * right_depth + signed(-right_side, 32) * left_depth, 64)
    expected = REJECT if determinant >= 0 and flags & 64 else CONTINUE
    swap = determinant >= 0 and expected == CONTINUE
    if swap:
        pack_into('<i', frame, 0x3c, first[1])
        first, last = last, first
        depths = left_depth, right_depth
        sides = left_side, right_side
    else:
        depths = right_depth, left_depth
        sides = right_side, left_side
    for offset, value in (
        (0x24, depths[0]), (0x28, sides[0]), (0x2c, depths[1]), (0x30, sides[1]),
        (0x50, last[1]), (0x54, last[0]), (0x58, first[1]), (0x5c, first[0]),
    ):
        pack_into('<i', frame, offset, value)
    frame[0xc4] = swap
    if cpu.reg_read(UC_X86_REG_EIP) != expected:
        raise AssertionError('Wrong winding branch or rejection')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong translated endpoint, winding flag, or frame guard')
    for reg, expected in (
        (UC_X86_REG_ECX, left_side), (UC_X86_REG_EDI, left_depth),
        (UC_X86_REG_EBP, right_side), (UC_X86_REG_ESP, STACK),
    ):
        if cpu.reg_read(reg) != expected & MASK:
            raise AssertionError(f'Wrong winding handoff register {reg}')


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
        ((79, 153), (131, 191), (113, -411), 31, 78, 19, 81, 0),
        ((-180, 79), (125, 511), (-133, 88), 31, 78, 19, 81, 64),
        ((12, 13), (14, 15), (-622, 592), 3, 5, 33, 4, 0),
        ((12, 13), (14, 15), (-622, 592), 3, 5, 33, 4, 0xf9000040),
        ((-2147483648, 2147483647), (2147483647, -2147483648), (1, -5),
         2147483647, -2147483648, 2147483647, -2147483648, 0),
        ((-7646, 145), (55, -3545), (-1171, -5),
         -2147483648, -2147483648, -2147483648, -2147483648, 0),
        ((1, -1), (-1, 1), (2147483647, -2147483648), 35, 15, 0, 0, 0),
        ((86334, 811), (553931, 954), (0, 0), 0, 0, -11, 53, 64),
        ((0, 0), (0, 0), (-1, 1), -8181, -321132, -3232, 3232, 4),
        ((312, -1991), (-142, 4), (-88, 1111), 1, 1, 2147483647, -2147483648, 0),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4e35e, 0, 2), (0x4e33e, 0, 3), (0x4e339, 0x8d, 0))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated winding code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
