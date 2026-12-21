"""Check turn smoothing in the player frame and through a private Watcom CALL."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP

import bind_player_turn as turn
from check_player_geometry import ADDR, CALLER, DS, FRAME, INITIAL, PRIVATE, REG, load
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations


ENTRY, END = turn.OWNER_BOUNDS
RING = DS + 0x85258
VECTORS = tuple(product((0, 15), (-128, -1, 0, 1, 127), (0, 15, 16),
                        (0, 256, 0xfffffeff, 0xffff0100)))


def replay(code, private, cases=VECTORS):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    origin = PRIVATE + 3 if private else ENTRY
    start, stop = (CALLER, CALLER + 5) if private else (ENTRY, END)
    cpu.mem_write(PRIVATE if private else ENTRY, code)
    cpu.mem_write(CALLER, b'\xe8' + pack('<i', PRIVATE - CALLER - 5))
    visited = set()

    def observe(uc, pc, size, data):
        if origin <= pc < origin + 200:
            assert uc.reg_read(REG['esp']) == FRAME
            visited.add(pc - origin)

    cpu.hook_add(UC_HOOK_CODE, observe)
    for player, direction, cursor, buttons in cases:
        # Guard both ends of the player and history arrays. Large samples
        # distinguish signed 16-bit accumulation from full-width averaging.
        inputs = bytearray(b'\x91' * 80)
        pack_into('<b', inputs, player * 5 + 2, direction)
        angle = 2046 if direction > 0 else 1
        angles = bytearray(b'\x74' * 32)
        pack_into('<h', angles, player * 2, angle)
        sample = (32765 if buttons >> 16 else 29) * (1 if direction > 0 else -1)
        history = [sample - (i % 3) for i in range(17)]
        ring = pack('<h17h', cursor, *history)
        stack = bytearray(b'\xda' * 28)
        pack_into('<I', stack, 8, player)
        pack_into('<I', stack, 24, buttons)
        for address, data in ((ADDR['inputs'], inputs), (ADDR['angles'], angles),
                              (RING, ring), (FRAME, stack)):
            cpu.mem_write(address - 8, b'<' * 8 + bytes(data) + b'>' * 8)
        initial = dict(INITIAL, edx=player, esi=0xabcd0000 | player, esp=FRAME + (16 if private else 0))
        for name, value in initial.items():
            cpu.reg_write(REG[name], value)

        cpu.emu_start(start, stop, count=260)
        assert cpu.reg_read(UC_X86_REG_EIP) == stop
        assert cpu.reg_read(REG['esp']) == FRAME + (28 if private else 0)
        for name in ('esi', 'ebp'):
            assert cpu.reg_read(REG[name]) == initial[name]
        if private:
            for name in ('ebx', 'ecx', 'edx'):
                assert cpu.reg_read(REG[name]) == initial[name]
            pack_into('<4I', stack, 0, player, initial['ecx'], initial['ebx'], stop)
        if direction:
            cursor = (cursor + 1) % 17
            speed = 50 if buttons & 256 else 30
            history[cursor] = speed if direction > 0 else -speed
            total = (sum(history) + 32768) % 65536 - 32768
            quotient = (abs(total) // 17) * (-1 if total < 0 else 1)
            pack_into('<h', angles, player * 2, (angle + quotient) % 2048)
        else:
            history = [0] * 17
        for address, data in ((ADDR['inputs'], inputs), (ADDR['angles'], angles),
                              (RING, pack('<h17h', cursor, *history)), (FRAME, stack)):
            assert cpu.mem_read(address - 8, len(data) + 16) == b'<' * 8 + bytes(data) + b'>' * 8, (
                hex(address), player, direction, cursor, buttons)
    return visited


def check(exe, obj):
    body, refs = turn.bind_section(obj, 'player_turn_phase', ENTRY, {})
    assert body == exe[ENTRY + 0x25600:END + 0x25600]
    assert len(refs) == 11 and refs[max(refs)] == RING - DS
    verify_leaf_relocations(body, refs, read_le_fixups(exe)['pointers'], ENTRY)
    code, fields = bind_leaf_details(obj, turn.PUBLICS[0], turn.DATA, address=PRIVATE)
    assert code[3:-6] == body and fields == {i + 3: value for i, value in refs.items()}
    placed = load(body, {i: DS + v for i, v in refs.items()})
    standalone = load(code, {i: DS + v for i, v in fields.items()})
    starts = {pc - ENTRY for pc in turn.MODEL['owner_boundaries'][:-1]}
    assert len(starts) == 58
    assert replay(placed, False) == replay(standalone, True) == starts
    for at, before, after in ((0x2b, 1, 2), (0x53, 16, 15), (0x88, 17, 16),
                              (0xb1, 7, 3), (0xc6, 0x7e, 0x7c)):
        broken = bytearray(placed)
        assert broken[at] == before
        broken[at] = after
        try:
            replay(bytes(broken), False)
        except AssertionError:
            continue
        raise AssertionError(f'turn fixture accepted change at {at:#x}')
    print(f'PASS {len(VECTORS)} cases per entry, 58 instructions, 11 LE sites, 5 mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('obj', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.obj.read_bytes())
