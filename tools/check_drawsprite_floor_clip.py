"""Check floor-polygon clipping against both side planes of the frustum."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

LEFT_START, RIGHT_START, RIGHT_END, HIDDEN = 0x4f3e5, 0x4f55b, 0x4f6cc, 0x50266
FLOOR, STAGED = DS + 0x1990b0, DS + 0x199050
FLOOR_STRIDES, STAGED_STRIDES = (0, 24, 32), (0, 8, 16)


def i32(value):
    return signed(value, 32)


def divide(dividend, divisor):
    quotient = abs(dividend) // abs(divisor)
    return -quotient if (dividend < 0) != (divisor < 0) else quotient


def check(memory, polygon, right):
    if right:
        start, visible = RIGHT_START, RIGHT_END
        input_addr, output_addr = STAGED, FLOOR
        input_strides, output_strides = STAGED_STRIDES, FLOOR_STRIDES
        count_reg = UC_X86_REG_EBP
    else:
        start, visible = LEFT_START, RIGHT_START
        input_addr, output_addr = FLOOR, STAGED
        input_strides, output_strides = FLOOR_STRIDES, STAGED_STRIDES
        count_reg = UC_X86_REG_EDI
    frame = bytearray((n * 7 + 9) & 255 for n in range(0xc8))
    source = bytearray((n * 11 + 43) & 255 for n in range(4 * (input_strides[-1] + 8)))
    for i, point in enumerate(polygon):
        for axis, value in enumerate(point):
            pack_into('<i', source, (input_strides[axis] + i) * 4, value)
    expected = bytearray((n * 13 + 67) & 255 for n in range(4 * (output_strides[-1] + 8)))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(input_addr, bytes(source))
    cpu.mem_write(output_addr, bytes(expected))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EDI, len(polygon))

    def stop(emu, address, size, data):
        emu.emu_stop()

    for address in (visible, HIDDEN):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(start, 0, count=650)
    output = []
    direction = -1 if right else 1
    for i, a in enumerate(polygon):
        j = (i + 1) % len(polygon)
        b = polygon[j]
        a_side, b_side = i32(a[0] + direction * a[2]), i32(b[0] + direction * b[2])
        pack_into('<I', frame, 0, j)
        if direction * a_side >= 0:
            pack_into('<2I', frame, 0x70, len(output) * 4, i * 4)
            output.append(a)
        if (a_side < 0) != (b_side < 0):
            ratio = divide(a_side << 30, i32(a_side - b_side))
            pack_into('<3Ii', frame, 0x70, len(output) * 4, j * 4, i * 4, ratio)
            output.append(tuple(i32(x + ((i32(y - x) * ratio) >> 30)) for x, y in zip(a, b)))
    for i, point in enumerate(output):
        for axis, value in enumerate(point):
            pack_into('<i', expected, (output_strides[axis] + i) * 4, value)
    for addr, data in ((STACK, frame), (input_addr, source), (output_addr, expected)):
        if cpu.mem_read(addr, len(data)) != data:
            raise AssertionError(f'Wrong polygon clip data or guard at {addr:#x}')
    for reg, value in ((count_reg, len(output)), (UC_X86_REG_ESP, STACK),
                       (UC_X86_REG_EIP, visible if len(output) > 2 else HIDDEN)):
        if cpu.reg_read(reg) != value & MASK:
            raise AssertionError('Wrong clipped vertex count or continuation')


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
        ((19, 91, 30), (25, 113, 50), (-18, 20, 60), (7, -981, 73)),
        ((-19, 91, -30), (-25, 113, -50), (18, 20, -60), (-7, -981, -73)),
        ((-280, 91, 45), (-283, -122, 83), (27, -76, 60), (-110, 74, 11)),
        ((-280, 91, 45), (283, -122, 83), (27, -76, 60), (-110, 74, 11)),
        ((-280, 91, 45), (283, -122, 83), (27, -76, 60), (110, 74, 11)),
        ((-45, 91, 45), (-283, -122, 83), (27, -76, 60), (-11, 74, 11)),
        ((-280, 91, 45), (283, -122, 83), (-277, -76, 60), (110, 74, 11)),
        ((2147480000, 9000, 9666), (10009, 3131, -1), (5419, 279, 3892), (7, -981, 73)),
    )
    left_mutations = ((0x4f425, 0x7d, 0), (0x4f475, 0x8c, 3),
                      (0x4f4bc, 29, 3), (0x4f554, 4, 2))
    right_cases = tuple(tuple((-x, y, z) for x, y, z in polygon) for polygon in cases) + (
        ((91, 64, 69), (19, -25, 59), (77, 2, 95), (-29, -34, 13), (21, 95, -8)),
        ((61, 81, 61), (79, 67, 89), (33, 12, 78)),
    )
    right_mutations = ((0x4f596, 0x7e, 0), (0x4f5e6, 0x8c, 3),
                       (0x4f62d, 29, 3), (0x4f6c5, 4, 2))
    for polygons, mutations, right in ((cases, left_mutations, False),
                                       (right_cases, right_mutations, True)):
        for polygon in polygons:
            check(memory, polygon, right)
        for addr, byte, case in mutations:
            changed = bytearray(memory)
            assert changed[addr] != byte
            changed[addr] = byte
            try:
                check(bytes(changed), polygons[case], right)
            except AssertionError:
                continue
            raise AssertionError(f'Fixture accepted mutated floor clipping code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases) + len(right_cases),
                         'mutations': len(left_mutations) + len(right_mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
