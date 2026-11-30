"""Check wall-sprite left frustum clipping and signed perspective inputs."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, CONTINUE, REJECT = 0x4e396, 0x4e459, 0x50266
PROJECT, INTERSECT = 0x4e3c6, 0x4e44b
LEFT_SCREEN, LEFT_DEPTH = DS + 0x1c715c, DS + 0x1cb15c


def rounded_division(numerator, divisor):
    quotient = abs(numerator) // abs(divisor)
    return -quotient if (numerator < 0) != (divisor < 0) else quotient


def check(memory, left_depth, left_side, right_depth, right_side, half, viewport):
    frame = bytearray(range(0xc8))
    for offset, value in (
        (0x24, right_depth), (0x28, right_side), (0x2c, left_depth), (0x30, left_side),
    ):
        pack_into('<i', frame, offset, value)
    screen_guard, depth_guard = bytearray(range(12)), bytearray(range(12, 24))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(DS + 0x286b08, pack('<i', half))
    cpu.mem_write(DS + 0x140b5, pack('<i', viewport))
    cpu.mem_write(LEFT_SCREEN - 4, bytes(screen_guard))
    cpu.mem_write(LEFT_DEPTH - 4, bytes(depth_guard))
    divides = []

    def trace(emu, address, size, data):
        if address in (PROJECT, INTERSECT):
            divides.append((address, *(emu.reg_read(reg) for reg in (
                UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_ECX))))
        else:
            emu.emu_stop()

    for address in (CONTINUE, REJECT, PROJECT, INTERSECT):
        cpu.hook_add(UC_HOOK_CODE, trace, begin=address, end=address)
    cpu.emu_start(START, 0, count=120)
    stop, expected_divides = REJECT, []
    if signed(-left_depth, 32) <= left_side:
        if left_side <= left_depth and left_depth != 0:
            numerator = left_side * half
            expected_divides = [(PROJECT, numerator & MASK, (numerator >> 32) & MASK, left_depth & MASK)]
            x = signed(rounded_division(numerator, left_depth) + half + (left_side >= 0), 32)
            pack_into('<i', screen_guard, 4, min(x, viewport - 1))
            pack_into('<i', depth_guard, 4, left_depth)
            stop = CONTINUE
    elif signed(-right_depth, 32) <= right_side:
        denominator = signed(left_depth - right_depth + left_side - right_side, 32)
        pack_into('<i', screen_guard, 4, 0)
        pack_into('<i', frame, 0x3c, denominator)
        if denominator:
            numerator = signed(right_depth - left_depth, 32) * signed(left_depth + left_side, 32)
            expected_divides = [(INTERSECT, numerator & MASK, (numerator >> 32) & MASK, denominator & MASK)]
            corrected_depth = signed(left_depth + rounded_division(numerator, denominator), 32)
            pack_into('<i', depth_guard, 4, corrected_depth)
            stop = CONTINUE

    if cpu.reg_read(UC_X86_REG_EIP) != stop or divides != expected_divides:
        raise AssertionError(f'Wrong left clipping path or signed division input: {divides!r}')
    for address, expected in ((LEFT_SCREEN - 4, screen_guard), (LEFT_DEPTH - 4, depth_guard), (STACK, frame)):
        if cpu.mem_read(address, len(expected)) != expected:
            raise AssertionError(f'Wrong clipped state or overwritten guard at {address:#x}')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong left clipping stack')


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
        (80, -10, 92, 71, 160, 320),
        (80, 0, 85, 22, 160, 320),
        (80, 80, 155, 110, 160, 320),
        (80, 81, 155, 110, 160, 320),
        (0, 0, 92, 71, 160, 320),
        (64, -80, 64, 32, 160, 320),
        (64, -80, 72, -90, 160, 320),
        (64, -80, -2147483648, 2147483632, 160, 320),
        (80, -80, 121, 12, 200, 320),
        (64, -87, 121, -12, 201, 320),
        (64, -91, 32, 99, 101, 137),
        (1, 0, 25, 23, 160, 1),
        (922292, -34862, 89369, 310, -15345, 320),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4e3db, 0, 1), (0x4e3f3, 0, 2), (0x4e42b, 0xca, 5))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated frustum code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
