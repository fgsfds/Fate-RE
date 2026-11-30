"""Check getzrange adjacent-sector queuing and slope updates."""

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

FRAME, START, STOP = STACK - 0xd4, 0x56553, 0x563d2
GETZS, SECTOR, WALL = 0x5e07a, DS + 0x27c3a0, DS + 0x2310a0
QUEUE, COUNT = DS + 0x195f50, DS + 0x28912e
NEIGHBOR, FIRST = 17, 31
OUTPUTS = tuple(FRAME - 0x200 + i * 4 for i in range(4))
DWORD = 0xffffffff


def check(memory, z, ceil_flags, floor_flags, queued, narrow, sample_ceil, sample_floor):
    x1, x2, y = (-180, -120, -20) if narrow else (-160, 160, -20)
    dx = x2 - x1
    frame = bytearray(b'\x99' * 0xb0)
    for offset, value in ((0, z), (4, 0), (8, 0), (0x3c, (-1124 - y) * dx), (0x44, 0), (0x48, FIRST + 1),
                          (0x4c, -1124), (0x50, 1124), (0x54, 1124), (0x58, -1124), (0x5c, 0),
                          (0x68, FIRST), (0x6c, 0), (0x70, x1), (0x74, NEIGHBOR)):
        pack_into('<i', frame, offset, value)
    pack_into('<4I', frame, 0x98, *OUTPUTS)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for addr, data in ((FRAME, bytes(frame)), (QUEUE, pack('<3h', 4, NEIGHBOR if queued else 10, -3)),
                       (COUNT, pack('<h', 2)), (OUTPUTS[0], pack('<4i', -900, 1, 1500, 1)),
                       (SECTOR + 40 * NEIGHBOR + 4, pack('<2i2h', -2000, 2000, ceil_flags, floor_flags))):
        cpu.mem_write(addr, data)
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_EBP, WALL + 32 * FIRST),
                       (UC_X86_REG_EAX, SECTOR + 40 * NEIGHBOR), (UC_X86_REG_ECX, y), (UC_X86_REG_EDX, dx),
                       (UC_X86_REG_EDI, x2), (UC_X86_REG_ESI, y)):
        cpu.reg_write(reg, value & DWORD)
    calls = []

    def slope(emu, _pc, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, floor = unpack('<2I', emu.mem_read(sp, 8))
        args = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        calls.append((*args, floor, ret))
        emu.mem_write(args[-1], pack('<i', sample_ceil))
        emu.mem_write(floor, pack('<i', sample_floor))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, slope, begin=GETZS, end=GETZS)
    cpu.emu_start(START, STOP, count=260)
    regs = (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP), cpu.reg_read(UC_X86_REG_EBP))
    if regs != (STOP, FRAME, WALL + 32 * (FIRST + 1)):
        raise AssertionError('Wrong nested sector and wall traversal')
    allowed = bool((ceil_flags & 1 or z > -1232) and (floor_flags & 1 or z < 1232))
    add = allowed and not queued
    if unpack('<h', cpu.mem_read(COUNT, 2))[0] != 2 + add:
        raise AssertionError('Wrong neighbor queue count')
    if unpack('<3h', cpu.mem_read(QUEUE, 6)) != (4, NEIGHBOR if queued else 10, NEIGHBOR if add else -3):
        raise AssertionError('Wrong neighbor queue contents')
    sampled = allowed and not narrow
    expected = [(NEIGHBOR, 0, 0, FRAME + 0x2c, FRAME + 0x28, 0x566a6)] if sampled else []
    if calls != expected:
        raise AssertionError(f'Wrong neighboring slope call {calls!r}')
    pick_ceil = sampled and sample_ceil > -900
    pick_floor = sampled and sample_floor < 1500
    outputs = (sample_ceil if pick_ceil else -900, NEIGHBOR + 0x4000 if pick_ceil else 1,
               sample_floor if pick_floor else 1500, NEIGHBOR + 0x4000 if pick_floor else 1)
    if unpack('<4i', cpu.mem_read(OUTPUTS[0], 16)) != outputs:
        raise AssertionError('Wrong refined range outputs')
    if unpack('<2i', cpu.mem_read(FRAME + 0x44, 8)) != (1, FIRST + 1):
        raise AssertionError('Wrong sector cursor')
    if unpack('<i', cpu.mem_read(FRAME + 0x68, 4))[0] != FIRST + 1:
        raise AssertionError('Wrong wall cursor')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((0, 0, 0, False, False, -700, 1400), (0, 0, 0, True, False, -999, 1600),
             (-1400, 0, 0, False, False, -700, 1400), (1400, 0, 0, False, False, -700, 1400),
             (-1400, 1, 0, True, False, -700, 1600), (1400, 0, 1, False, False, -999, 1400),
             (0, 0, 0, False, True, -700, 1400))
    for case in cases:
        check(memory, *case)
    mutations = ((0x56578, 0x8f, 0), (0x565bc, 0x75, 0), (0x5660d, 0x8d, 0), (0x566b3, 0x7f, 0))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated adjacent-sector path at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
