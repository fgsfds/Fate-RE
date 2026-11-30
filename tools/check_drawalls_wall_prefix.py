"""Check wall visibility, neighbor setup, and editor wall picking."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_EIP, UC_X86_REG_ESP

FRAME = STACK - 0x74
START, CONTINUE, HIDDEN = 0x46336, 0x4649b, 0x474fa
FIRST, LAST, SCAN, WALL_ID, SECTOR_ID = 3, 8, 11, 13, 6
LEFT, RIGHT, WALL_ID_TABLE, WALL_BASE, SECTOR_BASE = (
    DS + offset for offset in (0x1c5160, 0x1c3160, 0x1c2160, 0x2310a0, 0x27c3a0)
)
CLIP_TOP, CLIP_BOTTOM, PICK_TOP, PICK_BOTTOM = (
    DS + offset for offset in (0x19e6e0, 0x1a7ce0, 0x1a3e60, 0x19f360)
)
OCCLUDERS, MASKS, PICK_X, PICK_Y, PICK_STATE, PICK_SECTOR, PICK_WALL, PICK_TYPE = (
    DS + offset for offset in (0x140b1, 0x28914e, 0x14187, 0x2863cc, 0x28912a, 0x289124, 0x289128, 0x289122)
)
CLIP_CASES = ((), (LAST,), (FIRST+2,))


def check(memory, clip_case, mode, x, y, neighbor, picked):
    frame = bytearray(b'\x84' * 0x74)
    pack_into('<i', frame, 0x1c, 0x24ac0000 | SECTOR_ID)
    pack_into('<i', frame, 0x40, SCAN)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    for address, fmt, value in (
        (LEFT + 4 * SCAN, '<i', FIRST), (RIGHT + 4 * SCAN, '<i', LAST),
        (WALL_ID_TABLE + 2 * SCAN, '<h', WALL_ID), (WALL_BASE + 32 * WALL_ID + 12, '<h', neighbor),
        (OCCLUDERS, '<i', 17), (MASKS, '<h', -3), (PICK_X, '<i', x), (PICK_Y, '<i', y),
        (PICK_STATE, '<h', mode), (PICK_SECTOR, '<h', -1), (PICK_WALL, '<h', -5), (PICK_TYPE, '<h', 9),
    ):
        cpu.mem_write(address, pack(fmt, value))
    visible = CLIP_CASES[clip_case]
    for column in range(FIRST, LAST + 1):
        for address, value in ((CLIP_TOP, 12), (CLIP_BOTTOM, 44 if column in visible else 12),
                               (PICK_TOP, 20), (PICK_BOTTOM, 60)):
            cpu.mem_write(address + column * 2, pack('<h', value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBX, SCAN)
    stop = CONTINUE if visible else HIDDEN
    cpu.emu_start(START, stop, count=130)
    pack_into('<i', frame, 0x30, FIRST)
    if visible:
        for offset, value in ((0x10, -3), (0x14, 17), (0x18, 0), (0x20, neighbor),
                              (0x28, WALL_ID), (0x2c, SECTOR_BASE + 40 * neighbor),
                              (0x3c, WALL_BASE + 32 * WALL_ID)):
            pack_into('<i', frame, offset, value)
    actual = tuple(unpack('<h', cpu.mem_read(addr, 2))[0] for addr in
                   (PICK_STATE, PICK_SECTOR, PICK_WALL, PICK_TYPE))
    expected = (mode, -1, -5, 9) if picked is None else (1, SECTOR_ID, WALL_ID, picked)
    if actual != expected:
        raise AssertionError(f'Wrong editor pick {actual!r}, expected {expected!r}')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wall scan frame was not initialized as expected')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong wall scan continuation')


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
        (0, 2, 4, 20, -1, None), (1, 0, 4, 20, -1, None),
        (2, 2, 2, 20, -1, None), (1, 2, 9, 60, -1, None),
        (1, 2, FIRST, 20, 3, 1), (2, 2, LAST, 60, 3, 2),
        (2, 2, 4, 40, -1, 0), (1, 2, 4, 40, 3, None),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4635b, 0x7d, 0), (0x4640f, 0x7d, 4),
                 (0x46441, 0x7e, 5), (0x46470, 0x7c, 7))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated wall picking at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
