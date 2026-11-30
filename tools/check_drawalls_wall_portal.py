"""Check the portal gate, masked-wall queue and upper clip update."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

FRAME, START = STACK - 0x74, 0x466cb
WALL, OWN, NEXT = DS + 0x231100, DS + 0x27c428, DS + 0x27c450
MASKS, MASK_QUEUE, HITS, OCCLUDERS, OCCLUDER_SCAN, OCCLUDER_TYPE = (
    DS + x for x in (0x28914c, 0x19b6e0, 0x289134, 0x140b1, 0x1d5560, 0x1db5e0)
)
TOP, BOTTOM, PROJECTION = (DS + x for x in (0x19e6e0, 0x1a7ce0, 0x1a3e60))
SCAN, LEFT, RIGHT = 7, 4, 7
CLIPS = ((9, 30, 15), (12, 15, 17), (41, 28, 47), (19, 48, 12))
UPPER_WALL, NO_UPPER_WALL, RECORD_HEIGHT = 0x46889, 0x46c0a, 0x4681b


def check(memory, own_flags, top, bottom, top_flags, bottom_flags, same_slope, masked):
    frame = bytearray(b'\xb5' * 0x74)
    for offset, value in ((0x24, OWN), (0x2c, NEXT), (0x30, LEFT), (0x3c, WALL), (0x40, SCAN)):
        pack_into('<i', frame, offset, value)
    frame[0x58] = own_flags
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    for address, fmt, value in (
        (WALL + 14, '<h', 16 if masked else 0),
        (OWN + 4, '<i', 0), (NEXT + 4, '<i', top), (NEXT + 8, '<i', bottom),
        (NEXT + 12, '<h', top_flags), (NEXT + 14, '<h', bottom_flags),
        (NEXT + 18, '<h', -5), (NEXT + 26, '<h', -5 if same_slope else 3),
        (MASKS, '<h', 5), (MASK_QUEUE + 10, '<h', -44), (HITS, '<h', 55),
        (OCCLUDERS, '<i', 6), (OCCLUDER_SCAN + 24, '<i', -99), (OCCLUDER_TYPE + 6, '<B', 12),
    ):
        cpu.mem_write(address, pack(fmt, value))
    for index, clips in enumerate(CLIPS, LEFT):
        for address, value in zip((TOP, BOTTOM, PROJECTION), clips, strict=True):
            cpu.mem_write(address + 2 * index, pack('<h', value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, RIGHT)

    closed = top == bottom and (same_slope or not ((top_flags | bottom_flags) & 2))
    clipped = not (own_flags & top_flags & 1) and not (top > 0 or (own_flags | top_flags) & 2)
    if own_flags & top_flags & 1:
        stop = NO_UPPER_WALL
    elif not clipped:
        stop = UPPER_WALL
    elif top == 0 or closed:
        stop = NO_UPPER_WALL
    else:
        stop = RECORD_HEIGHT
    cpu.emu_start(START, stop, count=240)
    frame[0x50] = int(closed)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong portal classification or modified frame')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Unexpected next portal path')
    remaining = 55
    for index, (old_top, old_bottom, projected) in enumerate(CLIPS, LEFT):
        new_top = old_top
        if clipped and old_top <= old_bottom and projected > old_top:
            new_top = projected
            remaining -= int(new_top > old_bottom)
        if unpack('<h', cpu.mem_read(TOP + 2 * index, 2))[0] != new_top:
            raise AssertionError(f'Wrong upper clip at column {index}')
    for address, fmt, value in (
        (MASKS, '<h', 5 + masked), (MASK_QUEUE + 10, '<h', SCAN if masked else -44),
        (HITS, '<h', remaining), (OCCLUDERS, '<i', 6 + closed),
        (OCCLUDER_SCAN + 24, '<i', SCAN if closed else -99), (OCCLUDER_TYPE + 6, '<B', 0 if closed else 12),
    ):
        expected = pack(fmt, value)
        if cpu.mem_read(address, len(expected)) != expected:
            raise AssertionError(f'Wrong portal queue or clip counter at {address:#x}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((0, 0, 0, 0, 0, False, True), (0, -12, -12, 2, 0, True, True),
             (0, -12, -12, 2, 0, False, False), (1, -12, 4, 1, 0, True, False),
             (0, 19, 41, 0, 0, True, False), (0, -17, 41, 0, 0, True, False),
             (0, 0, 21, 0, 0, True, False))
    for case in cases:
        check(memory, *case)
    mutations = ((0x466d9, 0x74, 0), (0x4674a, 0x75, 0), (0x467d2, 0x7e, 5), (0x46787, 0x84, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted changed portal gate at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
