"""Check floor-sprite picking, tile cache, mapping, and raster call ABI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP,
)

START, END, LOAD = 0x50023, 0x4abbe, 0x4bb0d
SCAN_RETURN = 0x50266
OPAQUE, TRANSLUCENT, SCAN = 0x74a50, 0x74bc0, 0x50271
SECTOR, FIRST, LAST = DS + 0x1e4300, 9, 32
SECTOR_ID, OWNER, BASE_VIS, HALF = -78123, 272009, -15791, 160


def i32(value):
    return signed(value, 32)


def check(memory, tile, width, flags, state, mouse, lock, cached, visibility, coefficients):
    cx, cy, rx, ry = coefficients
    side, depth = -19177, 9051
    frame = bytearray((n * 13 + 5) & 255 for n in range(0xc8))
    for off, v in (
        (0x48, LAST), (0x4c, FIRST), (0x60, width), (0x64, flags),
        (0x98, SECTOR_ID), (0xa0, SECTOR), (0xbc, tile), (0xc0, OWNER),
    ):
        pack_into('<I', frame, off, v & MASK)
    picture = signed(tile, 16)
    if not 0 <= picture < 4096:
        picture = 0
    win_x, win_y = mouse
    h0, h1 = 23, 67
    width_shift, height_shift = 5, 7
    texture = DS + 0x150000
    calls = []
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SECTOR + 32, pack('<B', visibility))
    cpu.mem_write(DS + 0x1f8ca0 + picture, pack('<B', lock))
    cpu.mem_write(DS + 0x1e5fe0 + picture, pack('<B', height_shift * 16 + width_shift))
    cpu.mem_write(DS + 0x1ecda0 + (picture >> 3) - 1, b'\x3d\x21\xfd')
    cpu.mem_write(DS + 0x14029, bytes(1 << bit for bit in range(8)))
    cpu.mem_write(DS + 0x1ffca0 + picture * 4, pack('<I', texture if cached else 0))
    for offset, v in (
        (0x14187, win_x), (0x2863cc, win_y), (0x286a98, BASE_VIS), (0x286b08, HALF),
        (0x14031 + 4 * width_shift, 1 << width_shift),
        (0x286abc, side), (0x286ac0, depth), (0x286a80, cx), (0x286a4c, cy),
        (0x286a50, rx), (0x286a58, ry),
    ):
        cpu.mem_write(DS + offset, pack('<i', v))
    if FIRST <= win_x <= LAST:
        cpu.mem_write(DS + 0x19aa60 + win_x * 2, pack('<h', h0))
        cpu.mem_write(DS + 0x1a63e0 + win_x * 2, pack('<h', h1))
    pick = bytearray(range(16))
    pack_into('<h', pick, 10, state)
    cpu.mem_write(DS + 0x289120, bytes(pick))
    cpu.reg_write(UC_X86_REG_ESP, STACK)

    def redirect(emu, target, size, data):
        if target == END:
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        pc = unpack('<I', emu.mem_read(sp, 4))[0]
        a = emu.reg_read(UC_X86_REG_EAX)
        b = emu.reg_read(UC_X86_REG_EDX if target == SCAN else UC_X86_REG_EBX)
        calls.append((target, sp, pc, a, None if target == LOAD else b))
        if target == LOAD:
            emu.mem_write(DS + 0x1ffca0 + picture * 4, pack('<I', texture))
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX)
        if target in (LOAD, SCAN):
            regs += (UC_X86_REG_ESI, UC_X86_REG_EDI)
        for reg in regs:
            emu.reg_write(reg, 0x85acc000 + reg)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, pc)

    for pc in (END, LOAD, OPAQUE, TRANSLUCENT, SCAN):
        cpu.hook_add(UC_HOOK_CODE, redirect, begin=pc, end=pc)
    cpu.emu_start(START, 0, count=350)

    if state >= 1 and FIRST <= win_x <= LAST and h0 <= win_y <= h1:
        pack_into('<HH', pick, 2, 3, SECTOR_ID & 65535)
        pack_into('<HH', pick, 8, OWNER & 65535, 1)
    vis = i32(BASE_VIS * ((visibility + 16) & 255) >> 4) if visibility else BASE_VIS
    if width != 1 << width_shift:
        width_shift += 1
        cx, cy = (i32(value * width >> width_shift) for value in (cx, cy))
    side_final = -i32((cx * depth + cy * side) >> 6)
    depth_final = -i32((rx * depth + ry * side) >> 6)
    expect_calls = [] if cached else [(LOAD, STACK - 4, 0x500d2, picture, None)]
    target = TRANSLUCENT if flags & 2 else OPAQUE
    expect_calls += [
        (target, STACK - 4, 0x50258 if flags & 2 else 0x5024b, width_shift, height_shift),
        (SCAN, STACK - 4, SCAN_RETURN, FIRST, LAST - 1),
    ]
    pack_into('<i', frame, 4, height_shift)
    pack_into('<i', frame, 0x1c, side)
    for off, v in (
        (0x286a84, flags), (0x286a90, texture), (0x286ab8, vis),
        (0x286abc, side_final), (0x286ac0, depth_final), (0x286a80, (cx - cy) * HALF),
        (0x286a50, (rx - ry) * HALF), (0x286a4c, cy), (0x286a58, ry),
    ):
        if cpu.mem_read(DS + off, 4) != pack('<I', v & MASK):
            raise AssertionError(f'Wrong floor mapping or material field at {off:#x}')
    for addr, content in (
        (STACK, frame), (DS + 0x289120, pick), (DS + 0x289144, pack('<h', picture)),
        (DS + 0x1f8ca0 + picture, pack('<B', 199 if lock < 200 else lock)),
        (DS + 0x1ecda0 + (picture >> 3) - 1, pack('<BBB', 0x3d, 0x21 | (1 << (picture & 7)), 0xfd)),
    ):
        if cpu.mem_read(addr, len(content)) != content:
            raise AssertionError(f'Wrong floor material write or guard at {addr:#x}')
    if calls != expect_calls:
        raise AssertionError(f'Wrong floor raster calls: {calls!r}')
    if cpu.reg_read(UC_X86_REG_EIP) != END or cpu.reg_read(UC_X86_REG_ESP) != STACK + 0xc8:
        raise AssertionError('Wrong floor raster continuation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    basis = (30181, -9311, 57832, 24991)
    cases = (
        (17, 32, 0, 1, (12, 23), 118, True, 0, basis),
        (64, 29, 2, 2, (32, 67), 201, True, 193, basis),
        (-7, 61, 0, 1, (13, 44), 201, False, 241, basis),
        (4096, 32, 0xa4000002, 1, (12, 77), 119, False, 240, basis),
        (4095, 32, 4, 0, (17, 52), 200, True, 0, basis),
        (27, 37, 2, 1, (46, 52), 187, False, 255, (2147483647, -190819, -2147483647, 7191)),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x5002d, 0x7d, 0), (0x500af, 0x75, 2), (0x5023e, 0x74, 1), (0x50260, 0x42, 3))
    for addr, byte, witness in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated floor material at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
