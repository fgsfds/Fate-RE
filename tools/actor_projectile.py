"""Full Watcom inputs and instruction boundaries for the actor sprite switch.

Each alternate uses the same ABI and source. The map selects whole
instructions from those objects. Data references and external calls
come from their symbolic FIXUPP records.
"""
BASE, SIZE = 0x129e4, 24
ENTRY, LENGTH = BASE + SIZE, 1817
OWNER = 'actshot'
PUBLICS = {
    'actshot': ('activate_sprite_at_position_', 1817,
                 'a967d0f47c95f13915c867288cbacfad7dc878d355ae4ad1f67864e33171a539'),
    'apaim': ('actor_aim_', 1817,
               'bc8820c863e20da231ab2dfd51787b1639464c58642546d5ad2496fd17c352b4'),
    'apfloor': ('actor_origin_', 1813,
                 '9c53dcc1d9c4f37402158999af217db42ec6e9886689e591072ca7e4fc67cb65'),
    'apcall': ('actor_calls_', 1839,
                '78849290c98143026cc50063e53609295c130ae8fea55f08f0fde5760562e51a'),
}
RECORDS = {
    'activate_sprite_at_position_': '6e8bb3d92a67c28a1231f4ae4f8dc31633b3779cbea470f5621efc2bd246466c',
    'actor_aim_': '6e8bb3d92a67c28a1231f4ae4f8dc31633b3779cbea470f5621efc2bd246466c',
    'actor_origin_': '4d25d405fab8e4105b6647f72610b2061247d420e361fa39983aefa94ae02217',
    'actor_calls_': '5aefb4537c5bbcb828d49ce6f91ef8f48cb042b1e8f26ba2860318c0824d1be2',
}
PREFIXES = {
    'activate_sprite_at_position_': '50650cdc04af47bc9a31f8ca427acdb1307641d145715b495a9dbd8991b9696d',
    'actor_aim_': '50650cdc04af47bc9a31f8ca427acdb1307641d145715b495a9dbd8991b9696d',
    'actor_origin_': '5356d3501af453cd21301f48fb7acfa09b1c12ccd753ea3409a189aaff103866',
    'actor_calls_': '7fd2f38a7c6eeb8f722be23978585a5590a70dd125494adaefd7b439210dd614',
}


def bind(blob):
    from switch_context import bind_prefix
    return bind_prefix(blob, PUBLICS[OWNER][0], BASE, SIZE)


# Function offset, compiler offset and object. The next offset ends the run.
BLOCKS = (
    (0, 0, 'apaim'),
    (55, 55, 'apfloor'),
    (107, 107, 'apaim'),
    (111, 111, 'apfloor'),
    (185, 185, 'apcall'),
    (215, 215, 'apfloor'),
    (219, 219, 'apcall'),
    (231, 231, 'actshot'),
    (235, 219, 'actshot'),
    (239, 239, 'actshot'),
    (251, 251, 'apaim'),
    (426, 422, 'actshot'),
    (431, 431, 'apfloor'),
    (437, 437, 'apcall'),
    (445, 445, 'apaim'),
    (454, 454, 'apcall'),
    (460, 460, 'actshot'),
    (521, 521, 'apcall'),
    (533, 533, 'apaim'),
    (588, 588, 'apfloor'),
    (595, 595, 'actshot'),
    (662, 662, 'apaim'),
    (673, 673, 'actshot'),
    (687, 690, 'apcall'),
    (731, 729, 'apfloor'),
    (816, 816, 'apaim'),
    (841, 841, 'actshot'),
    (855, 855, 'apaim'),
    (868, 868, 'actshot'),
    (910, 916, 'apcall'),
    (922, 922, 'apaim'),
    (977, 975, 'apfloor'),
    (984, 984, 'actshot'),
    (1051, 1051, 'apaim'),
    (1062, 1062, 'actshot'),
    (1144, 1153, 'apcall'),
    (1156, 1156, 'apaim'),
    (1211, 1209, 'apfloor'),
    (1218, 1218, 'actshot'),
    (1297, 1313, 'apcall'),
    (1309, 1307, 'apfloor'),
    (1394, 1394, 'apaim'),
    (1419, 1419, 'actshot'),
    (1433, 1433, 'apaim'),
    (1446, 1446, 'actshot'),
    (1504, 1523, 'apcall'),
    (1548, 1548, 'apaim'),
    (1635, 1631, 'apfloor'),
    (1651, 1651, 'actshot'),
    (1670, 1670, 'apaim'),
    (1683, 1683, 'actshot'),
    (1759, 1759, 'apaim'),
)


def placements():
    for i, (start, offset, unit) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'actor_shot_{start:03x}_', unit, start, offset, end - start
