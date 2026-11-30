"""Replay wall-sprite depth stepping and vertical raster state."""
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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, STOP = 0x4e791, 0x4e97a
DIVIDE = 0x4e92f
DEPTH_DIVIDES = (0x4e7c8, 0x4e7e1, 0x4e7fb)
PICTURE, HEIGHT_BITS = 0x289144, 0x289146
Y_SCALE, Z_DELTA, ORIENTATION = 0x286ab4, 0x286a8c, 0x286a84
VISIBILITY, BASE_VISIBILITY, VIEW_Z = 0x286ab8, 0x286a9c, 0x286ad8
X_PAN, Y_PAN = 0x286abc, 0x286ac0


def check(memory, z, y_offset, flags, height, repeat, tile, packed, actual_height, vis, base_vis, camera, variant):
    sprite, sector = DS + 0x2710a0 + 14 * 44, DS + 0x26fde0 + 42 * 40
    picture = signed(tile, 16)
    if not 0 <= picture < 4096:
        picture = 0
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(range(0xc8))
    for offset, value in ((0x64, flags), (0x6c, sprite), (0x9c, height), (0xa0, sector),
                          (0xb0, y_offset), (0xbc, tile)):
        pack_into('<I', frame, offset, value & MASK)
    left, right, base, first, last = (
        (346, 706, 10034, 21, 71),
        (1024, 1024, -66, 44, 44),
        (1024, 256, -473, 212, 283),
        (256, 16777217, -1048574, 1, 37),
        (2147483647, 1073741824, 2147483647, 16, 1016),
    )[variant % 5]
    endpoints = ((0x24, 339 + variant), (0x28, -342 - variant),
                 (0x2c, 19444 - variant), (0x30, -239403 + variant))
    for offset, value in endpoints:
        pack_into('<i', frame, offset, value)
    cpu.mem_write(STACK, bytes(frame))
    for offset, value in ((0x1cb15c, left), (0x1c915c, right), (0x286b00, base),
                          (0x1c715c, first), (0x1c515c, last)):
        cpu.mem_write(DS + offset, pack('<i', value))
    for address, data in (
        (sprite + 8, pack('<i', z)), (sprite + 0x15, pack('<B', repeat)), (sector + 0x20, pack('<B', vis)),
        (DS + 0x1e5fe0 + picture, pack('<B', packed)),
        (DS + 0x1f4020 + 2 * picture, pack('<h', actual_height)),
        (DS + 0x14031, pack('<16I', *(1 << i for i in range(16)))),
        (DS + BASE_VISIBILITY, pack('<i', base_vis)), (DS + VIEW_Z, pack('<i', camera)),
    ):
        cpu.mem_write(address, data)
    live_divide, depth_divides = [], []
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBX, 0x9f198070)

    def hook(emu, address, size, data):
        if address == STOP:
            emu.emu_stop()
        elif address in DEPTH_DIVIDES:
            depth_divides.append((address, *(emu.reg_read(reg) for reg in (
                UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX))))
        else:
            live_divide.append(tuple(emu.reg_read(reg) for reg in (
                UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)))

    for address in (*DEPTH_DIVIDES, DIVIDE, STOP):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(START, 0, count=260)
    perspective_num = base << 19

    def trunc_div(numerator, divisor):
        return numerator // divisor if numerator >= 0 else -((-numerator) // divisor)

    first_scale = trunc_div(perspective_num, left)
    last_scale = trunc_div(perspective_num, right)
    delta = signed(last_scale - first_scale, 32)
    count = last - first + 1
    step = trunc_div(delta, count)
    expected_depth = [
        (DEPTH_DIVIDES[0], perspective_num & MASK, (perspective_num >> 32) & MASK, left),
        (DEPTH_DIVIDES[1], perspective_num & MASK, (perspective_num >> 32) & MASK, right),
        (DEPTH_DIVIDES[2], delta & MASK, (delta >> 32) & MASK, count),
    ]
    if depth_divides != expected_depth:
        raise AssertionError(f'Wrong wall perspective divide inputs: {depth_divides!r}')
    for address, (_, value) in zip((0x1d115c, 0x1cd15c, 0x1d315c, 0x1cf15c), endpoints, strict=True):
        if cpu.mem_read(DS + address, 4) != pack('<i', value):
            raise AssertionError('Wrong wall endpoint output')
    if cpu.reg_read(UC_X86_REG_ESI) != first_scale & MASK or cpu.reg_read(UC_X86_REG_EDI) != step & MASK:
        raise AssertionError('Wrong wall column depth inputs')
    origin = signed(z - repeat * y_offset * 4, 32)
    if flags & 128:
        origin = signed(origin + 2 * repeat * (height + (height & 1)), 32)
    bottom = signed(origin - 4 * repeat * height, 32)
    pack_into('<i', frame, 0x34, bottom)
    exponent = packed >> 4
    exponent += actual_height != 1 << exponent
    shift = 13 - exponent
    low = (512 << (shift & 31)) & MASK
    high = 512 >> (-shift & 31)
    # Only CL was negated by the original. Keep the signed count's upper bytes.
    count = (shift & 0xffffff00) | (-shift & 255)
    if live_divide != [(low, high, repeat, count)]:
        raise AssertionError(f'Wrong Y-scale divide registers: {live_divide!r}')
    scale = ((high << 32) | low) // repeat
    if flags & 8:
        scale = -scale
    z_delta = (camera - (origin if flags & 8 else bottom)) * scale * 256
    visibility = base_vis if not vis else (base_vis * ((vis + 16) & 255)) >> 4
    for offset, fmt, expected in (
        (PICTURE, '<H', picture), (HEIGHT_BITS, '<H', 32 - exponent),
        (Y_SCALE, '<I', scale & MASK), (Z_DELTA, '<I', z_delta & MASK),
        (ORIENTATION, '<I', 0), (VISIBILITY, '<I', visibility & MASK),
        (X_PAN, '<I', 0), (Y_PAN, '<I', 0),
    ):
        observed = unpack(fmt, cpu.mem_read(DS + offset, 2 if fmt == '<H' else 4))[0]
        if observed != expected:
            raise AssertionError(f'Wrong raster state at {offset:#x}: {observed} != {expected}')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong projected bottom or stack frame guard')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP), cpu.reg_read(UC_X86_REG_EBP)) != (
        STOP, STACK, origin & MASK
    ):
        raise AssertionError('Wrong vertical origin or raster continuation')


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
        (200, 0, 0, 32, 15, 123, 0x52, 32, 0, 32, -33),
        (-3100, -17, 128, 33, 9, -1, 0x52, 33, 28, -1720, 47648),
        (10, 24, 136, 81, 255, 0xfef30012, 0x6f, 81, 250, 32767, -414),
        (10, 24, 8, 16, 5, 0x12341000, 0x41, 16, 240, -15345, -492),
        (2147483647, -2147483648, 128, 255, 244, 4095, 0x77, 255, 1, -2147483648, 2147483647),
        (-2147483648, 1073741841, 136, 1, 255, 3000, 0xff, 30000, 255, 2147483647, -2147483648),
        (-134, 5, 0xfffd3480, 6, 63, 0x5aa58100, 0x21, 6, 2, -7980, 414),
        (8012, 4, 0, 128, 3, 4096, 0x79, 128, 16, 39327, 32000),
        (-502, -2, 128, 0, 1, 318, 0x00, 0, 239, -1, -810),
    )
    for variant, case in enumerate(cases):
        check(memory, *case, variant)
    mutations = (
        (0x4e824, 0, 1),
        (0x4e859, 1, 0),
        (0x4e8b2, 15, 1),
        (0x4e954, 4, 3),
    )
    for address, value, witness in mutations:
        changed = bytearray(memory)
        if changed[address] == value:
            raise AssertionError('Mutation left the instruction unchanged')
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness], witness)
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated raster code at {address:#x}')

    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
