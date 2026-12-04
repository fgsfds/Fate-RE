"""Check the getzrange outputs, base slope call, bounds and first sector."""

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
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME, START, NO_SECTOR, WALL_LOOP = STACK - 0xd4, 0x56302, 0x56e84, 0x56418
OUTPUTS = tuple(FRAME - 0x200 + i * 4 for i in range(4))
GET_ZS, CLIP_SECTORS, CLIP_COUNT, SECTORS, WALLS = (
    0x5e07a, DS + 0x195f50, DS + 0x28912e, DS + 0x27c3a0, DS + 0x2310a0
)
FIRST, WALL_COUNT, DWORD = 27, 9, 0xffffffff


def check(memory, sector, x, y, distance):
    frame = bytearray(b'\xa7' * 0xb0)
    pack_into('<3I', frame, 0, 37, y & DWORD, x & DWORD)
    pack_into('<5I', frame, 0x98, *OUTPUTS, distance)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(OUTPUTS[0], b'\xdb' * 16)
    cpu.mem_write(CLIP_SECTORS, pack('<h', -83))
    cpu.mem_write(CLIP_COUNT, pack('<h', 5))
    neighbor = 31 if sector == 7 else -1
    if sector >= 0:
        cpu.mem_write(WALLS + 32 * FIRST + 12, pack('<h', neighbor))
        cpu.mem_write(SECTORS + 40 * sector, pack('<hh', FIRST, WALL_COUNT))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ECX, 0xabe30000 | (sector & 65535))
    calls = []

    def slope(emu, _pc, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, floor = unpack('<2I', emu.mem_read(sp, 8))
        regs = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        calls.append((*regs, floor, sp, ret))
        emu.mem_write(regs[-1], pack('<i', -900 + sector))
        emu.mem_write(floor, pack('<i', 1200 + sector))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, slope, begin=GET_ZS, end=GET_ZS)
    stop = NO_SECTOR if sector < 0 else WALL_LOOP
    cpu.emu_start(START, stop, count=120)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong getzrange initial continuation')
    if sector < 0:
        expected_output = (-2147483648, -1, 2147483647, -1)
        expected_calls, expected_clip = [], (-83, 5)
    else:
        expected_output = (-900 + sector, sector + 0x4000, 1200 + sector, sector + 0x4000)
        expected_calls = [(sector, x & DWORD, y & DWORD, OUTPUTS[0], OUTPUTS[2], FRAME - 8, 0x5639f)]
        expected_clip = (sector, 1)
        margin = (distance + 1025) & DWORD
        for offset, value in ((0x44, 0), (0x48, FIRST + WALL_COUNT), (0x4c, x - margin),
                              (0x50, x + margin), (0x54, y + margin), (0x58, y - margin),
                              (0x68, FIRST), (0x74, neighbor), (0x78, margin)):
            pack_into('<I', frame, offset, value & DWORD)
        if cpu.reg_read(UC_X86_REG_EBP) != WALLS + 32 * FIRST:
            raise AssertionError('Wrong initial getzrange wall pointer')
    actual_clip = tuple(unpack('<h', cpu.mem_read(addr, 2))[0] for addr in (CLIP_SECTORS, CLIP_COUNT))
    if calls != expected_calls or actual_clip != expected_clip:
        raise AssertionError('Wrong getzrange slope arguments or sector queue')
    if unpack('<4i', cpu.mem_read(OUTPUTS[0], 16)) != expected_output:
        raise AssertionError('Wrong getzrange outputs')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong getzrange frame')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((-1, 20, 37, 40), (-108, -409, 201, 0), (7, -419, 83, 0),
             (19, 0x7fff0f12, -0x71104208, 0x7fffffff))
    for case in cases:
        check(memory, *case)
    mutations = ((0x56307, 0x7c, 0), (0x5634a, 2, 2), (0x563d5, 0x48, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated getzrange setup at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
