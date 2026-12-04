"""Check getzrange sprite clip modes, alignment, and face-sprite Z bounds."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

FRAME, START, SKIP, COMMON = STACK - 0xd4, 0x5671e, 0x56e51, 0x56df3
WALL_ALIGNED, FLOOR_ALIGNED = 0x56898, 0x56a1c
SPRITES, SECTORS, HEAD, COUNT, HEIGHT, ANIMATION = (
    DS + x for x in (0x2040a0, 0x195f50, 0x28891e, 0x28912e, 0x1f4020, 0x1ed3a0)
)
SECTOR, SPRITE, TILE = 14, 33, 97
Z, HEIGHT_PIXELS, REPEAT, CLIP_DIST, RANGE = 5000, 8, 16, 4, 20


def check(memory, mode, flags, x, y, offset):
    frame = bytearray(b'\x91' * 0xb0)
    pack_into('<3i', frame, 0, 0, 0, 0)
    pack_into('<i', frame, 0xa8, RANGE)
    frame[0xac] = mode
    sprite = bytearray(44)
    pack_into('<iiihh', sprite, 0, x, y, Z, flags, TILE)
    sprite[0x12], sprite[0x15] = CLIP_DIST, REPEAT
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in ((FRAME, bytes(frame)), (SPRITES + 44 * SPRITE, bytes(sprite)),
                          (SECTORS, pack('<h', SECTOR)), (HEAD + 2 * SECTOR, pack('<h', SPRITE)),
                          (COUNT, pack('<h', 1)), (HEIGHT + 2 * TILE, pack('<h', HEIGHT_PIXELS)),
                          (ANIMATION + 4 * TILE, pack('<I', (offset & 255) << 16))):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    hits = []

    def stop(emu, address, _size, _data):
        hits.append(address)
        emu.emu_stop()

    for address in (SKIP, COMMON, WALL_ALIGNED, FLOOR_ALIGNED):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=260)
    blocks = (mode == 0 and flags & 1) or (mode == 1 and flags & 0x100)
    expected = {0x10: WALL_ALIGNED, 0x20: FLOOR_ALIGNED}.get(flags & 0x30, COMMON) if blocks else SKIP
    if hits != [expected]:
        raise AssertionError(f'Wrong sprite alignment or clip path: {hits!r}')
    regs = (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP), cpu.reg_read(UC_X86_REG_EBP))
    if regs != (expected, FRAME, SPRITES + 44 * SPRITE):
        raise AssertionError('Wrong getzrange sprite address or continuation')
    if tuple(unpack('<i', cpu.mem_read(FRAME + off, 4))[0] for off in (0x68, 0x78, 0x7c)) != (SPRITE, 0, flags):
        raise AssertionError('Wrong getzrange sprite traversal state')
    if not blocks:
        return
    radius = CLIP_DIST * 4 + RANGE + 1
    overlap = not (flags & 0x30) and abs(x) <= radius and abs(y) <= radius
    if cpu.mem_read(FRAME + 0x84, 1)[0] != overlap:
        raise AssertionError('Wrong face-sprite overlap flag')
    if overlap:
        half = HEIGHT_PIXELS * REPEAT * 2
        bottom = Z + (half if flags & 128 else 0) - offset * REPEAT * 4
        if unpack('<2i', cpu.mem_read(FRAME + 0x28, 8)) != (bottom - 2 * half, bottom):
            raise AssertionError('Wrong face-sprite Z bounds')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((0, 0, 0, 0, 0), (1, 1, 0, 0, 0), (2, 0x101, 0, 0, 0),
             (0, 1, 37, -37, 0), (1, 0x180, -7, 16, -5), (0, 1, -38, 0, 0), (0, 1, 0, 38, 0),
             (0, 0x11, 0, 0, 0), (0, 0x21, 0, 0, 0), (0, 0x31, 0, 0, 0))
    for case in cases:
        check(memory, *case)
    mutations = ((0x56761, 0x74, 3), (0x56782, 0x85, 4), (0x567f4, 0x8e, 3),
                 (0x5683b, 0x75, 4), (0x56853, 0x75, 4))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated sprite range at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
