"""Check one-way portal overtextures, clipping, and editor picking."""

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

FRAME, START, DONE = STACK - 0x74, 0x471ab, 0x47428
WALL, SECTOR, NEIGHBOR = DS + 0x231100, DS + 0x27c428, DS + 0x27c450
ANIMATE, PREPWALL, WALLSCAN = 0x50758, 0x4751e, 0x48586
PIC, Y_SHIFT, ORIENTATION, X_PAN, Y_PAN, SHADE, PAL, VISIBILITY, SCALE, ORIGIN = (
    DS + x for x in (0x289144, 0x289146, 0x286a84, 0x286abc, 0x286ac0,
                     0x286a88, 0x286adc, 0x286ab8, 0x286ab4, 0x286a8c)
)
ANIM, SIZES, HEIGHTS, POWERS, CAMERA_Z, BASE_VIS = (
    DS + x for x in (0x1ed3a0, 0x1e5fe0, 0x1f4020, 0x14031, 0x286ad8, 0x286a9c)
)
TOP, BOTTOM, HITS, OCCLUDERS, OCCLUDED_SCANS, OCCLUSION_TYPE = (
    DS + x for x in (0x19e6e0, 0x1a7ce0, 0x289134, 0x140b1, 0x1d5560, 0x1db5e0)
)
LEFT, RIGHT, WALL_ID, SCAN = 3, 6, 73, 11
INITIAL_CLIPS = ((12, 40), (22, 22), (37, 21), (8, 46))
PICK_STATE, PICK_X, SELECTED_SECTOR, SELECTED_WALL, SELECTED_KIND = (
    DS + x for x in (0x28912a, 0x14187, 0x289124, 0x289128, 0x289122)
)
DWORD = 0xffffffff


def check(memory, active, tile, flags, anim, visibility_byte, prepared, exponent, height, pick_x, mode):
    if active:
        flags |= 32
    frame = bytearray(b'\xb9' * 0x74)
    for offset, value in ((0x18, prepared), (0x1c, 7), (0x20, 9), (0x24, SECTOR), (0x28, WALL_ID), (0x2c, NEIGHBOR),
                          (0x30, LEFT), (0x3c, WALL), (0x40, SCAN)):
        pack_into('<i', frame, offset, value)
    wall, sector = bytearray(32), bytearray(40)
    pack_into('<hhh', wall, 14, flags, 37, tile)
    pack_into('<bBBBBB', wall, 20, -19, 128, 13, 55, 73, 249)
    pack_into('<ii', sector, 4, -421, 211)
    sector[32] = visibility_byte
    safe_tile = tile if 0 <= tile < 4096 else 0
    drawn_tile = safe_tile + (3 if anim else 0)
    camera_z, base_visibility, old_count = -71, -0x182a03c1, 7
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, value in ((FRAME, bytes(frame)), (WALL, bytes(wall)), (SECTOR, bytes(sector))):
        cpu.mem_write(address, value)
    for address, fmt, value in (
        (NEIGHBOR + 4, '<i', 311), (PICK_STATE, '<h', mode), (PICK_X, '<i', pick_x),
        (SELECTED_SECTOR, '<h', -1), (SELECTED_WALL, '<h', -2), (SELECTED_KIND, '<h', 9),
        (ANIM + 4 * safe_tile, '<I', 0x80 if anim else 0x01),
        (SIZES + drawn_tile, '<B', (exponent << 4) | 3),
        (HEIGHTS + 2 * drawn_tile, '<h', height), (POWERS + 4 * exponent, '<i', 1 << exponent),
        (CAMERA_Z, '<i', camera_z), (BASE_VIS, '<i', base_visibility),
        (OCCLUDERS, '<i', old_count), (OCCLUDED_SCANS + 4 * old_count, '<i', -13),
        (OCCLUSION_TYPE + old_count, '<B', 0xfd), (HITS, '<h', 55),
    ):
        cpu.mem_write(address, pack(fmt, value))
    for index, (top, bottom) in enumerate(INITIAL_CLIPS, LEFT):
        cpu.mem_write(TOP + 2 * index, pack('<h', top))
        cpu.mem_write(BOTTOM + 2 * index, pack('<h', bottom))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, RIGHT)
    calls = []

    def stub(emu, address, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        regs = (UC_X86_REG_EAX, UC_X86_REG_EDX)
        if address == WALLSCAN:
            regs += (UC_X86_REG_EBX, UC_X86_REG_ECX)
        values = tuple(emu.reg_read(reg) for reg in regs)
        if address == WALLSCAN:
            values += unpack('<2I', emu.mem_read(sp + 4, 8))
        calls.append((address, values, ret))
        if address == ANIMATE:
            emu.reg_write(UC_X86_REG_EAX, 3)
        emu.reg_write(UC_X86_REG_ESP, sp + (12 if address == WALLSCAN else 4))
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (ANIMATE, PREPWALL, WALLSCAN):
        cpu.hook_add(UC_HOOK_CODE, stub, begin=address, end=address)
    stop = DONE
    cpu.emu_start(START, stop, count=360)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong continuation after wall material')
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wall material changed its caller frame')
    pick = active and mode == 2 and LEFT <= pick_x <= RIGHT
    observed = tuple(unpack('<h', cpu.mem_read(addr, 2))[0] for addr in
                     (PICK_STATE, SELECTED_SECTOR, SELECTED_WALL, SELECTED_KIND))
    if observed != ((1, 7, WALL_ID, 4) if pick else (mode, -1, -2, 9)):
        raise AssertionError('Wrong one-way wall editor selection')
    if not active:
        if calls or cpu.mem_read(OCCLUDERS, 4) != pack('<i', old_count):
            raise AssertionError('Inactive one-way wall changed renderer state')
        return
    expected = []
    if anim:
        expected.append((ANIMATE, (safe_tile, WALL_ID + 16384), 0x47224))
    if prepared == 0:
        expected.append((PREPWALL, (SCAN, WALL), 0x47368))
    expected.append((WALLSCAN, (LEFT, RIGHT, DS+0x1a3e60, DS+0x19f360, DS+0x1a18e0, DS+0x199150), 0x4738b))
    if calls != expected:
        raise AssertionError(f'Wrong one-way wall calls {calls!r}')
    shift = 32 - (exponent + (height != 1 << exponent))
    scale = (55 << ((shift - 19) & 31)) & DWORD
    origin = (((camera_z - (-421 if flags & 4 else 311)) * scale << 8) + (249 << 24)) & DWORD
    if flags & 0x100:
        scale, origin = (-scale) & DWORD, (-origin) & DWORD
    visual = base_visibility
    if visibility_byte:
        visual = (visual * ((visibility_byte + 16) & 255)) >> 4
    for address, fmt, value in (
        (PIC, '<h', drawn_tile), (Y_SHIFT, '<h', shift), (ORIENTATION, '<I', flags & DWORD),
        (X_PAN, '<I', 73), (Y_PAN, '<I', 249), (SHADE, '<i', -19), (PAL, '<I', 128),
        (VISIBILITY, '<I', visual & DWORD), (SCALE, '<I', scale), (ORIGIN, '<I', origin),
        (OCCLUDERS, '<i', old_count + 1), (OCCLUDED_SCANS + 4 * old_count, '<i', SCAN),
        (OCCLUSION_TYPE + old_count, '<B', 0), (HITS, '<h', 52),
    ):
        if cpu.mem_read(address, len(pack(fmt, value))) != pack(fmt, value):
            raise AssertionError(f'Wrong one-way wall state at {address:#x}')
    for index, (top, bottom) in enumerate(INITIAL_CLIPS, LEFT):
        if top <= bottom:
            top, bottom = 1, 0
        if cpu.mem_read(TOP + 2 * index, 2) != pack('<h', top) or cpu.mem_read(BOTTOM + 2 * index, 2) != pack('<h', bottom):
            raise AssertionError(f'Wrong occlusion clips at column {index}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((False, 73, 0, False, 0, 0, 4, 16, LEFT, 2),
             (True, 73, 0, False, 8, 0, 4, 16, RIGHT, 2),
             (True, -1, 0x104, True, 240, 1, 3, 7, LEFT, 0),
             (True, 4096, 4, False, 0, 0, 2, 4, RIGHT + 1, 2))
    for case in cases:
        check(memory, *case)
    mutations = ((0x471bb, 0x8f, 0), (0x4733b, 0x75, 2), (0x473a3, 0x7c, 3),
                 (0x473fa, 0x7d, 1))
    for address, replacement, witness in mutations:
        altered = bytearray(memory)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated one-way wall at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
