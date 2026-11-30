"""Check ceiling-profile capacity, edge projection, and upper-wall picking."""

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

FRAME = STACK - 0x74
CLIPPED_TOP, SAMPLES, PROJECTED_TOP, LOWER_EDGE = (
    DS + addr for addr in (0x19e6e0, 0x1a8960, 0x1a63e0, 0x19f360)
)
MASK_COUNT, OCCLUDERS, OFFSETS, TYPES, SCANS = (
    DS + addr for addr in (0x28914e, 0x140b1, 0x1da560, 0x1db5e0, 0x1d5560)
)
PICK_STATE, PICK_X, PICK_Y, PICK_SECTOR, PICK_WALL, PICK_KIND = (
    DS + addr for addr in (0x28912a, 0x14187, 0x2863cc, 0x289124, 0x289128, 0x289122)
)
LEFT, RIGHT, SCAN, NEIGHBOR, SECTOR, WALL = 4, 7, 13, 17, 5, 31
WALLMOST = 0x5e824


def fixture(memory, right):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(b'\x93' * 0x74)
    for offset, value in ((0x1c, SECTOR), (0x20, NEIGHBOR), (0x28, WALL), (0x30, LEFT), (0x40, SCAN)):
        pack_into('<i', frame, offset, value)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, right)
    return cpu, frame


def execute(cpu, start, stop):
    cpu.emu_start(start, stop, count=150)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong portal profile continuation')


def check_profile(memory, used, count):
    cpu, frame = fixture(memory, LEFT + count - 1)
    old = 4
    for addr, fmt, value in ((MASK_COUNT, '<h', used), (OCCLUDERS, '<i', old),
                             (OFFSETS + 2 * old, '<h', -19), (TYPES + old, '<B', 6),
                             (SCANS + 4 * old, '<i', -7)):
        cpu.mem_write(addr, pack(fmt, value))
    fits = used + count < 51200
    execute(cpu, 0x4681b, 0x46bf0 if fits else 0x46c0a)
    pack_into('<i', frame, 0x44, count)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Unexpected portal profile frame')
    for addr, fmt, value in ((OCCLUDERS, '<i', old + fits), (OFFSETS + 2 * old, '<h', used if fits else -19),
                             (TYPES + old, '<B', 1 if fits else 6), (SCANS + 4 * old, '<i', SCAN if fits else -7)):
        data = pack(fmt, value)
        if cpu.mem_read(addr, len(data)) != data:
            raise AssertionError('Wrong saved portal profile record')
    if fits:
        regs = (cpu.reg_read(UC_X86_REG_ESI), cpu.reg_read(UC_X86_REG_EDI), cpu.reg_read(UC_X86_REG_ECX))
        if regs != (CLIPPED_TOP + 2 * LEFT, SAMPLES + 2 * used, 2 * count):
            raise AssertionError('Wrong portal profile copy operands')


def check_projection(memory, mode, x, y, picked):
    cpu, frame = fixture(memory, RIGHT)
    projected, lower = (23, 60, 4, 56), (30, 48, 4, 44)
    cpu.mem_write(LOWER_EDGE + 2 * LEFT, pack('<4h', *lower))
    for addr, fmt, value in ((PICK_STATE, '<h', mode), (PICK_X, '<i', x), (PICK_Y, '<i', y),
                             (PICK_SECTOR, '<h', -1), (PICK_WALL, '<h', -2), (PICK_KIND, '<h', 9)):
        cpu.mem_write(addr, pack(fmt, value))
    calls = []

    def wallmost(emu, _pc, _size, _data):
        args = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((*args, ret))
        emu.mem_write(PROJECTED_TOP + 2 * LEFT, pack('<4h', *projected))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, wallmost, begin=WALLMOST, end=WALLMOST)
    execute(cpu, 0x46889, 0x46928)
    if calls != [(PROJECTED_TOP, SCAN, NEIGHBOR, 0, 0x4689d)]:
        raise AssertionError('Wrong portal ceiling projection call')
    if unpack('<4h', cpu.mem_read(PROJECTED_TOP + 2 * LEFT, 8)) != tuple(map(min, projected, lower)):
        raise AssertionError('Wrong clamped ceiling edge')
    pack_into('<i', frame, 0x44, RIGHT + 1)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Unexpected projected ceiling frame')
    regs = tuple(unpack('<h', cpu.mem_read(addr, 2))[0] for addr in (PICK_STATE, PICK_SECTOR, PICK_WALL, PICK_KIND))
    if regs != ((1, SECTOR, WALL, 0) if picked else (mode, -1, -2, 9)):
        raise AssertionError('Wrong projected upper wall pick')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    profile = ((32, 4), (32767, 18433))
    projection = ((0, 5, 40, False), (2, 3, 3, False), (2, 8, 3, False),
                  (2, 5, 48, True), (2, 5, 49, False))
    for case in profile:
        check_profile(memory, *case)
    for case in projection:
        check_projection(memory, *case)
    mutations = ((0x46833, 0, check_profile, profile[0]), (0x468bb, 0x7f, check_projection, projection[0]),
                 (0x468eb, 0x7d, check_projection, projection[3]))
    for address, replacement, check, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *witness)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted changed portal profile at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(profile) + len(projection), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
