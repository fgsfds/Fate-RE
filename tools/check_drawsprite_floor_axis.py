"""Check floor-plane height, mapping corner selection, projected axes, and corner winding."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, AXIS_READY, DONE, HIDDEN = 0x4f1f0, 0x4f2b7, 0x4f3e5, 0x50266
SPRITE = DS + 0x1e4300
DEPTH, SIDE, HEIGHT = DS + 0x199130, DS + 0x1990b0, DS + 0x199110
ORIGIN_SIDE, ORIGIN_HEIGHT = DS + 0x286abc, DS + 0x286a8c


MAPPING = DS + 0x286a80, DS + 0x286a4c, DS + 0x286a50, DS + 0x286a58
HANDOFF = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX,
           UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EBP)


def trunc(dividend, divisor):
    quotient = abs(dividend) // divisor
    return quotient if dividend >= 0 else -quotient


def coefficients(dx, dy):
    dx, dy = signed(dx, 32), signed(dy, 32)
    length = signed((dx * dx + dy * dy) >> 8, 32)
    if any(signed(abs(axis), 32) >> 13 >= length for axis in (dx, dy)):
        return None
    return trunc(dx << 18, length), trunc(dy << 18, length)


def check(memory, z, camera_z, scale, previous, flags, depths, sides):
    frame = bytearray((7 * n + 9) & 255 for n in range(0xc8))
    pack_into('<I', frame, 0x64, flags)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE + 8, pack('<i', z))
    cpu.mem_write(DS + 0x286ad8, pack('<i', camera_z))
    cpu.mem_write(DS + 0x287e7c, pack('<i', scale))
    cpu.mem_write(DEPTH, pack('<4i', *depths))
    cpu.mem_write(SIDE, pack('<4i', *sides))
    heights = [43, -571, 773, 159]
    cpu.mem_write(HEIGHT - 4, pack('<6i', 701, *heights, -928))
    origin = bytearray(range(16))
    cpu.mem_write(ORIGIN_SIDE - 4, bytes(origin))
    other_origin = bytearray(range(12))
    cpu.mem_write(ORIGIN_HEIGHT - 4, bytes(other_origin))
    mapping = [71, -925, 17, -584]
    for addr, value in zip(MAPPING, mapping):
        cpu.mem_write(addr, pack('<i', value))
    cpu.reg_write(UC_X86_REG_EAX, SPRITE)
    cpu.reg_write(UC_X86_REG_EDI, previous & MASK)
    cpu.reg_write(UC_X86_REG_ESP, STACK)

    observed_handoff = []

    def stop(emu, address, size, data):
        if address == AXIS_READY:
            observed_handoff.extend(emu.reg_read(reg) for reg in HANDOFF)
        else:
            emu.emu_stop()

    for address in (AXIS_READY, DONE, HIDDEN):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=230)
    scaled = signed(z - camera_z, 32) * scale
    height = abs(scaled) // 81920
    if scaled < 0:
        height = -height
    heights[0] = height
    pack_into('<i', frame, 0x1c, previous)
    continuation = HIDDEN
    handoff = ()
    if height:
        heights[:] = [height] * 4
        first = int(bool(flags & 4))
        other = 1 - first
        dx, dy = depths[other] - depths[first], sides[other] - sides[first]
        pack_into('<I', frame, 0x1c, dx & MASK)
        pack_into('<I', frame, 0x34, other)
        pack_into('<I', frame, 0xac, first * 4)
        pack_into('<II', origin, 4, (sides[first] << 12) & MASK, (depths[first] << 12) & MASK)
        pack_into('<I', other_origin, 4, (height << 12) & MASK)
        handoff = dx, dx, dx, dy, dy, dy, 3 - first
        column = coefficients(dx, dy)
        if column is not None:
            mapping[:2] = column
            last = 3 - first
            row_dx, row_dy = depths[last] - depths[first], sides[last] - sides[first]
            pack_into('<I', frame, 0x1c, row_dx & MASK)
            row = coefficients(row_dx, row_dy)
            if row is not None:
                mapping[2:] = row
                continuation = DONE
                if height < 0:
                    pack_into('<i', frame, 0x3c, depths[1])
                    depths = depths[0], depths[3], depths[2], depths[1]
                    sides = sides[0], sides[3], sides[2], sides[1]
    if observed_handoff != [value & MASK for value in handoff]:
        raise AssertionError('Wrong floor axis register handoff')
    for addr, expected in (
        (HEIGHT - 4, pack('<6i', 701, *heights, -928)),
        (ORIGIN_SIDE - 4, origin), (ORIGIN_HEIGHT - 4, other_origin), (STACK, frame),
        (DEPTH, pack('<4i', *depths)), (SIDE, pack('<4i', *sides)),
        *((addr, pack('<I', value & MASK)) for addr, value in zip(MAPPING, mapping)),
    ):
        if cpu.mem_read(addr, len(expected)) != expected:
            raise AssertionError(f'Wrong mapping value or guard at {addr:#x}')
    for reg, expected in ((UC_X86_REG_EIP, continuation), (UC_X86_REG_ESP, STACK)):
        if cpu.reg_read(reg) != expected & MASK:
            raise AssertionError(f'Wrong floor mapping handoff register {reg}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    depths, sides = (939, -217, 551, 39), (-1, 575, -110, 27)
    cases = (
        (91, 80, 63, 1001, 4, depths, sides),
        (8123, 1309, 12889, -971, 0, depths, sides),
        (-1923, 4522, 1887, 431, 4, depths, sides),
        (1023, 31, -82491, -219, 0x80000008, depths, sides),
        (-2147483648, 2147483647, 78431, 919, 0x10000004, depths, sides),
        (182, 46, -701141, 73, 4, (2147483647, -2147483648, 0, 91),
         (-2147483648, 2147483647, 31, 140)),
        (813, 44, -23187, 19, 0, (102, 102, 943, -552), (81, 81, 97, -227)),
        (813, 44, -23187, 19, 0, (102, 612, 943, 102), (81, -317, 97, 81)),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4f209, 0x18, 0), (0x4f230, 8, 2),
                 (0x4f25a, 0xb4, 1), (0x4f2a0, 0x01, 1),
                 (0x4f2fd, 0x11, 1), (0x4f3ab, 0x7c, 2))
    for addr, byte, case in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), *cases[case])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor mapping code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
