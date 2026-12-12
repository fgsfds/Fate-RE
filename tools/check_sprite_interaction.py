"""Exercise the complete sector pickup loop, including every dispatch case."""
import argparse
from pathlib import Path
from struct import pack, pack_into

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details,
                           verify_leaf_relocations)


ENTRY, LENGTH = 0x2949c, 2104
STACK, STOP = 0x3ff000, 0x3fff00
PLAYER, SECTOR, FIRST = 2, 4, 37
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (*ARGS[2:], reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
CALLEES = ('select_item', 'play_sound', 'adjust_status_value', 'lookup_record_value',
           'remove_listed_sprite')

GRID = {268, 387, 388, 394, 395, 396, 397, 398, 399, 401, 402, 440, 490, 511, 527,
        595, 601, 602, 604, 646}
ANNOUNCED = {442: (21, 6), 458: (21, 6), 474: (21, 6), 548: (11, 10),
             610: (5, 10), 647: (20, 8), 655: (20, 8), 663: (20, 8)}
HEALTH = {603: (250, 6), 608: (250, 10), 638: (150, 9)}
RESTOCK = {1209: (1, 30), 586: (2, 15), 587: (2, 50), 641: (3, 50), 642: (3, 150)}
ENABLE = {564: (1, 5, 8), 556: (2, 25, 2), 611: (2, 25, 2), 613: (3, 50, 3)}
COUNTS = {577: 20, 588: 1, 589: 5}
ICONS = {507: 0, 508: 1, 509: 2, 672: 0, 673: 1, 674: 2}


def data(name):
    return DS + DATA_OFFSETS['_' + name]


def cases():
    # Include gaps between cases and the adjacent tiles on either side.
    for tile in range(267, 1211):
        yield (tile,), {}
    for tile in sorted(GRID | ANNOUNCED.keys()):
        for used in (0, 35, 36):
            yield (tile,), dict(used=used)
    for tile in HEALTH:
        for right in (999, 1000, 1001):
            yield (tile,), dict(right=right)
    for tile in sorted(ENABLE.keys() | RESTOCK.keys()):
        for enabled, stock, selected in ((1, 0, 0), (0, 0, 4), (1, 0, 3), (2, 0, 0),
                                         (1, 4, 0), (0, 65534, -1)):
            yield (tile,), dict(enabled=enabled, stock=stock, selected=selected)
    for dx, dy in ((-500, 11), (-500, 12), (256, -255), (256, -256)):
        yield (590,), dict(dx=dx, dy=dy)
    for dz in (-56, -55, 0, 55, 56):
        yield (590,), dict(dz=dz)
    for tag in (0, 1, 15, 16, 255):
        yield (123,), dict(tag=tag)
    for sector in (-1, 5, 6):
        yield (590,), dict(sector=sector)
    yield (), {}
    yield (590,), dict(hidden=True)
    yield (394, 387, 588), dict(used=35)
    yield (590, 603, 548), dict(used=36)
    yield (577, 589, 588, 578, 0), {}


def expected(tiles, case):
    """Predict the ordered DATA writes and calls independently of the object."""
    events = []

    def store(name, value, size=2, index=0):
        events.append(('store', data(name) + index * size, size, value % (1 << (8 * size))))

    def announce(message, sound):
        events.extend([('select_item', message), ('play_sound', sound, 0, 0, 0)])

    if not (0 <= case.get('sector', SECTOR) < 5) or case.get('hidden'):
        return events
    if abs(case.get('dx', 9)) + abs(case.get('dy', -13)) >= 512 or abs(case.get('dz', 1)) > 55:
        return events

    tag = case.get('tag', 1)
    count, used = 65534, case.get('used', 8)
    enabled, stock, selected = (case.get(key, 0) for key in ('enabled', 'stock', 'selected'))
    for i, tile in enumerate(tiles, FIRST):
        if 1 <= tag <= 15:
            store('interaction_state_729dc', 1, index=tag)
        if tile in GRID or tile in ANNOUNCED:
            if tile in ANNOUNCED:
                announce(*ANNOUNCED[tile])
            events.append(('lookup_record_value', tile))
            if used == 36:
                continue
            store('inventory_grid', tile + 100, index=used)
            used += 1
        elif tile == 590:
            store('status_flag', 1)
            announce(7, 8)
        elif tile in ICONS:
            slot = ICONS[tile]
            store(('left_icon', 'middle_icon', 'right_icon')[slot], 0xa1, 1)
            announce(12 + slot, 6)
        elif tile in HEALTH:
            if case.get('right', 500) >= 1000:
                continue
            amount, message = HEALTH[tile]
            events.append(('adjust_status_value', amount))
            announce(message, 9)
        elif tile == 578:
            store('status_left_tenths', 65530 + 500)
            announce(4, 6)
        elif tile in COUNTS:
            count += COUNTS[tile]
            store('effect_count', count)
            announce(1, 8)
        elif tile in RESTOCK:
            slot, amount = RESTOCK[tile]
            events.append(('select_item', 0))
            if enabled == 1 and stock == 0 and selected < slot:
                store('selected_inventory_slot', slot, 4)
            store('item_stock', stock + amount, index=slot)
            events.append(('play_sound', 8, 0, 0, 0))
        elif tile in ENABLE:
            slot, amount, message = ENABLE[tile]
            if enabled == 0 and selected < slot:
                store('selected_inventory_slot', slot, 4)
            # Slot one stores the count before setting its flag.
            if slot != 1:
                store('item_enabled', 1, index=slot)
            store('item_stock', stock + amount, index=slot)
            if slot == 1:
                store('item_enabled', 1, index=slot)
            announce(message, 8)
        else:
            continue
        events.append(('remove_listed_sprite', i))
    return events


def exercise(memory, code):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(ENTRY, code)
    read, write = cpu.reg_read, cpu.reg_write
    events, visited = [], set()

    def put(ptr, fmt, *values):
        cpu.mem_write(ptr, pack('<' + fmt, *values))

    def capture(machine, access, address, size, value, user):
        events.append(('store', address, size, value % (1 << (8 * size))))

    def call(machine, address, size, name):
        arg = read(ARGS[0])
        if name == 'play_sound':
            events.append((name, *(read(r) for r in ARGS)))
        else:
            events.append((name, arg))
        if name == 'lookup_record_value':
            write(ARGS[0], 0xbeef0000 | (arg + 100))
        elif name == 'remove_listed_sprite':
            # Invalidate the link on deletion. The next sprite must be saved.
            put(data('nextspritesect') + 2 * arg, 'h', -1)

    def instruction(machine, address, size, user):
        visited.add(address)

    cpu.hook_add(UC_HOOK_MEM_WRITE, capture, begin=DS, end=STACK - 512)
    cpu.hook_add(UC_HOOK_CODE, instruction, begin=ENTRY, end=ENTRY + LENGTH - 1)
    for name in CALLEES:
        at = FUNCTION_ADDRESSES[name + '_']
        cpu.mem_write(at, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, call, user_data=name, begin=at, end=at)

    put(data('numsectors'), 'h', 5)
    put(data('player_x') + 4 * PLAYER, 'i', 12003)
    put(data('player_y') + 4 * PLAYER, 'i', -50129)
    put(data('player_z') + 4 * PLAYER, 'i', -100 * 256 + 17)
    count = 0
    for tiles, case in cases():
        sector = case.get('sector', SECTOR)
        put(data('headspritesect') + 2 * SECTOR, 'h', FIRST if tiles else -1)
        for i, tile in enumerate(tiles, FIRST):
            sprite = data('sprite') + 44 * i
            put(data('nextspritesect') + 2 * i, 'h', i + 1 if i + 1 < FIRST + len(tiles) else -1)
            put(data('tilesizy') + 2 * tile, 'h', 35)
            put(sprite, 'iiiHh', 12003 - case.get('dx', 9), -50129 - case.get('dy', -13),
                (-100 + 17 - case.get('dz', 1)) * 256 + 7,
                0x8000 if case.get('hidden') else 0x4000, tile)
            put(sprite + 40, 'H', 0xcd00 | case.get('tag', 1))
        for icon in ('left_icon', 'middle_icon', 'right_icon'):
            put(data(icon), 'B', 0xa0)
        used = case.get('used', 8)
        put(data('inventory_grid'), '36h', *([1] * used + [0] * (36 - used)))
        put(data('interaction_state_729dc'), '16h', *([0] * 16))
        put(data('item_stock'), '8H', *([case.get('stock', 0)] * 8))
        put(data('item_enabled'), '8h', *([case.get('enabled', 0)] * 8))
        put(data('selected_inventory_slot'), 'i', case.get('selected', 0))
        put(data('status_right_tenths'), 'i', case.get('right', 500))
        put(data('status_left_tenths'), 'H', 65530)
        put(data('effect_count'), 'H', 65534)
        put(data('status_flag'), 'h', 0)
        for i, r in enumerate(SAVED):
            write(r, 0xdead0100 + i)
        write(ARGS[0], 0xbeef0000 | PLAYER)
        write(ARGS[1], 0x12340000 | (sector & 65535))
        write(reg.UC_X86_REG_ESP, STACK)
        put(STACK, 'I', STOP)
        events.clear()
        cpu.emu_start(ENTRY, STOP, count=5000)
        assert read(reg.UC_X86_REG_EIP) == STOP and read(reg.UC_X86_REG_ESP) == STACK + 4
        assert all(read(r) == 0xdead0100 + i for i, r in enumerate(SAVED))
        want = expected(tiles, case)
        assert events == want, (tiles, case, events, want)
        count += 1
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, ENTRY))
    assert len(instructions) == 490 and sum(m == 'call' for _, _, m, _ in instructions) == 25
    missed = [(hex(pc), m) for pc, _, m, _ in instructions if pc not in visited]
    assert not missed, missed
    return count


def check(executable, obj):
    memory = image(executable)
    code, refs = bind_leaf_details(obj, 'interact_with_sector_sprites_', DATA_OFFSETS,
                                   address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == LENGTH and len(refs) == 84
    assert code == executable[ENTRY + 0x25600:ENTRY + 0x25600 + LENGTH]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    candidate = bytearray(code)
    for site, target in refs.items():
        pack_into('<I', candidate, site, DS + target)
    original = memory[ENTRY:ENTRY + LENGTH]
    assert candidate == original
    count = exercise(memory, original)
    assert exercise(memory, bytes(candidate)) == count
    print(f'PASS: {count} cases per image, all 490 instructions, ordered writes and calls, '
          f'{LENGTH} bytes, 84 LE references and 25 calls. External functions modeled.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
