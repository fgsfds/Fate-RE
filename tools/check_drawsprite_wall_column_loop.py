"""Check wall-sprite texture interpolation, clamps, and winding-dependent mirroring."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

START, CONTINUE = 0x4e63a, 0x4e791
SCRATCH, TABLE, TEXTURE = DS + 0x286b20, DS + 0x1d3160, DS + 0x199150


def check(memory, first, last, width, numerator, denominator, nstep, dstep, sample, flags, winding):
    frame = bytearray(range(0xc8))
    for off, value in ((0x20, numerator), (0x38, last + 3), (0x60, width), (0x64, flags),
                       (0xb4, nstep), (0xb8, dstep)):
        pack_into('<I', frame, off, value & MASK)
    frame[0xc4] = winding
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, sample & MASK)
    cpu.reg_write(UC_X86_REG_EDI, denominator & MASK)
    cpu.mem_write(DS + 0x1c715c, pack('<i', first))
    cpu.mem_write(DS + 0x1c515c, pack('<i', last))
    table = tuple(signed(i * 123456789 + 87184093, 32) for i in range(2048))
    cpu.mem_write(TABLE, pack('<2048i', *table))
    scratch = bytearray(range(12))
    cpu.mem_write(SCRATCH - 4, bytes(scratch))
    size = last - first + 6
    cells = [signed(i * 6180148 + 7457861, 32) for i in range(size)]
    address = TEXTURE + 4 * (first - 1)
    cpu.mem_write(address, pack(f'<{size}i', *cells))

    def stop(emu, addr, size, data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=CONTINUE, end=CONTINUE)
    cpu.emu_start(START, 0, count=2500)

    cells[1] = sample >> 8
    for i in range(4, last - first + 4, 4):
        denominator = signed(denominator + dstep, 32)
        numerator = signed(numerator + nstep, 32)
        bits = unpack('<I', pack('<f', denominator))[0]
        exponent = ((bits - 0x3f800000) & MASK) >> 23
        inverse = table[(bits & 0x7ff000) >> 12] >> (exponent & 31)
        if denominator < 0:
            inverse = ~inverse
        previous = sample
        sample = signed((numerator * inverse) >> 20, 32)
        combined = signed(previous + sample, 32)
        midpoint = combined >> 1
        cells[i - 2] = signed(previous + midpoint, 32) >> 9
        cells[i - 1] = combined >> 9
        cells[i] = signed(sample + midpoint, 32) >> 9
        cells[i + 1] = sample >> 8
        pack_into('<i', frame, 0, previous)
        pack_into('<i', frame, 0x20, numerator)
        pack_into('<i', frame, 0x3c, midpoint)
        pack_into('<I', scratch, 4, bits)

    cells[1] = max(cells[1], 0)
    final_cell = last - first + 1
    cells[final_cell] = min(cells[final_cell], width - 1)
    if bool(flags & 4) ^ bool(winding):
        pack_into('<i', frame, 0x38, width - 1)
        for column in range(1, final_cell + 1):
            cells[column] = signed(width - 1 - cells[column], 32)

    for at, expected in ((address, pack(f'<{size}i', *cells)), (STACK, frame), (SCRATCH - 4, scratch)):
        if cpu.mem_read(at, len(expected)) != expected:
            raise AssertionError(f'Wrong texture columns or overwritten guard at {at:#x}')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (CONTINUE, STACK):
        raise AssertionError('Wrong wall column continuation or stack')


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
        (0, 0, 128, 321, 61, 12, 4, -8182, 0, 0),
        (1, 1, 10, 312, -10, -37, 521, 0x5781, 4, 0),
        (0, 1, 63, 12289330, -1117, 919, 31, -550, 4, 1),
        (4, 7, 17, 1231500, 4127, 15, -93, 339, 0, 1),
        (4, 8, 90, -101498, -198, 214, 31, 90918, 0, 0),
        (21, 27, 301, -2147483648, -2147483648, 2147483647, 2147483647, -2147483648, 4, 0),
        (25, 35, 191, 2147483647, 2147483647, -2147483648, -2147483648, 2147483647, 0, 1),
        (33, 65, 901, 4392891, 50000, 98278, -74317, 15166, 4, 1),
        (199, 232, 100, -77198733, 0, -670329, 0, -8623093, 0x80000004, 0),
        (511, 551, 2, 998, -19989, 0, 57414, 222, 0x80000001, 1),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4e6f2, 3, 5), (0x4e6ce, 0x20, 3))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated column code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
