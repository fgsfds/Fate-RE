"""Check wall-sprite right frustum clipping and the final screen interval."""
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
    UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, CONTINUE, REJECT = 0x4e459, 0x4e54e, 0x50266
PROJECT, INTERSECT = 0x4e48b, 0x4e50f
RIGHT_SCREEN, RIGHT_DEPTH = DS + 0x1c515c, DS + 0x1c915c


def rounded_division(numerator, divisor):
    quotient = abs(numerator) // abs(divisor)
    return -quotient if (numerator < 0) != (divisor < 0) else quotient


def check(memory, left_depth, left_side, right_depth, right_side, half, viewport, x_left, depth_left):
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
    for offset, value in ((0x286b08, half), (0x140b5, viewport), (0x1c715c, x_left), (0x1cb15c, depth_left)):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.mem_write(RIGHT_SCREEN - 4, bytes(screen_guard))
    cpu.mem_write(RIGHT_DEPTH - 4, bytes(depth_guard))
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
    expected_divides = []
    x = depth = None
    if right_side <= right_depth:
        if signed(-right_depth, 32) <= right_side and right_depth != 0:
            numerator = right_side * half
            expected_divides = [(PROJECT, numerator & MASK, (numerator >> 32) & MASK, right_depth & MASK)]
            x = signed(rounded_division(numerator, right_depth) + half - 1 + (right_side >= 0), 32)
            x = min(x, viewport - 1)
            depth = right_depth
    elif left_side <= left_depth:
        x = viewport - 1
        denominator = signed(right_side - left_side + left_depth - right_depth, 32)
        pack_into('<i', frame, 0x3c, denominator)
        if denominator:
            numerator = signed(right_depth - left_depth, 32) * signed(left_depth - left_side, 32)
            expected_divides = [(INTERSECT, numerator & MASK, (numerator >> 32) & MASK, denominator & MASK)]
            depth = signed(left_depth + rounded_division(numerator, denominator), 32)
    if x is not None:
        pack_into('<i', screen_guard, 4, x)
    if depth is not None:
        pack_into('<i', depth_guard, 4, depth)
    stop = CONTINUE if depth is not None and depth_left >= 256 and depth >= 256 and x_left <= x else REJECT
    if cpu.reg_read(UC_X86_REG_EIP) != stop or divides != expected_divides:
        raise AssertionError(f'Wrong right clipping path or signed division input: {divides!r}')
    for address, expected in ((RIGHT_SCREEN - 4, screen_guard), (RIGHT_DEPTH - 4, depth_guard), (STACK, frame)):
        if cpu.mem_read(address, len(expected)) != expected:
            raise AssertionError(f'Wrong right clipped state or overwritten guard at {address:#x}')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong right clipping stack')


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
        (602, -35, 512, -131, 160, 320, 2, 512),
        (602, -35, 512, 0, 160, 320, 160, 512),
        (602, -35, 512, 512, 160, 320, 319, 512),
        (602, -35, 512, -513, 160, 320, 5, 512),
        (602, -35, 0, 0, 160, 320, 5, 512),
        (901, -459, 768, 1599, 160, 320, 313, 600),
        (555, 600, 768, 1599, 160, 320, 320, 555),
        (2147483647, -1, -1, 2147483647, 160, 320, 0, 256),
        (602, -35, 255, 3, 160, 320, 5, 602),
        (602, -35, 256, 3, 160, 320, 5, 255),
        (602, -35, 256, 3, 160, 320, 5, 256),
        (602, -35, 256, 3, 160, 320, 220, 256),
        (291, 31, 128, 135, 180, 360, -20, 291),
        (1024, -1024, 256, -256, 160, 320, 0, 1024),
        (1024, -1024, 65535, 16384, -33, 2, -80, 1024),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4e4a3, 0, 1), (0x4e4bb, 0, 2), (0x4e533, 1, 10), (0x4e50c, 0xc0, 5))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated right frustum code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
