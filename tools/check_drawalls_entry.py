"""Verify drawalls bunch initialization and plane clip-mask folding."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, CONTINUE, CLIPPED, WALLMOST = 0x45610, 0x456c8, 0x45cec, 0x5e824
FRAME, BUNCH, SECTOR = STACK - 0x74, 17, 21
UPPER, LOWER = DS + 0x1a3e60, DS + 0x19f360
SAVED_REGS = (UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EDX, UC_X86_REG_ECX, UC_X86_REG_EBX)


def check(memory, scans, mask_pairs, ceiling_flags, floor_flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray((i * 23 + 5) & 255 for i in range(0x74))
    cpu.mem_write(FRAME, bytes(frame))
    record = DS + 0x27c3a0 + SECTOR * 40
    cpu.mem_write(record + 0xc, pack('<HH', ceiling_flags | 0x4100, floor_flags | 0x8300))
    cpu.mem_write(DS + 0x1d7560 + 2 * BUNCH, pack('<h', scans[0]))
    cpu.mem_write(DS + 0x1dbde0 + 2 * scans[0], pack('<h', SECTOR))
    for i, scan in enumerate(scans):
        next_scan = scans[i+1] if i+1 < len(scans) else -1
        cpu.mem_write(DS + 0x1d8560 + 2 * scan, pack('<h', next_scan))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, BUNCH)
    for i, reg in enumerate(SAVED_REGS):
        value = 0x7c1a3000 + i * 10231
        cpu.reg_write(reg, value)
        pack_into('<I', frame, 0x5c + i * 4, value)

    calls = []

    def stub_wallmost(emu, addr, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        args = tuple(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        index = len(calls)
        if index >= len(scans) * 2:
            raise AssertionError('Extra wallmost call')
        calls.append((sp, ret, args))
        emu.reg_write(UC_X86_REG_EAX, 0xab13cd00 | mask_pairs[index // 2][index % 2])
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, stub_wallmost, begin=WALLMOST, end=WALLMOST)
    for stop in (CONTINUE, CLIPPED):
        cpu.hook_add(UC_HOOK_CODE, lambda instance, *_: instance.emu_stop(), begin=stop, end=stop)
    cpu.emu_start(ENTRY, 0, count=450)

    expect_calls = []
    ceiling_mask = floor_mask = 255
    for i, scan in enumerate(scans):
        expect_calls += [(FRAME-4, 0x45671, (UPPER, scan, SECTOR, 0)),
                         (FRAME-4, 0x45692, (LOWER, scan, SECTOR, 1))]
        ceiling_mask &= mask_pairs[i][0]
        floor_mask &= mask_pairs[i][1]
    for offset, value in ((0, BUNCH), (0x1c, SECTOR), (0x24, record), (0x40, -1)):
        pack_into('<I', frame, offset, value & 0xffffffff)
    frame[0x48], frame[0x4c], frame[0x54], frame[0x58] = floor_mask, floor_flags, ceiling_mask, ceiling_flags
    expected_end = CLIPPED if ceiling_mask & 3 == 3 else CONTINUE
    if calls != expect_calls:
        raise AssertionError(f'Wrong wallmost calls: {calls!r}')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong bunch setup, plane masks, or saved registers')
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (expected_end, FRAME):
        raise AssertionError('Wrong bunch plane continuation')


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
        ((13,), ((3, 9),), 0x81, 0x12),
        ((20, 8), ((0x85, 0x99), (0x0f, 0x55)), 0x06, 0x25),
        ((2, 12, 29, 6), ((0x7f, 0x7c), (0xd3, 0xf8), (0x2f, 0x68), (0x83, 0x83)), 0x8b, 0xc7),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4567d, 0x08, 1), (0x45696, 0x08, 2), (0x456c3, 0x85, 0))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated drawalls entry at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
