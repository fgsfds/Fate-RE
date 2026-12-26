"""Check sprite teleport calls, coordinate history and automap visibility."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from standalone_fixture import verify_standalone

DATA = {'_sprite': 0x2040a0, '_sprite_old_positions': 0x20a2c,
        '_sprite_visibility': 0x1ecfa0, '_show_2d_sectors': 0x1ec6a0}
COUNTS = {'_sprite': 2, '_sprite_old_positions': 1, '_sprite_visibility': 3, '_show_2d_sectors': 1}
DEST, CHANGE = 0x2e7f7, 0x50bc3
CALLS = {'resolve_teleport_destination_': DEST, 'changespritesect_': CHANGE}
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
STACK, STOP = 0x3e0000, 0x3ff000


def exercise(code, entry, slot, sector, shown, old_bit):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(entry, code)
    sprite = 0x80000 + DATA['_sprite'] + slot * 44
    previous = 0x80000 + DATA['_sprite_old_positions'] + slot * 12
    sectors = 0x80000 + DATA['_show_2d_sectors'] + (sector >> 3)
    sprites = 0x80000 + DATA['_sprite_visibility'] + (slot >> 3)
    sector_mask, sprite_mask = 1 << (sector & 7), 1 << (slot & 7)
    visible = (0x5a & ~sprite_mask) | (sprite_mask if old_bit else 0)
    map_byte = (0xa5 & ~sector_mask) | (sector_mask if shown else 0)
    coords = pack('<iii', -100 - slot, 0x12345678, -0x80000000 + slot)
    before = bytearray(b'\x64' * 44)
    before[24:26] = pack('<h', 23)
    cpu.mem_write(sprite - 1, b'\x67' + before + b'\x76')
    cpu.mem_write(previous - 1, b'\x43' * 14)
    cpu.mem_write(sectors - 1, bytes([35, map_byte, 57]))
    cpu.mem_write(sprites - 1, bytes([43, visible, 61]))
    cpu.mem_write(STACK, pack('<I', STOP) + b'\x3c' * 16)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 0xaa550000 | slot)
    for i, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0xabab0001 + i)
    calls = []

    def invoke(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack('<I', emu.mem_read(sp, 4))
        calls.append(address)
        if address == DEST:
            assert calls == [DEST]
            assert [emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX,
                                             UC_X86_REG_ECX)] == [sprite, sprite+4, sprite+8, sprite+28]
            local, = unpack('<I', emu.mem_read(sp + 4, 4))
            assert sp + 8 <= local < STACK and emu.mem_read(local, 2) == pack('<h', 23)
            emu.mem_write(sprite, coords)
            emu.mem_write(sprite + 28, pack('<h', 1792))
            emu.mem_write(local, pack('<h', sector))
            sp += 4
        else:
            assert calls == [DEST, CHANGE]
            assert emu.reg_read(UC_X86_REG_EAX) == slot and emu.reg_read(UC_X86_REG_EDX) == sector
            assert emu.mem_read(previous - 1, 14) == b'\x43' + coords + b'\x43'
            assert emu.mem_read(sprite + 24, 2) == pack('<h', 23)
            assert emu.mem_read(sprites, 1)[0] == visible
            emu.mem_write(sprite + 24, pack('<h', sector))
        for reg in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX):
            emu.reg_write(reg, 0xabcdef00)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in CALLS.values():
        cpu.hook_add(UC_HOOK_CODE, invoke, begin=address, end=address)
    cpu.emu_start(entry, STOP, count=128)
    assert calls == [DEST, CHANGE] and cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.mem_read(STACK + 4, 16) == b'\x3c' * 16
    assert all(cpu.reg_read(reg) == 0xabab0001 + i for i, reg in enumerate(SAVED))
    before[:12], before[24:26], before[28:30] = coords, pack('<h', sector), pack('<h', 1792)
    assert cpu.mem_read(sprite - 1, 46) == b'\x67' + before + b'\x76'
    assert cpu.mem_read(previous - 1, 14) == b'\x43' + coords + b'\x43'
    assert cpu.mem_read(sectors - 1, 3) == bytes([35, map_byte, 57])
    expected = visible | sprite_mask if shown else visible & ~sprite_mask
    assert cpu.mem_read(sprites - 1, 3) == bytes([43, expected, 61])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    bodies = verify_standalone(args.executable.read_bytes(), args.object.read_bytes(),
                               'teleport_sprite_', 0x2e9ec, 182, offsets=DATA, counts=COUNTS,
                               functions=CALLS, calls=list(CALLS), private=0x360000)
    for body, base in bodies:
        for slot, sector in ((0, 1023), (7, 8), (8, 7), (123, 65), (4095, 0)):
            for target in (False, True):
                for initial in (False, True):
                    exercise(body, base, slot, sector, target, initial)
    print('PASS: 182 bytes, 7 LE pointers, 20 sprite teleport scenarios per image')
