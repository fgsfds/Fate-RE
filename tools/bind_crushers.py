"""Bind the 15 adjacent crusher functions with their internal tag switch."""
from hashlib import sha256
from struct import unpack_from

from bind_melee_group import bind_switch_groups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, parsed_leaf_object,
                           parsed_record_digest)

BASE, SIZE = 0x3fccb, 3270
CODE = 'e44315570d0624c6603f14f085dcc5ff45d75d5e4ed145f2da1996df1c5d31eb'
RECORDS = '491d6b791fe684b99b163095c7d8e552ea3f485448bc0be6fa6c16a8c220cf40'
# Each part names its own absolute fields, including the dispatch address.
PARTS = (
    (0, 70, 'is_crush_sector_', None, 3),
    (70, 276, 'clear_crush_bank_', None, 2),
    (276, 336, None, 'compiler-generated jump table', 15),
    (336, 1437, 'init_crush_bank_', None, 19),
    (1437, 1548, 'activate_initial_crushers_', None, 4),
    (1548, 1635, 'find_crush_sector_', None, 3),
    (1635, 1673, 'write_crusher_state_', None, 1),
    (1673, 1711, 'read_crusher_state_', None, 1),
    (1711, 1727, 'is_first_player_sprite_', None, 1),
    (1727, 1897, 'check_crushed_player_', None, 11),
    (1897, 2059, 'check_crushed_sprites_', None, 10),
    (2059, 2148, 'play_crusher_sound_', None, 3),
    (2148, 2285, 'trigger_crusher_on_entry_', None, 6),
    (2285, 2455, 'trigger_tagged_crushers_', None, 6),
    (2455, 2942, 'update_level_effects_', None, 8),
    (2942, SIZE, 'activate_crush_sector_', None, 13),
)
PUBLICS = {name: start for start, _, name, _, _ in PARTS if name}
TABLES = tuple((276 if start == 336 else start, 60 if start == 336 else 0, end, name)
               for start, end, name, _, _ in PARTS if name)


def bind(blob, loaded=False, base=BASE):
    segments, _, names, groups, fixes = parsed_leaf_object(blob)
    if (sha256(segments[1]['data']).hexdigest() != CODE or
            parsed_record_digest(names, groups, fixes) != RECORDS):
        raise ValueError('Crusher CODE or ordered symbolic records differ')
    result = bind_switch_groups(blob, base=base, loaded=loaded, tables=TABLES,
                                data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
    code, data, pointers, calls = result
    if len(code) != SIZE or (len(data), len(pointers), len(calls)) != (90, 16, 53):
        raise ValueError('Crusher group extent or binding counts differ')
    sites = data.keys() | pointers.keys()
    for start, end, name, label, count in PARTS:
        if sum(start <= site <= end - 4 for site in sites) != count:
            raise ValueError(f'Wrong absolute field count for {name or label}')
    # update_level_effects releases its saved bank index, then shares
    # the final six pops and RET with init_crush_bank.
    target = 2942 + unpack_from('<i', code, 2938)[0]
    if (code[2934:2938] != bytes.fromhex('83c404e9') or target != 1430 or
            code[target:1437] != bytes.fromhex('5d5f5e5a595bc3')):
        raise ValueError('Wrong shared crusher return')
    return result
