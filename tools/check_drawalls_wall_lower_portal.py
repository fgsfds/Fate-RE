"""Check lower portal clipping, floor profiles, and lower-wall picking."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME, START, LOWER_TEXTURE = STACK - 0x74, 0x46c0a, 0x46df1
WALL, OWN, NEXT = DS + 0x231100, DS + 0x27c428, DS + 0x27c450
TOP, BOTTOM, OWN_TOP, OWN_BOTTOM, PROJECTED, SAMPLES = (
    DS + x for x in (0x19e6e0, 0x1a7ce0, 0x1a3e60, 0x19f360, 0x19aa60, 0x1a8960)
)
HITS, USED, COUNT, ORDER, KIND, OFFSET = (
    DS + x for x in (0x289134, 0x28914e, 0x140b1, 0x1d5560, 0x1db5e0, 0x1da560)
)
PICK_STATE, PICK_X, PICK_Y, PICK_SECTOR, PICK_WALL, PICK_KIND = (
    DS + x for x in (0x28912a, 0x14187, 0x2863cc, 0x289124, 0x289128, 0x289122)
)
WALLMOST, FINISH, COPY = 0x5e824, 0x471ab, 0x47191
SCAN, NEIGHBOR, SECTOR, WALL_ID, OPPOSITE, LEFT, RIGHT = 13, 17, 2, 31, 47, 4, 7
CLIPS = ((9, 30, 15), (12, 15, 9), (41, 28, 20), (19, 48, 49))


def check(memory, own_flags, next_flags, floor_z, closed, swap, pick_x, pick_y, mode):
    frame = bytearray(b'\x93' * 0x74)
    for offset, value in ((0x1c, SECTOR), (0x20, NEIGHBOR), (0x24, OWN), (0x28, WALL_ID), (0x2c, NEXT),
                          (0x30, LEFT), (0x3c, WALL), (0x40, SCAN)):
        pack_into('<i', frame, offset, value)
    frame[0x4c], frame[0x50] = own_flags, int(closed)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    for addr, fmt, value in (
        (OWN + 8, '<i', 0), (NEXT + 8, '<i', floor_z), (NEXT + 14, '<h', next_flags),
        (WALL + 10, '<h', OPPOSITE), (WALL + 14, '<h', 2 if swap else 0),
        (HITS, '<h', 55), (USED, '<h', 21), (COUNT, '<i', 6),
        (ORDER + 24, '<i', -1), (KIND + 6, '<B', 19), (OFFSET + 12, '<h', -12),
        (PICK_STATE, '<h', mode), (PICK_X, '<i', pick_x), (PICK_Y, '<i', pick_y),
        (PICK_SECTOR, '<h', -1), (PICK_WALL, '<h', -2), (PICK_KIND, '<h', 9)
    ):
        cpu.mem_write(addr, pack(fmt, value))
    for index, row in enumerate(CLIPS, LEFT):
        for address, value in zip((TOP, BOTTOM, OWN_BOTTOM), row, strict=True):
            cpu.mem_write(address + 2 * index, pack('<h', value))
    original_projection, own_top = (23, 60, 4, 56), (30, 48, 4, 44)
    cpu.mem_write(OWN_TOP + 2 * LEFT, pack('<4h', *own_top))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, RIGHT)
    calls = []

    def projection(emu, _pc, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        args = tuple(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((*args, ret))
        emu.mem_write(PROJECTED + 2 * LEFT, pack('<4h', *original_projection))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, projection, begin=WALLMOST, end=WALLMOST)
    parallax = bool(own_flags & next_flags & 1)
    project = not parallax and (floor_z < 0 or bool((own_flags | next_flags) & 2))
    clip = not parallax and not project
    save = clip and floor_z > 0 and not closed
    stop = LOWER_TEXTURE if project else COPY if save else FINISH
    cpu.emu_start(START, stop, count=250)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong lower portal continuation')
    if calls != ([(PROJECTED, SCAN, NEIGHBOR, 1, 0x46d47)] if project else []):
        raise AssertionError('Wrong lower portal projection operands')
    if project:
        pack_into('<i', frame, 0x44, RIGHT + 1)
    elif save:
        pack_into('<i', frame, 0x44, RIGHT - LEFT + 1)
        regs = tuple(cpu.reg_read(r) for r in (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ECX))
        if regs != (BOTTOM + 2 * LEFT, SAMPLES + 42, 2 * (RIGHT - LEFT + 1)):
            raise AssertionError('Wrong saved lower profile copy operands')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong lower portal frame')
    hits = 55
    for index, (top, bottom, estimate) in enumerate(CLIPS, LEFT):
        if clip and top <= bottom and estimate < bottom:
            bottom = estimate
            hits -= int(top > bottom)
        if unpack('<h', cpu.mem_read(BOTTOM + 2 * index, 2))[0] != bottom:
            raise AssertionError('Wrong lower clip value')
    for addr, fmt, value in ((HITS, '<h', hits), (COUNT, '<i', 6 + save),
                             (ORDER + 24, '<i', SCAN if save else -1),
                             (KIND + 6, '<B', 2 if save else 19), (OFFSET + 12, '<h', 21 if save else -12)):
        expected = pack(fmt, value)
        if cpu.mem_read(addr, len(expected)) != expected:
            raise AssertionError('Wrong lower profile counters')
    projected = tuple(map(max, original_projection, own_top))
    if project and cpu.mem_read(PROJECTED + 2 * LEFT, 8) != pack('<4h', *projected):
        raise AssertionError('Wrong clamped lower-wall edge')
    pick = project and mode == 2 and LEFT <= pick_x <= RIGHT and pick_y >= projected[pick_x - LEFT]
    expected = (1, SECTOR, OPPOSITE if swap else WALL_ID, 0) if pick else (mode, -1, -2, 9)
    observed = tuple(unpack('<h', cpu.mem_read(addr, 2))[0] for addr in (PICK_STATE, PICK_SECTOR, PICK_WALL, PICK_KIND))
    if expected != observed:
        raise AssertionError('Wrong lower portal editor selection')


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
        (1, 1, 20, False, False, 5, 60, 2), (0, 0, 0, False, False, 5, 60, 2),
        (0, 0, 28, False, False, 5, 60, 2), (0, 0, 28, True, False, 5, 60, 2),
        (0, 0, -14, False, False, 5, 60, 2), (0, 2, 0, False, True, 5, 61, 2),
        (0, 0, -14, False, True, 5, 59, 2), (0, 0, -14, False, True, 3, 90, 2),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x46c3b, 0x8d, 4), (0x46c7e, 0x7e, 2), (0x46d65, 0x7c, 4), (0x46dcc, 0x7f, 5))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted changed lower portal at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
