"""Watcom 10.5 placements for the input collector."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH = 0x2d51a, 3097
PUBLICS = {
    'inmap': ('collect_map_controls_', 3062,
            '3afbf5655ba8e9f1fad6f427cc75ebcf75f82eb82dd6d4383d6c0f98713059f2'),
    'inlatch': ('collect_button_latches_', 3068,
            '57b0d4da8526f867a21e54a4b44da815ff8fc8cebb719f5fd164970e1f1335f5'),
    'inmotion': ('collect_mouse_motion_', 3055,
            '3b39709fc0e72e1ce47da60007064b07d3c4faac8d01baa6c819245741f8bf5b'),
}
RECORDS = {
    'collect_map_controls_': '016f6d8ea9438f6055d59a4fba03980983efa99f78d4ede6c4cd41c7159dfbc9',
    'collect_button_latches_': 'fd86d5ae94c106ec533f01c089dd697a81b91d38bb6358535f25bbcc3055c277',
    'collect_mouse_motion_': 'c1590d4a54f3445a5865fdd0fa43f1750693aad0ee936197278a1d83889e7c41',
}

# Count of placed bytes and data references in the complete object.
COUNTS = {
    'inmap': (552, 278),
    'inlatch': (122, 277),
    'inmotion': (87, 277),
}

# Each destination starts at a gap between earlier C placements. The
# tuples specify complete compiler instructions, with no changes to jumps.
# The fixture checks the full control flow and the OMF bindings separately.
SCHEDULE = {
    0x000: (('inmap', 0x000, 6),),
    0x013: (('inmap', 0x013, 7),),
    0x2e7: (('inmap', 0x2d6, 22), ('inmap', 0x2ee, 2), ('inmap', 0x2ec, 2), ('inmap', 0x2f0, 1)),
    0x35f: (('inmap', 0x34e, 22),),
    0x413: (('inmap', 0x407, 125),),
    0x499: (('inmap', 0x48d, 29),),
    0x4c7: (('inmap', 0x4bb, 2),),
    0x4d2: (('inmap', 0x4c6, 47),),
    0x5e4: (('inmap', 0x5d8, 59),),
    0x685: (('inmap', 0x679, 3),),
    0x69b: (('inlatch', 0x690, 9), ('inlatch', 0x69b, 4)),
    0x6b1: (('inmap', 0x6a5, 18),),
    0x716: (('inmap', 0x70a, 10),),
    0x734: (('inmap', 0x728, 15),),
    0x785: (('inmotion', 0x772, 21),),
    0x7fb: (('inmotion', 0x7e8, 9),),
    0x82e: (('inmotion', 0x81b, 52),),
    0x874: (('inmap', 0x868, 2),),
    0x885: (('inmap', 0x879, 22), ('inmotion', 0x888, 5)),
    0x8c2: (('inmap', 0x8b8, 5),),
    0x8d1: (('inmap', 0x8c7, 33),),
    0x922: (('inmap', 0x912, 2),),
    0x9b3: (('inmap', 0x9a3, 17),),
    0x9d0: (('inmap', 0x9c0, 44),),
    0xa4c: (('inmap', 0xa2e, 56), ('inlatch', 0xa68, 36)),
    0xae3: (('inlatch', 0xac7, 71),),
    0xb62: (('inlatch', 0xb46, 2),),
    0xc12: (('inmap', 0xbef, 1),),
}


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    earlier = [(raw - base, size) for name, (raw, size) in LEAVES.items()
               if base <= raw < base + LENGTH and not name.startswith('input_run_')]
    if len(earlier) != 82 or sum(n for _, n in earlier) != 2336:
        raise ValueError('Unexpected earlier input collection placements')
    result = []
    missing = list(gaps(earlier, LENGTH, 'input collection'))
    if [start for start, _ in missing] != list(SCHEDULE):
        raise ValueError('Unexpected input collection boundaries')
    for start, count in missing:
        cursor = start
        for owner, offset, size in SCHEDULE[start]:
            result.append((f'input_run_{cursor:03x}_', owner, cursor, offset, size))
            cursor += size
        if cursor != start + count:
            raise ValueError(f'Incomplete input collection gap at {start:#x}')
    return tuple(result)
