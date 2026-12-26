"""Check the shared sprite templates, interaction state and GAMEDATA consumers."""
from collections import Counter
import argparse
from pathlib import Path

from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, SAVE_FIELD_LAYOUT
from verify_shared_data import check_bindings

DS = 0x2bdc
SIZE = 4112
WORDS = (
    '_weapon_action', '_weapon_animation_state', '_selected_weapon', '_displayed_weapon',
    '_weapon_tile', '_close_hit_tile', '_moving_sprite_count', '_pan_sector_count',
    '_float_sprite_count', '_projectile_count', '_map_x', '_map_scale_or_y', '_map_offset_y',
    '_button_latch_disabled', '_held_sprite', '_map_mode', '_mouse_motion_disabled',
)
TEMPLATES = len(WORDS) * 2
GRID = TEMPLATES + 129 * 31
CURSOR = GRID + 6 * 6 * 2
PUBLICS = [(name, i * 2) for i, name in enumerate(WORDS)] + [
    ('_sprite_templates', TEMPLATES), ('_inventory_grid', GRID),
    ('_cursor_mode', CURSOR), ('_trigger_count', CURSOR + 1), ('_world_tilt', CURSOR + 3),
]
# GET_ICON reads picnum and type. GET_TYPE reads type. Creation starts with
# statnum for insertsprite and then copies the other 18 fields individually.
TEMPLATE_FIELDS = (9, 29, 29, 21, 0, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 15, 17, 19, 23, 25, 27)
SLOT = [(name, 0) for name in (*WORDS, '_inventory_grid', '_cursor_mode', '_trigger_count')]
# The isolated helpers return the final grid address. Their single-byte
# transfers live in svbytes. The complete routines transfer the cursor inline.
HELPER = [(name, 0) for name in (*WORDS, '_inventory_grid', '_inventory_grid', '_trigger_count')]
CONSUMERS = {
    'sprmake': [('_trigger_count', 0)] * 3 + [('_moving_sprite_count', 0)] * 3
               + [('_sprite_templates', off) for off in TEMPLATE_FIELDS],
    'loadslot': SLOT, 'saveslot': SLOT, 'svread': HELPER, 'svwrite': HELPER,
    'svbytes': [('_cursor_mode', 0)] * 3,
}


def verify(exe, blob):
    from verify_animation_defaults import verify_scalars
    result = verify_scalars(exe, blob, 0x9b600 + DS, DS, SIZE, PUBLICS, allow_fills=True)
    for name, offset in PUBLICS:
        if DATA_OFFSETS[name] != DS + offset:
            raise ValueError(f'Unexpected interaction state offset for {name}')
    multi = [(name, DS + i * 2, 2) for i, name in enumerate(WORDS)]
    multi.extend([('_inventory_grid', DS + GRID, 72), ('_trigger_count', DS + CURSOR + 1, 2)])
    for routine in SAVE_FIELD_LAYOUT['routines']:
        transfers = [('_' + r['name'], r['data_offset'], r['size']) for run in routine['runs']
                     for r in run['records'] if DS <= r['data_offset'] < DS + SIZE]
        if transfers != multi:
            raise ValueError('Mismatched GAMEDATA interaction transfers')
    base = 0x80000 + DS
    counts = (12, 12, 5, 20, 32, 12, 16, 8, 10, 13, 15, 15, 8, 21, 17, 19, 7)
    expected = Counter({base + i * 2: n for i, n in enumerate(counts)})
    expected.update(base + TEMPLATES + off for off in TEMPLATE_FIELDS)
    expected.update({base + GRID: 16, base + CURSOR: 7, base + CURSOR + 1: 12, base + CURSOR + 3: 1})
    targets = read_le_fixups(exe)['pointers'].values()
    if Counter(x for x in targets if base <= x < base + SIZE) != expected:
        raise ValueError('Unexpected interaction or template references')
    return result


def check_consumers(build):
    for unit, expected in CONSUMERS.items():
        check_bindings(unit, (build / (unit + '.obj')).read_bytes(), DS, SIZE, PUBLICS, expected)


def check_lookups(exe, code_object, data_object):
    """Exercise first-match semantics, packed fields and the inclusive last slot."""
    from struct import pack, pack_into, unpack_from
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP)
    from check_start_hook import image
    from match_objects import read_object
    from verify_c_leaf import LEAVES, FUNCTION_ADDRESSES, bind_leaf_details

    storage, symbols = read_object(data_object, scalar_size=SIZE)
    payload = storage[symbols[0][0]]['data']
    table = bytes(payload[TEMPLATES:GRID])
    if len(table) != 129 * 31 or table[89 * 31:] != bytes(40 * 31):
        raise ValueError('Unexpected sprite template tail')
    edge = bytearray(table)
    pack_into('<h', edge, 128 * 31 + 9, -32768)
    pack_into('<h', edge, 128 * 31 + 29, -7)
    raw = image(exe)
    report = FUNCTION_ADDRESSES['report_game_error_']
    stack, stop = 0x1efff0, 0x1fff00
    cases = 0
    for symbol, key, error in (('lookup_record_value_', 9, '_record_icon_error'),
                               ('lookup_type_index_', 29, '_record_type_error')):
        start, size = LEAVES[symbol]
        address = start - 0x25600
        data = {name: 0x80000 + DATA_OFFSETS[name] for name in ('_sprite_templates', error)}
        code, _ = bind_leaf_details(code_object, symbol, data, address=address, functions=FUNCTION_ADDRESSES)
        if code != raw[address:address + size]:
            raise ValueError(f'Loaded lookup differs for {symbol}')
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(0, 0x200000)
        uc.mem_write(address, code)
        uc.mem_write(report, b'\xc3')
        errors = []
        uc.hook_add(UC_HOOK_CODE, lambda cpu, *_: errors.append(cpu.reg_read(UC_X86_REG_EAX)),
                    begin=report, end=report)
        for current in (table, bytes(edge)):
            uc.mem_write(data['_sprite_templates'], current)
            first = {}
            for i in range(129):
                value = unpack_from('<h', current, i * 31 + key)[0]
                first.setdefault(value, i if key == 29 else unpack_from('<h', current, i * 31 + 29)[0])
            for value in sorted(set(first) | {-1, 32767}):
                errors.clear()
                uc.mem_write(stack, pack('<I', stop))
                uc.reg_write(UC_X86_REG_ESP, stack)
                uc.reg_write(UC_X86_REG_EAX, value & 0xffffffff)
                uc.emu_start(address, stop, count=4096)
                if (uc.reg_read(UC_X86_REG_EIP) != stop or uc.reg_read(UC_X86_REG_ESP) != stack + 4
                        or uc.reg_read(UC_X86_REG_EAX) != (first.get(value, -1) & 0xffffffff)
                        or errors != ([] if value in first else [data[error]])):
                    raise ValueError(f'Unexpected {symbol} result for {value}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    from verify_remove_listed_sprite import verify as verify_removal
    exe = args.exe.read_bytes()
    data = (args.build / 'sprdefs.obj').read_bytes()
    code = args.build / 'sprmake.obj'
    verify(exe, data)
    check_consumers(args.build)
    verify_removal(args.exe, code)
    cases = check_lookups(exe, code.read_bytes(), data)
    print(f'PASS: {SIZE} interaction bytes, {len(PUBLICS)} publics, '
          f'{sum(map(len, CONSUMERS.values()))} operands and {cases} lookup cases')
