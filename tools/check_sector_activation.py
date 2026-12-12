"""Check sector registration, locks, positioned audio and door motion."""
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
from omf_fixups import read_fixups
from sector_activation import ENTRY, LENGTH, PUBLICS, placements
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)


LOOKUP_END, DISPATCH, CLEANUP = 0x287bd, 0x288e7, 0x2930d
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


def run_case(m, board, ids, kind, active=0, tag=0x34, icons=0, *, unit=None):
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
        # Only the private single-object version exchanges these two slots.
        slots = (tag, 320) if unit == 'actsect' else (320, tag)
        assert frame[10:] == (329, *slots, index)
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
        m.emu_start(CLEANUP + (2 if unit == 'actframe' else 0), STOP, count=12)
    assert m.reg_read(UC_X86_REG_EIP) == STOP
    assert m.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(m.reg_read(reg) == 0x123400 + i for i, reg in enumerate(SAVED))


# Test whole invocations in addition to the frame and sound checkpoints.
# A stationary door may start a new animation. An active one reverses
# without adding an entry or calling the positional sound routine.
HEIGHT_CASES = tuple((kind, state) for kind in (6, 7, 8, 61, 72, 83)
                     for state in ('closed', 'open', 'closing', 'opening', 'full', 'locked'))
PANEL_CASES = tuple((kind, state) for kind in (16, 161, 162, 163)
                    for state in ('open-x', 'open-y', 'close-x', 'close-y', 'locked'))


def run_motion(m, kind, state):
    board, index = 6, 2
    slot = DS + 0x7639c + board * 128 + index * 4
    position = DS + 0x7499c + board * 256 + index * 8
    sector = DS + 0x27c3a0 + 40 * 7
    goals, speeds = DS + 0x1b234, DS + 0x1aa34
    walls = DS + 0x2310a0
    center = (-9021, 8065)
    family = kind if kind < 60 else kind // 10
    locked = state == 'locked' and kind >= 60
    moving = state in ('closing', 'opening')
    active = 0 if state in ('closed', 'opening', 'open-x', 'open-y') else 1
    ceiling, floor = (7, 7) if state == 'closed' else (-933, 700)
    middle = (ceiling + floor) >> 1
    stop = (middle, middle) if family == 8 else (floor, ceiling)
    start = (-2800, 5100)
    target = stop if state == 'closing' else start
    m.mem_write(DS + 0x2038, pack('<3h', *(int(not locked and
                (kind < 60 or kind % 10 == i + 1)) for i in range(3))))
    m.mem_write(DS + 0x7f87e, pack('<b', board))
    m.mem_write(DS + 0x7aa3c + 2 * board, pack('<h', index))
    m.mem_write(slot - 4, pack('<4h', 5, 1, 7, active))
    m.mem_write(position, pack('<ii', *center))
    m.mem_write(sector, pack('<hhii', 320, 10, ceiling, floor))
    m.mem_write(sector + 34, pack('<hh', kind, 2))
    m.mem_write(sector + 40 + 4, pack('<ii', *start))
    m.mem_write(goals, pack('<ii', *target))
    m.mem_write(speeds, pack('<ii', 140, -120))
    expected = []
    actual = []
    axes = () if locked else {6: (0,), 7: (1,), 8: (0, 1), 16: ()}[family]
    next_goal = list(target)
    next_speed = [140, -120]
    for axis in axes:
        address = sector + 4 + axis * 4
        expected.append(('lookup', address))
        goal = stop[axis]
        if state in ('closed', 'closing'):
            direction = (-1, 1)[axis]
            expected.append(('neighbor', 7, (floor, ceiling)[axis], direction, direction))
            goal = start[axis]
        if moving:
            next_goal[axis] = goal
            next_speed[axis] = 0
        else:
            expected.append(('animate', address, goal, 48, 48))
            if state != 'full':
                expected.extend([('random',), ('sound', 3968 + 171)])

    if family == 16 and not locked:
        # Two faces, each with a preceding point and three successors.
        # Face 320 wraps back to 329. The middle tags must be ignored.
        axis = int(state.endswith('y'))
        opening = state.startswith('open')
        for face, delta in ((320, -60), (325, 72)):
            corners = (face, 320 + (face - 321) % 10, face + 1, face + 2, face + 3)
            for order, edge in enumerate(corners):
                xy = list(center)
                xy[axis] += (0 if opening else delta) + (0, delta, 0, delta, 2 * delta)[order]
                xy[1 - axis] += -19 if order in (0, 1) else 19
                wall = walls + edge * 32
                m.mem_write(wall, pack('<iih', *xy, 320 + (edge - 319) % 10))
                tag = (6 if kind == 16 else kind - 100) if order == 0 else 0
                if order == 2 and kind >= 160:
                    tag = 61 + kind % 10 % 3
                m.mem_write(wall + 26, pack('<h', tag))
                if order == 4:  # Fixed endpoint of the track.
                    continue
                goal = xy[axis] + (delta if opening else -delta)
                expected.append(('animate', wall + axis * 4, goal, 48, 0))
        expected.extend([('sound', 4032), ('sound', 4160)])

    def intercept(cpu, address, size, symbol):
        a, b, c, d = (cpu.reg_read(reg) for reg in
                      (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        signed = lambda n: n - (1 << 32) if n >> 31 else n
        result = 0
        if symbol == 'getanimationgoal_':
            actual.append(('lookup', a))
            result = (a - sector - 4) // 4 if moving else -1
        elif symbol == 'nextsectorneighborz_':
            actual.append(('neighbor', a, signed(b), signed(c), signed(d)))
            result = 8
        elif symbol == 'setanimation_':
            actual.append(('animate', a, signed(b), c, d))
            result = -1 if state == 'full' else 3
        elif symbol == 'krand_':
            actual.append(('random',))
            result = 0x42ab
        elif symbol == 'play_positioned_sound_':
            y_ptr, follow = unpack('<II', cpu.mem_read(cpu.reg_read(UC_X86_REG_ESP) + 4, 8))
            assert (a, c, follow) == (DS + 0x504, 256, 0)
            assert (d, y_ptr) == (STACK - 68, STACK - 72)
            assert unpack('<ii', cpu.mem_read(y_ptr, 8)) == center[::-1]
            actual.append(('sound', b))
        cpu.reg_write(UC_X86_REG_EAX, result & 0xffffffff)

    for symbol in ('getanimationgoal_', 'nextsectorneighborz_', 'setanimation_', 'krand_',
                   'play_positioned_sound_', 'play_sound_', 'select_item_'):
        address = FUNCTION_ADDRESSES[symbol]
        m.mem_write(address, b'\xc2\x08\x00' if symbol == 'play_positioned_sound_' else b'\xc3')
        m.hook_add(UC_HOOK_CODE, intercept, symbol, begin=address, end=address)
    m.mem_write(STACK, pack('<I', STOP))
    m.reg_write(UC_X86_REG_ESP, STACK)
    m.reg_write(UC_X86_REG_EAX, 7)
    for i, reg in enumerate(SAVED):
        m.reg_write(reg, 0x567800 + i)
    m.emu_start(ENTRY, STOP, count=1500)
    assert m.reg_read(UC_X86_REG_EIP) == STOP
    assert m.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(m.reg_read(reg) == 0x567800 + i for i, reg in enumerate(SAVED))
    assert actual == expected, (kind, state, actual, expected)
    assert m.mem_read(slot + 2, 2) == pack('<h', active if locked else active ^ 1)
    assert m.mem_read(goals, 8) == pack('<ii', *next_goal)
    assert m.mem_read(speeds, 8) == pack('<ii', *next_speed)


def check(executable, build):
    original = image(executable)
    pointers = read_le_fixups(executable)['pointers']
    objects = {name: (build / (name + '.obj')).read_bytes() for name in PUBLICS}
    data = {name: DS + addr for name, addr in DATA_OFFSETS.items()}
    whole = {}
    for name, (public, size, _) in PUBLICS.items():
        blob = objects[name]
        fields = read_fixups(blob)
        assert len(fields) == 170 and sum(f.relative for f in fields) == 29
        code, refs = bind_leaf_details(blob, public, data, address=ENTRY, functions=FUNCTION_ADDRESSES)
        assert len(code) == size and len(refs) == 141
        whole[name] = code

    # Prove every selected block at its original address. Also verify that
    # placing a block has not changed any operand of the loaded whole unit.
    restored = bytearray()
    count = 0
    for symbol, name, start, end in placements():
        raw, size = LEAVES[symbol]
        assert len(restored) == start and start + size == end
        address = ENTRY + start
        blob = objects[name]
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
        assert code == executable[raw:raw + size]
        verify_leaf_relocations(code, refs, pointers, address)
        count += len(refs)
        loaded, _ = bind_leaf_details(blob, symbol, data, address=address, functions=FUNCTION_ADDRESSES)
        assert loaded == whole[name][start:end]
        restored.extend(loaded)
    assert count == 141 and bytes(restored) == original[ENTRY:ENTRY + LENGTH]

    sources = [('reference', original[ENTRY:ENTRY + LENGTH]), ('placed', bytes(restored)), *whole.items()]
    for unit, source in sources:
        for case in ALL_CASES + HEIGHT_CASES + PANEL_CASES:
            machine = Uc(UC_ARCH_X86, UC_MODE_32)
            machine.mem_map(0x10000, 0x3f0000)
            machine.mem_write(0x10000, original[0x10000:])
            machine.mem_write(ENTRY, source)
            if len(case) == 2:
                run_motion(machine, *case)
            else:
                run_case(machine, *case, unit=unit)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
    print(f'PASS: {len(ALL_CASES)} dispatch and {len(HEIGHT_CASES + PANEL_CASES)} motion cases '
          'on the reference, placed function and both complete objects')
