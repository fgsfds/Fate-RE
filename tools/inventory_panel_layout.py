"""Watcom 10.5 placements for the inventory grid and item transfers."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH = 0x11628, 2102
PUBLICS = {
    'ivpanel': ('draw_inventory_panel_', 2086,
            '0148003a907747c68c464271f63f7ff3dd701d5f1fc82f6debb2b7b958c3a618'),
    'ivaction': ('inventory_panel_actions_', 2105,
            '8f1aa4dfe30780b1b8da7c54927ede89436c85cb2f5717e6cb24dbec229b3143'),
    'ivcells': ('inventory_panel_cells_', 2100,
            '9ff21f5c0ba208ef39820b964ce0808db51b3fd3ac5e14ada3acaf7064ae44db'),
    'ivgroups': ('inventory_panel_groups_', 2083,
            '3e5226bd8de8f31cf043d7dbf99112592cac467b5c135d4a9def2247c40bbdd1'),
    'ivmasks': ('inventory_panel_masks_', 2104,
            'ca942d2d6151fdaacf3c7831e93069c38707c74d94d4b09b3f66b9e75dea0edb'),
    'ivarrows': ('inventory_panel_arrows_', 2110,
            '33845a082a11c1f8fc85b4fd307a543a6abdad65966b755209590b570080917d'),
}
RECORDS = {
    'draw_inventory_panel_': '48d586c36792f382dd3fe16747f11de06ce47eb547879442fabc53787e67d5ac',
    'inventory_panel_actions_': '5a8ffa8367d49177c6804860689739c7e813ad784755c8199ec76331d9295f2d',
    'inventory_panel_cells_': '0f2fcd85aa08d2cd9c33a784d66455e8758ed770bd31b1567909a98496b20ec4',
    'inventory_panel_groups_': '63ad80a777c31a42574a943cc31e460c629fa4ef04a1f9a588540d2cc9a4fc9c',
    'inventory_panel_masks_': '20a15cf6948df293d94bc82245ed4f4437a25e6bdebfb0b38f589a2f69d80b50',
    'inventory_panel_arrows_': '613218a4f90ddc71cdf31b1ef4359afef72b0ef008d0aeba6d9a76d85220d7ee',
}

# Count of placed bytes and data references in the complete object.
COUNTS = {
    'ivpanel': (21, 83),
    'ivaction': (134, 84),
    'ivcells': (56, 83),
    'ivgroups': (8, 82),
    'ivmasks': (18, 84),
    'ivarrows': (17, 84),
}

# Each destination starts at a gap between earlier C placements. The
# tuples specify complete compiler instructions, with no changes to jumps.
# The fixture checks the full control flow and the OMF bindings separately.
SCHEDULE = {
    0x000: (('ivaction', 0x000, 9),),
    0x021: (('ivaction', 0x021, 2),),
    0x046: (('ivaction', 0x046, 5),),
    0x050: (('ivaction', 0x050, 2),),
    0x075: (('ivaction', 0x075, 2),),
    0x07c: (('ivaction', 0x07c, 2),),
    0x0a1: (('ivaction', 0x0a1, 2),),
    0x111: (('ivpanel', 0x115, 2),),
    0x119: (('ivaction', 0x119, 2),),
    0x132: (('ivaction', 0x132, 2),),
    0x156: (('ivcells', 0x15a, 2),),
    0x165: (('ivarrows', 0x165, 2),),
    0x19e: (('ivaction', 0x1a0, 2),),
    0x1cf: (('ivaction', 0x1d1, 2),),
    0x1da: (('ivaction', 0x1dc, 2),),
    0x1de: (('ivaction', 0x1e0, 2),),
    0x1e5: (('ivaction', 0x1e7, 2),),
    0x1ec: (('ivmasks', 0x1f4, 2),),
    0x231: (('ivgroups', 0x23c, 2),),
    0x282: (('ivaction', 0x284, 2),),
    0x28e: (('ivmasks', 0x297, 2),),
    0x2a6: (('ivgroups', 0x2ab, 2),),
    0x2b1: (('ivgroups', 0x2b6, 2),),
    0x2b6: (('ivaction', 0x2bf, 2),),
    0x2c2: (('ivaction', 0x2cb, 2),),
    0x2da: (('ivaction', 0x2e3, 2),),
    0x3af: (('ivarrows', 0x3b2, 2),),
    0x3c8: (('ivarrows', 0x3cb, 2),),
    0x3cf: (('ivcells', 0x3d6, 2),),
    0x3e7: (('ivaction', 0x3e2, 2),),
    0x3f6: (('ivaction', 0x3f1, 2),),
    0x403: (('ivmasks', 0x412, 2),),
    0x40c: (('ivaction', 0x409, 2),),
    0x41a: (('ivgroups', 0x41b, 2),),
    0x431: (('ivpanel', 0x42a, 2),),
    0x438: (('ivaction', 0x437, 2),),
    0x43f: (('ivaction', 0x43e, 2),),
    0x490: (('ivaction', 0x48d, 2),),
    0x51b: (('ivaction', 0x51c, 2), ('ivcells', 0x521, 16)),
    0x54d: (('ivaction', 0x54e, 3), ('ivcells', 0x554, 6)),
    0x59d: (('ivaction', 0x59e, 2),),
    0x5b3: (('ivpanel', 0x5a2, 5),),
    0x5bf: (('ivaction', 0x5c0, 3), ('ivpanel', 0x5b1, 6)),
    0x5cc: (('ivcells', 0x5d0, 5),),
    0x5d9: (('ivaction', 0x5da, 5),),
    0x5f0: (('ivcells', 0x5f2, 6),),
    0x5fa: (('ivaction', 0x5f9, 3), ('ivpanel', 0x5ec, 6), ('ivmasks', 0x602, 3), ('ivarrows', 0x60d, 6), ('ivmasks', 0x60d, 9)),
    0x636: (('ivaction', 0x637, 2),),
    0x63d: (('ivcells', 0x63f, 4),),
    0x67a: (('ivarrows', 0x681, 5),),
    0x688: (('ivaction', 0x68b, 3), ('ivcells', 0x68f, 6)),
    0x69a: (('ivcells', 0x69e, 9), ('ivaction', 0x6a6, 5)),
    0x6ea: (('ivaction', 0x6ed, 14),),
    0x710: (('ivaction', 0x713, 10),),
    0x737: (('ivaction', 0x73a, 20),),
    0x786: (('ivaction', 0x789, 2),),
    0x79f: (('ivaction', 0x7a2, 2),),
}


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    earlier = [(raw - base, size) for name, (raw, size) in LEAVES.items()
               if base <= raw < base + LENGTH and not name.startswith('panel_run_')]
    if len(earlier) != 145 or sum(n for _, n in earlier) != 1848:
        raise ValueError('Unexpected earlier inventory panel placements')
    result = []
    missing = list(gaps(earlier, LENGTH, 'inventory panel'))
    if [start for start, _ in missing] != list(SCHEDULE):
        raise ValueError('Unexpected inventory panel boundaries')
    for start, count in missing:
        cursor = start
        for owner, offset, size in SCHEDULE[start]:
            result.append((f'panel_run_{cursor:03x}_', owner, cursor, offset, size))
            cursor += size
        if cursor != start + count:
            raise ValueError(f'Incomplete inventory panel gap at {start:#x}')
    return tuple(result)
