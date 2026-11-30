"""Check sprite occlusion selection and application of stored clipping rows."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256

BEGIN, ACCEPT, REJECT, FACING = 0x4dc26, 0x4dcf3, 0x4de14, 0x45527


def check_selection(memory, sprite_columns, wall_columns, depth, wall_depths, facing, kind, wall_id, order, record):
    first, last = sprite_columns
    wall_first, wall_last = wall_columns
    near, far = wall_depths
    sprite = DS + 0x2710a0 + 37 * 44
    frame = bytearray(range(0xc8))
    for offset, value in ((0x3c, order), (0x48, last), (0x4c, first), (0x68, depth), (0x6c, sprite)):
        pack_into('<I', frame, offset, value & MASK)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_ECX, order)
    for offset, values in (
        (0x1d5560 + order * 4, pack('<i', record)),
        (0x1c5160 + record * 4, pack('<i', wall_first)),
        (0x1c3160 + record * 4, pack('<i', wall_last)),
        (0x1c9160 + record * 4, pack('<i', far)),
        (0x1c7160 + record * 4, pack('<i', near)),
        (0x1c2160 + record * 2, pack('<h', wall_id)),
        (0x1db5e0 + order, pack('<B', kind)),
    ):
        cpu.mem_write(DS + offset, values)
    calls = []

    def hook(emu, address, size, data):
        if address != FACING:
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        calls.append((emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX), sp))
        return_address = int.from_bytes(emu.mem_read(sp, 4), 'little')
        emu.reg_write(UC_X86_REG_EAX, facing & MASK)
        emu.reg_write(UC_X86_REG_EDX, 0xa1888001)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, return_address)

    for address in (FACING, ACCEPT, REJECT):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(BEGIN, 0, count=120)
    pack_into('<i', frame, 0x38, record)
    facing_expected = first <= wall_last and last >= wall_first and (depth > near or depth > far)
    expected_calls = [(sprite, wall_id & MASK, STACK - 4)] if facing_expected else []
    accepted = facing_expected and (not facing or (depth > near and depth > far))
    if accepted:
        pack_into('<ii', frame, 0x40, min(last, wall_last), max(first, wall_first))
    if calls != expected_calls:
        raise AssertionError(f'Wrong wall-facing call trace: {calls!r}')
    if cpu.reg_read(UC_X86_REG_EIP) != (ACCEPT if accepted else REJECT):
        raise AssertionError('Wrong occlusion rejection or handoff')
    if cpu.mem_read(STACK, len(frame)) != frame or cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong occlusion range or frame writes')
    if accepted and cpu.reg_read(UC_X86_REG_EDX) != ((order & ~255) | kind):
        raise AssertionError('Wrong clip type in DL or upper-register preservation')


UPPER, LOWER, STOP = 0x4dd9a, 0x4ddd8, 0x4de14
UPPER_WALL, LOWER_WALL, ROWS = DS + 0x19aa60, DS + 0x1a63e0, DS + 0x1a8960
OFFSETS, WALL_FIRST = DS + 0x1da560, DS + 0x1c5160


def check_apply(memory, upper, interval, wall_first, offset, order, record):
    first, last = interval
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(OFFSETS + 2 * order, pack('<h', offset))
    cpu.mem_write(WALL_FIRST + 4 * record, pack('<i', wall_first))
    frame = bytearray(range(0xc8))
    pack_into('<ii', frame, 0x40, last, first)
    cpu.mem_write(STACK, bytes(frame))
    upper_values = [signed(i * 65000 + 10637, 16) for i in range(38)]
    lower_values = [signed(i * 31739 + 20567, 16) for i in range(38)]
    cpu.mem_write(UPPER_WALL - 2, pack('<38h', *upper_values))
    cpu.mem_write(LOWER_WALL - 2, pack('<38h', *lower_values))
    coordinates = tuple(signed(i * 44231 + 8055, 16) for i in range(38))
    cpu.mem_write(ROWS + 2 * (offset - wall_first), pack('<38h', *coordinates))
    preserved_esi = 0x0bfd911b
    for register, value in ((UC_X86_REG_EAX, order * 2), (UC_X86_REG_EBP, record * 4),
                            (UC_X86_REG_ESI, preserved_esi), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(register, value)

    def stop(emu, address, size, data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=STOP, end=STOP)
    cpu.emu_start(UPPER if upper else LOWER, 0, count=1300)
    operated = upper_values if upper else lower_values
    choose = max if upper else min
    for col in range(first, last + 1):
        operated[col + 1] = choose(operated[col + 1], coordinates[col])
    for address, expected in (
        (UPPER_WALL - 2, pack('<38h', *upper_values)),
        (LOWER_WALL - 2, pack('<38h', *lower_values)),
        (STACK, frame),
    ):
        if cpu.mem_read(address, len(expected)) != expected:
            raise AssertionError('Wrong applied clip or surrounding bytes')
    if first <= last:
        preserved_esi = (preserved_esi & ~0xffff) | (coordinates[last] & 0xffff)
    for register, expected in (
        (UC_X86_REG_EIP, STOP), (UC_X86_REG_EBP, max(first, last + 1)),
        (UC_X86_REG_EAX, offset - wall_first), (UC_X86_REG_ESI, preserved_esi),
        (UC_X86_REG_ESP, STACK),
    ):
        if cpu.reg_read(register) != expected & MASK:
            raise AssertionError(f'Wrong preserved register {register}')


def reject_mutation(memory, address, value, check, case):
    altered = bytearray(memory)
    if altered[address] == value:
        raise AssertionError('Mutation left the instruction unchanged')
    altered[address] = value
    try:
        check(bytes(altered), *case)
    except AssertionError:
        return
    raise AssertionError(f'Fixture accepted changed code at {address:#x}')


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
        ((7, 13), (18, 25), 30, (1, 2), 99, 0, -1, 1, 2),
        ((7, 13), (-9, 1), 30, (1, 2), 99, 2, 1, 0, 1),
        ((7, 13), (5, 11), 35, (40, 35), 0, 255, -32768, 11, 5),
        ((7, 13), (5, 11), 36, (40, 35), 0, 0, -32768, 11, 4),
        ((7, 13), (5, 11), 36, (40, 35), 1, 1, -32768, 11, 3),
        ((7, 13), (11, 25), 44, (40, 44), -1, 1, 32767, 42, 24),
        ((7, 13), (11, 25), 45, (40, 44), -1, 2, 32767, 42, 24),
        ((7, 13), (13, 13), -7, (-20, -10), 1, 255, -37, 779, 200),
        ((-15, 32), (-18, 40), -7, (2, -10), 0, 15, 37, 779, 201),
        ((-15, 32), (-18, 40), -7, (2, -10), 1, 16, 37, 779, 201),
        ((7, 13), (7, 13), 2147483647, (-2147483648, 0), 1, 2, 32767, 42, 24),
    )
    for case in cases:
        check_selection(memory, *case)
    bounds = (
        ((0, 0), 0, 128, 0, 37),
        ((1, 22), 33, -19, 1, 67),
        ((0, 34), -37, 880, 23, 29),
        ((8, 5), 100, -30, 3, 212),
        ((22, 34), 800, 33, 32, 2),
        ((30, 35), -900, -1407, 100, 91),
    )
    for upper in (False, True):
        for case in bounds:
            check_apply(memory, upper, *case)
    controls = (
        (0x4dc3f, 0x8d, check_selection, cases[0]),
        (0x4dc75, 0xb7, check_selection, cases[3]),
        (0x4ddc6, 0x7d, check_apply, (True, *bounds[1])),
        (0x4de04, 0x7e, check_apply, (False, *bounds[1])),
    )
    for address, value, check, case in controls:
        reject_mutation(memory, address, value, check, case)
    result = json.dumps({
        'status': 'PASS',
        'cases': len(cases) + 2 * len(bounds),
        'selection': len(cases),
        'row_application': 2 * len(bounds),
        'mutations': len(controls),
    })
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
