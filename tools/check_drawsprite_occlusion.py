"""Check sprite occlusion selection and application of stored clipping rows."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EFLAGS, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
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


DISPATCH_START = 0x4dcf3
DISPATCH_UPPER, DISPATCH_LOWER, NEXT_RECORD, DISPATCH_REJECT = 0x4dd9a, 0x4ddd8, 0x4de14, 0x50266
DISPATCH_LOWER_WALL = DS + 0x1a63e0


def check_dispatch(memory, kind, clipped, sprite, record, order):
    first, last = clipped
    sprite_first, sprite_last = sprite
    frame = bytearray(range(0xc8))
    for offset, value in (
        (0x38, record), (0x3c, order), (0x40, last), (0x44, first),
        (0x48, sprite_last), (0x4c, sprite_first),
    ):
        pack_into('<I', frame, offset, value & MASK)
    guard = bytearray(range(70))
    base = DISPATCH_LOWER_WALL - 2

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(base, bytes(guard))
    for register, value in (
        (UC_X86_REG_ESP, STACK), (UC_X86_REG_EAX, last & MASK),
        (UC_X86_REG_EDX, 0x1234ab00 | kind), (UC_X86_REG_EFLAGS, 0x202 | (kind == 0)),
    ):
        cpu.reg_write(register, value)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for addr in (DISPATCH_UPPER, DISPATCH_LOWER, NEXT_RECORD, DISPATCH_REJECT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(DISPATCH_START, 0, count=150)
    if kind == 1:
        expected = DISPATCH_UPPER
    elif kind == 2:
        expected = LOWER
    elif kind == 0 and first <= last and clipped == sprite:
        expected = DISPATCH_REJECT
    else:
        expected = NEXT_RECORD
        if kind == 0 and first <= last:
            begin, end = 2 * (first + 1), 2 * (last + 2)
            guard[begin:end] = bytes(end - begin)
    if cpu.reg_read(UC_X86_REG_EIP) != expected:
        raise AssertionError('Wrong clip type, whole-sprite rejection, or continuation')
    if cpu.mem_read(base, len(guard)) != guard:
        raise AssertionError('Wrong solid occlusion clearing interval')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK or cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Unexpected frame write')
    if expected in (DISPATCH_UPPER, LOWER):
        if cpu.reg_read(UC_X86_REG_EAX) != (2 * order) & MASK:
            raise AssertionError('Wrong occlusion table offset')
        if cpu.reg_read(UC_X86_REG_EBP) != (4 * record) & MASK:
            raise AssertionError('Wrong occlusion record offset')


PICK_START, PICK_CONTINUE, PICK_REJECT = 0x4de24, 0x4ded5, 0x50266
PICK_UPPER_WALL, PICK_LOWER_WALL = DS + 0x19aa60, DS + 0x1a63e0
PICK_X, PICK_Y = DS + 0x14187, DS + 0x2863cc
PICK_FIELDS = DS + 0x289122
FRAME_BYTES = 0xc8


def check_picking(memory, first, columns, pick_state, pick_x, pick_y, sector, owner):
    last = first + len(columns) - 1
    frame = bytearray(range(FRAME_BYTES))
    for offset, value in ((0x48, last), (0x4c, first), (0x98, sector), (0xc0, owner)):
        pack_into('<I', frame, offset, value & MASK)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    saved_ebp = 0x72632345
    cpu.reg_write(UC_X86_REG_EBP, saved_ebp)
    for wall, rows in ((PICK_UPPER_WALL, [top for top, _ in columns]),
                       (PICK_LOWER_WALL, [bottom for _, bottom in columns])):
        cpu.mem_write(wall + 2 * first, pack(f'<{len(rows)}h', *rows))
    cpu.mem_write(PICK_X, pack('<i', pick_x))
    cpu.mem_write(PICK_Y, pack('<i', pick_y))
    guard = bytearray(range(14))
    pack_into('<h', guard, 8, pick_state)
    cpu.mem_write(PICK_FIELDS, bytes(guard))

    def stop(emu, address, size, data):
        emu.emu_stop()

    for addr in (PICK_CONTINUE, PICK_REJECT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(PICK_START, 0, count=300)
    visible = [first + i for i, (top, bottom) in enumerate(columns) if top < bottom]
    if visible:
        if first <= pick_x <= last and pick_state >= 1:
            top, bottom = columns[pick_x - first]
            if top <= pick_y < bottom:
                for offset, value in ((0, 3), (2, sector), (6, owner), (8, 1)):
                    pack_into('<h', guard, offset, signed(value, 16))
        want_stop = PICK_CONTINUE
    else:
        want_stop = PICK_REJECT
    want_ebp = saved_ebp if last in visible else min(visible, default=last)
    if cpu.reg_read(UC_X86_REG_EBP) != want_ebp or cpu.reg_read(UC_X86_REG_EIP) != want_stop:
        raise AssertionError('Wrong visible column or renderer continuation')
    if cpu.mem_read(PICK_FIELDS, len(guard)) != guard:
        raise AssertionError('Wrong picking result, mode, or neighboring words')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK or cpu.mem_read(STACK, FRAME_BYTES) != frame:
        raise AssertionError('Unexpected picking frame writes')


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
    dispatch_cases = (
        (0, (0, 0), (0, 2), 1, 2),
        (0, (1, 1), (0, 2), 2, 3),
        (0, (1, 2), (0, 2), 2, 3),
        (0, (0, 2), (0, 3), 2, 3),
        (0, (1, 7), (0, 7), 2, 3),
        (0, (1, 8), (0, 9), 2, 3),
        (0, (0, 15), (0, 15), 2, 3),
        (0, (17, 14), (0, 20), 2, 3),
        (1, (1, 7), (1, 8), 17, 11),
        (2, (1, 7), (0, 7), 1089, 87),
        (3, (1, 7), (0, 7), 1089, 87),
        (255, (1, 7), (0, 7), 1089, 87),
    )
    for case in dispatch_cases:
        check_dispatch(memory, *case)
    picking_cases = (
        (0, ((-1, 4),), 1, 0, -1, 0x73808003, 0x75f1ffff),
        (0, ((-1, 4),), 1, 0, 4, 6, 9),
        (0, ((-1, 4),), 1, 0, -2, 6, 9),
        (3, ((-1, 4),), 1, 2, 2, 6, 9),
        (3, ((-1, 4),), 1, 4, 2, 6, 9),
        (2, ((6, 6),), 1, 2, 6, 6, 9),
        (4, ((6, 5), (9, 7), (8, 8)), 3, 5, 7, 87654, 975),
        (4, ((0, -1), (8, 9), (25, 24)), 2, 5, 8, 23, 42),
        (4, ((0, 1), (8, 5), (24, 24)), 2, 6, 24, 23, 42),
        (4, ((0, 1), (8, 5), (23, 24)), 2, 6, 23, 23, 42),
        (4, ((0, 1), (8, 5), (23, 24)), 0, 6, 23, 23, 42),
        (4, ((0, 1), (8, 5), (23, 24)), -32768, 6, 23, 23, 42),
        (19, ((-32768, 32767), (1, 0)), 32767, 19, -32768, -4242, 12345678),
        (19, ((-32768, 32767), (1, 0)), 32767, 19, 32767, -4242, 12345678),
        (19, ((-32768, 32767), (1, 0)), 1, 19, -2147483648, 658, -9876),
        (19, ((-32768, 32767), (1, 0)), 1, 19, 2147483647, 658, -9876),
    )
    for case in picking_cases:
        check_picking(memory, *case)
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
        'cases': len(cases) + 2 * len(bounds) + len(dispatch_cases) + len(picking_cases),
        'selection': len(cases),
        'row_application': 2 * len(bounds),
        'dispatch': len(dispatch_cases),
        'picking': len(picking_cases),
        'mutations': len(controls),
    })
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
