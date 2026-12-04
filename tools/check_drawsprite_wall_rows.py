"""Verify wall-sprite occluder clipping dispatch, row writes, and guards."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

START, NEXT_RECORD, HIDDEN = 0x4ed42, 0x4eead, 0x50266
RECORD, INDEX, BUFFER_OFFSET, ROW_OFFSET = 423, 51, 28, 571
UPPER, LOWER, ROWS = DS + 0x19aa60, DS + 0x1a63e0, DS + 0x1a8960
COUNT = 24


def check(memory, wall_side, sprite, record_clip, mode, wall_start):
    frame = bytearray((9 * n + 15) & 255 for n in range(0xc8))
    pack_into('<4i', frame, 0x38, RECORD, INDEX, record_clip[1], record_clip[0])
    offsets = range(COUNT)
    upper = [7 * (i % 9) - 40 for i in offsets]
    lower = [63 - 8 * (i % 11) for i in offsets]
    rows = [i * 23 % 89 - 49 for i in offsets]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(DS + 0x1db5e0 + INDEX, pack('<B', mode))
    cpu.mem_write(DS + 0x1da560 + 2 * INDEX, pack('<h', ROW_OFFSET))
    for offset, value in (
        (0x1c715c, sprite[0]), (0x1c515c, sprite[1]),
        (0x1c5160 + 4 * RECORD, wall_start),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.mem_write(UPPER + 2 * BUFFER_OFFSET, pack(f'<{COUNT}h', *upper))
    cpu.mem_write(LOWER + 2 * BUFFER_OFFSET, pack(f'<{COUNT}h', *lower))
    cpu.mem_write(ROWS + 2 * ROW_OFFSET, pack(f'<{COUNT}h', *rows))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EBP, wall_side & MASK)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for pc in (NEXT_RECORD, HIDDEN):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=pc, end=pc)
    cpu.emu_start(START, 0, count=800)

    dest = NEXT_RECORD
    if wall_side < 0:
        first = max(sprite[0], record_clip[0])
        last = min(sprite[1], record_clip[1])
        pack_into('<2i', frame, 0x40, last, first)
        if mode == 0 and first <= last and (first, last) == sprite:
            dest = HIDDEN
        else:
            for column in range(first, last + 1):
                i = column - BUFFER_OFFSET
                if mode == 0:
                    lower[i] = 0
                elif mode == 1:
                    upper[i] = max(upper[i], rows[column - wall_start])
                elif mode == 2:
                    lower[i] = min(lower[i], rows[column - wall_start])
    if dest == NEXT_RECORD:
        pack_into('<i', frame, 0x3c, INDEX - 1)
    if cpu.reg_read(UC_X86_REG_EIP) != dest:
        raise AssertionError('Wrong clip dispatch continuation')
    if cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong clip dispatch stack pointer')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong clip dispatch stack writes')
    for address, expected in (
        (UPPER + 2 * BUFFER_OFFSET, upper), (LOWER + 2 * BUFFER_OFFSET, lower),
        (ROWS + 2 * ROW_OFFSET, rows),
    ):
        if cpu.mem_read(address, 2 * COUNT) != pack(f'<{COUNT}h', *expected):
            raise AssertionError(f'Wrong clip row write or guard at {address:#x}')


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
        (0, (28, 47), (32, 46), 0, 28),
        (-1, (29, 46), (28, 47), 0, 28),
        (-1, (28, 49), (29, 29), 0, 28),
        (-1, (28, 49), (29, 33), 0, 28),
        (-1, (28, 49), (30, 32), 0, 28),
        (-1, (28, 49), (32, 31), 0, 28),
        (-1, (28, 46), (32, 44), 1, 28),
        (-2, (31, 46), (29, 50), 2, 28),
        (-2, (31, 46), (29, 50), 3, 28),
        (-2, (31, 46), (29, 50), 255, 28),
        (-2147483648, (29, 43), (28, 36), 1, 28),
    )
    for case in cases:
        check(memory, *case)

    mutations = ((0x4ed56, 0x7c, 10), (0x4ede5, 0x89, 3),
                 (0x4ee57, 0x7f, 6), (0x4ee9b, 0x7c, 7))
    for address, value, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != value
        changed[address] = value
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated row code at {address:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
