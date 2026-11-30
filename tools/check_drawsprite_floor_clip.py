"""Check floor-polygon clipping against the left frustum plane."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

START, VISIBLE, HIDDEN = 0x4f3e5, 0x4f55b, 0x50266
INPUT, OUTPUT = DS + 0x1990b0, DS + 0x199050
INPUT_STRIDES, INPUT_WORDS, OUTPUT_WORDS, STRIDE = (0, 24, 32), 40, 24, 8


def i32(value):
    return signed(value, 32)


def divide(dividend, divisor):
    quotient = abs(dividend) // abs(divisor)
    return -quotient if (dividend < 0) != (divisor < 0) else quotient


def check(memory, polygon):
    frame = bytearray((n * 7 + 9) & 255 for n in range(0xc8))
    source = bytearray((n * 11 + 43) & 255 for n in range(4 * INPUT_WORDS))
    for i, point in enumerate(polygon):
        for axis, value in enumerate(point):
            pack_into('<i', source, (INPUT_STRIDES[axis] + i) * 4, value)
    expected = bytearray((n * 13 + 67) & 255 for n in range(4 * OUTPUT_WORDS))
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(INPUT, bytes(source))
    cpu.mem_write(OUTPUT, bytes(expected))
    cpu.reg_write(UC_X86_REG_ESP, STACK)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for address in (VISIBLE, HIDDEN):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=650)
    output = []
    for i, a in enumerate(polygon):
        j = (i + 1) % len(polygon)
        b = polygon[j]
        a_side, b_side = i32(a[0] + a[2]), i32(b[0] + b[2])
        pack_into('<I', frame, 0, j)
        if a_side >= 0:
            pack_into('<2I', frame, 0x70, len(output) * 4, i * 4)
            output.append(a)
        if (a_side < 0) != (b_side < 0):
            ratio = divide(a_side << 30, i32(a_side - b_side))
            pack_into('<3Ii', frame, 0x70, len(output) * 4, j * 4, i * 4, ratio)
            output.append(tuple(i32(x + ((i32(y - x) * ratio) >> 30)) for x, y in zip(a, b)))
    for i, point in enumerate(output):
        for axis, value in enumerate(point):
            pack_into('<i', expected, (axis * STRIDE + i) * 4, value)
    for addr, data in ((STACK, frame), (INPUT, source), (OUTPUT, expected)):
        if cpu.mem_read(addr, len(data)) != data:
            raise AssertionError(f'Wrong polygon clip data or guard at {addr:#x}')
    for reg, value in ((UC_X86_REG_EDI, len(output)), (UC_X86_REG_ESP, STACK),
                       (UC_X86_REG_EIP, VISIBLE if len(output) > 2 else HIDDEN)):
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
    for polygon in cases:
        check(memory, polygon)
    mutations = ((0x4f425, 0x7d, 0), (0x4f475, 0x8c, 3),
                 (0x4f4bc, 29, 3), (0x4f554, 4, 2))
    for addr, byte, case in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), cases[case])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor clipping code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
