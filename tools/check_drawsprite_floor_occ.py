"""Check floor-sprite occluder selection, sidedness, and row clipping."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP

START, DONE, HIDDEN = 0x4fd9c, 0x50023, 0x50266
UPPER, LOWER, OCCLUSION_ROWS = DS + 0x19aa60, DS + 0x1a63e0, DS + 0x1a8960
RECORD, WALL, OTHER_WALL = 47, 311, 417
SPRITE, ORIGIN, CAPACITY = DS + 0x1e4300, 581, 48


def check(memory, bounds, occluder, sprite_depth, depths, mode, sprite_xy, wall, sectors):
    frame = bytearray((9 * n + 7) & 255 for n in range(0xc8))
    pack_into('<I', frame, 0x3c, 0)
    pack_into('<ii', frame, 0x48, bounds[1], bounds[0])
    pack_into('<iI', frame, 0x68, sprite_depth, SPRITE)
    upper = [-27 + i * 17 % 115 for i in range(CAPACITY)]
    lower = [91 - i * 19 % 97 for i in range(CAPACITY)]
    rows = [-35 + i * 11 % 145 for i in range(CAPACITY)]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE, pack('<2i16xh', *sprite_xy, sectors[0]))
    cpu.mem_write(DS + 0x2310a0 + 32 * WALL, pack('<iih2xh', *wall[0], OTHER_WALL, sectors[1]))
    cpu.mem_write(DS + 0x2310a0 + 32 * OTHER_WALL, pack('<ii', *wall[1]))
    for offset, value in (
        (0x1d5560, RECORD), (0x1c5160 + 4 * RECORD, occluder[0]), (0x1c3160 + 4 * RECORD, occluder[1]),
        (0x1c9160 + 4 * RECORD, depths[0]), (0x1c7160 + 4 * RECORD, depths[1]),
    ):
        cpu.mem_write(DS + offset, pack('<i', value))
    cpu.mem_write(DS + 0x1c2160 + 2 * RECORD, pack('<h', WALL))
    cpu.mem_write(DS + 0x1db5e0, pack('<B', mode))
    cpu.mem_write(DS + 0x1da560, pack('<h', ORIGIN))
    for dest, row in ((UPPER, upper), (LOWER, lower), (OCCLUSION_ROWS + 2 * ORIGIN, rows)):
        cpu.mem_write(dest, pack(f'<{CAPACITY}h', *row))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_ECX, 0)

    def stop(emu, address, size, data):
        emu.emu_stop()

    for target in (DONE, HIDDEN):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=target, end=target)
    cpu.emu_start(START, 0, count=700)
    pc = DONE
    pack_into('<I', frame, 0x38, RECORD)
    if bounds[1] >= occluder[0] and bounds[0] <= occluder[1] and sprite_depth > min(depths):
        (x1, y1), (x2, y2) = wall
        pack_into('<4i', frame, 0x24, y2, x2, y1, x1)
        x, y = sprite_xy
        side = signed((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1), 32)
        if sprite_depth > max(depths):
            side = -1
        if side < 0 or (side == 0 and sectors[0] == sectors[1]):
            first, last = max(bounds[0], occluder[0]), min(bounds[1], occluder[1])
            pack_into('<ii', frame, 0x40, last, first)
            if mode == 0 and (first, last) == bounds:
                pc = HIDDEN
            else:
                for column in range(first, last + 1):
                    if mode == 0:
                        lower[column] = 0
                    elif mode == 1:
                        upper[column] = max(upper[column], rows[column - occluder[0]])
                    elif mode == 2:
                        lower[column] = min(lower[column], rows[column - occluder[0]])
    if pc == DONE:
        pack_into('<i', frame, 0x3c, -1)
    for addr, expected in (
        (STACK, frame), (UPPER, pack(f'<{CAPACITY}h', *upper)),
        (LOWER, pack(f'<{CAPACITY}h', *lower)), (OCCLUSION_ROWS + 2 * ORIGIN, pack(f'<{CAPACITY}h', *rows)),
    ):
        if cpu.mem_read(addr, len(expected)) != expected:
            raise AssertionError(f'Wrong floor occlusion rows or guard at {addr:#x}')
    if cpu.reg_read(UC_X86_REG_EIP) != pc or cpu.reg_read(UC_X86_REG_ESP) != STACK:
        raise AssertionError('Wrong floor occlusion continuation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    wall = ((37, 89), (200, 89))
    cases = (
        ((5, 9), (10, 17), 77, (24, 110), 0, (83, 71), wall, (11, 11)),
        ((13, 24), (6, 12), 77, (24, 110), 0, (83, 71), wall, (11, 11)),
        ((7, 29), (9, 18), 24, (24, 110), 2, (83, 71), wall, (11, 11)),
        ((7, 29), (9, 18), 77, (24, 110), 1, (83, 112), wall, (11, 11)),
        ((7, 29), (9, 18), 77, (24, 110), 1, (83, 89), wall, (11, 1)),
        ((7, 29), (9, 18), 77, (24, 110), 1, (83, 89), wall, (11, 11)),
        ((7, 29), (9, 18), 119, (24, 110), 0, (83, 112), wall, (11, 1)),
        ((7, 29), (8, 7), 119, (24, 110), 0, (83, 112), wall, (11, 1)),
        ((7, 29), (5, 39), 77, (24, 110), 0, (83, 71), wall, (11, 11)),
        ((7, 29), (7, 21), 77, (110, 24), 2, (83, 71), wall, (11, 11)),
        ((7, 29), (7, 21), 77, (110, 24), 7, (83, 71), wall, (11, 11)),
        ((7, 29), (7, 21), 77, (110, 24), 2, (-2147483648, 1),
         ((1, -2147483648), (2147483647, -1)), (11, 11)),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4fdb5, 0x8d, 0), (0x4fe9d, 0x84, 4),
                 (0x4fed4, 0x7c, 9), (0x50005, 0x7c, 9))
    for addr, byte, witness in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), *cases[witness])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor occlusion at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
