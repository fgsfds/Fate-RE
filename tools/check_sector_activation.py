"""Check registered-sector lookup, the dispatch frame and the common exit."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_HOOK_CODE, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EIP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)


ENTRY, LOOKUP_END, DISPATCH, CLEANUP = 0x28710, 0x287bd, 0x288e7, 0x2930d
CEILING, ACTIVATE, FLOOR = 0x289d2, 0x28a46, 0x28bd8
STACK, STOP = 0x3ff000, 0x3fff00
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
CASES = ((0, (), 16), (1, (3, 5), 16), (0, (7,), 16),
         (2, (2, 6, 7), -3), (3, (5, 7, 7), 22))
SOUND_TAGS = (6, 7, 8, 16, 61, 62, 63, 71, 72, 73, 81, 82, 83, 161, 162, 163)
SOUND_CASES = tuple((board, (1, 7), kind, active) for board in (5, 6)
                    for kind in SOUND_TAGS for active in (0, 1))
BOUNDARIES = tuple((6, (7,), tag) for tag in (5, 9, 15, 17, 60, 64, 70, 74, 80, 84, 160, 164))


ICON_CASES = tuple((board, (7,), kind, 0, 0x34, 1 << slot)
                   for board in (6, 7) for kind in SOUND_TAGS[4:] for slot in range(3))
QUIET_CASES = tuple((5, (7,), kind, 1, 2, 7) for kind in SOUND_TAGS)
ALL_CASES = CASES + SOUND_CASES + BOUNDARIES + ICON_CASES + QUIET_CASES


def run_case(m, board, ids, kind, active=0, tag=0x34, icons=0):
    events = []

    def record(cpu, address, size, user_data):
        value = cpu.reg_read(UC_X86_REG_EAX)
        if address == FUNCTION_ADDRESSES['play_sound_']:
            events.append(('play', value, cpu.reg_read(UC_X86_REG_EDX),
                           cpu.reg_read(UC_X86_REG_EBX), cpu.reg_read(UC_X86_REG_ECX)))
        else:
            events.append(('item', value))

    for symbol in ('play_sound_', 'select_item_'):
        address = FUNCTION_ADDRESSES[symbol]
        m.mem_write(address, bytes([0xc3]))
        m.hook_add(UC_HOOK_CODE, record, begin=address, end=address)
    m.mem_write(DS + 0x2038, pack('<3h', *(icons >> i & 1 for i in range(3))))
    m.mem_write(DS + 0x7f87e, pack('<b', board))
    m.mem_write(DS + 0x7aa3c + board * 2, pack('<h', len(ids)))
    sector = DS + 0x27c3a0 + 40 * 7
    m.mem_write(sector, pack('<hh', 320, 9))
    m.mem_write(sector + 34, pack('<hH', kind, 0xab00 | tag))
    for i, value in enumerate(ids, 1):
        m.mem_write(DS + 0x7639c + board * 128 + i * 4, pack('<hh', value, active if value == 7 else 1 - active))
        m.mem_write(DS + 0x7499c + board * 256 + i * 8, pack('<ii', -9000 - i, 8000 + i))
    m.mem_write(STACK, pack('<I', STOP))
    m.reg_write(UC_X86_REG_ESP, STACK)
    m.reg_write(UC_X86_REG_EAX, 7)
    for i, reg in enumerate(SAVED):
        m.reg_write(reg, 0x123400 + i)
    m.emu_start(ENTRY, LOOKUP_END if 7 in ids else STOP, count=500)
    if 7 in ids:
        index = ids.index(7) + 1
        assert m.reg_read(UC_X86_REG_EIP) == LOOKUP_END
        assert m.reg_read(UC_X86_REG_ESP) == STACK - 80
        frame = unpack('<14i', m.mem_read(STACK - 80, 56))
        assert frame[0] == 7 and frame[2:4] == (8000 + index, -9000 - index)
        assert frame[10:] == (329, 320, tag, index)
        assert m.reg_read(UC_X86_REG_EDI) == kind & 0xffffffff
        assert m.reg_read(UC_X86_REG_EBX) == index
        assert m.reg_read(UC_X86_REG_EAX) == 8000 + index
        assert m.reg_read(UC_X86_REG_EDX) == board * 256 + index * 8
        assert m.reg_read(UC_X86_REG_ESI) == 329
        # Unrecognized tags bypass the sound assignment.
        previous = m.reg_read(UC_X86_REG_ECX)
        m.emu_start(LOOKUP_END, DISPATCH, count=80)
        assert m.reg_read(UC_X86_REG_EIP) == DISPATCH
        sound = 115 + active + 2 * (board > 5) if kind in SOUND_TAGS else previous
        assert m.reg_read(UC_X86_REG_ECX) == sound
        assert m.reg_read(UC_X86_REG_EDI) == kind & 0xffffffff
        assert unpack('<14i', m.mem_read(STACK - 80, 56)) == frame
        m.emu_start(DISPATCH, CEILING, count=80)
        assert m.reg_read(UC_X86_REG_EIP) == CEILING
        expected = []
        if kind in SOUND_TAGS:
            slot = kind % 10 - 1 if kind >= 61 else None
            if slot is not None and not icons & (1 << slot):
                expected = [('item', 24 if slot == 2 and board == 7 else 15 + slot)]
            elif slot is not None or tag != 2:
                expected = [('play', sound, (-9000 - index) & 0xffffffff, 8000 + index, 2)]
        assert events == expected, (board, kind, tag, icons, events, expected)
        assert m.reg_read(UC_X86_REG_ESP) == STACK - 80
        ceiling = kind in (6, 8) or (kind in (61, 62, 63, 81, 82, 83)
                                    and icons & (1 << (kind % 10 - 1)))
        target = ACTIVATE if ceiling else FLOOR
        # Trap both destinations so a wrong path cannot execute a handler.
        for boundary in (ACTIVATE, FLOOR):
            m.hook_add(UC_HOOK_CODE, lambda cpu, *_: cpu.emu_stop(), begin=boundary, end=boundary)
        m.emu_start(CEILING, STOP, count=18)
        assert m.reg_read(UC_X86_REG_EIP) == target
        m.emu_start(CLEANUP, STOP, count=12)
    assert m.reg_read(UC_X86_REG_EIP) == STOP
    assert m.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(m.reg_read(reg) == 0x123400 + i for i, reg in enumerate(SAVED))


def check(executable, obj, tail):
    original = image(executable)
    symbol = 'activate_sector_'
    raw, size = LEAVES[symbol]
    assert ENTRY + size == ACTIVATE
    code, bindings = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == size and code == executable[raw:raw + size]
    verify_leaf_relocations(code, bindings, read_le_fixups(executable)['pointers'], ENTRY)
    assert len(tail) == 2257 and tail == executable[raw + size:raw + size + len(tail)]
    data = {name: DS + addr for name, addr in DATA_OFFSETS.items()}
    restored, _ = bind_leaf_details(obj, symbol, data, address=ENTRY, functions=FUNCTION_ADDRESSES)
    for source in (original[ENTRY:ACTIVATE], restored):
        for case in ALL_CASES:
            machine = Uc(UC_ARCH_X86, UC_MODE_32)
            machine.mem_map(0x10000, 0x3f0000)
            machine.mem_write(0x10000, original[0x10000:])
            machine.mem_write(ENTRY, source)
            run_case(machine, *case)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'obj', 'tail'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.obj.read_bytes(), args.tail.read_bytes())
    print(f'PASS: {len(ALL_CASES)} sector cases per image')
