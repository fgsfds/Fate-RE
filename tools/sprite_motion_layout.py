"""Complete the sprite movement routine using three more Watcom C builds."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH = 0x197f8, 1157
PUBLICS = {
    'mvlimit': ('movement_limits_', 1160,
            '46039c864a5f0080135d92bc582cd23df1a94de084ef520cf528e575bedc0137'),
    'mvprobe': ('movement_probes_', 1155,
            '141bec800ba16d1b743b505bd25d5a8a5ef21779020d18842d6db1efe0a25c68'),
    'mvturn': ('movement_turn_', 1163,
            '31ba71b7e71a4f99717b04ec3a6a80d7ba96cc2d9d2e95f62f21e7dc4ed5ced6'),
}
RECORDS = {
    'movement_limits_': 'dc1370e1f5332085f2c199d15d9d9472e76b52a5f6be514b5ed6233bb9b84a07',
    'movement_probes_': 'a3e9a1bf42c9ace6088bacf783ee9e1fd039710f3b7fec77a89569d8169cb000',
    'movement_turn_': '7190052199d87d03a234adfff84ca58dd5f69fe4e828b316f67fd95a09f373ad',
}

# Destination offset -> whole-instruction runs (object, source offset, size).
# At 0x012 the probe pass supplies the complete multiply and indexed load,
# including the two register bytes previously spliced into other C code.
# At 0x0e1 the compiler schedules the Y delta before absolute_long. That
# helper touches only EAX and flags, and the subsequent comparison sets
# flags again. The four random calls and all turn branches are also checked
# as one uninterrupted sequence in the full mvturn build.
SCHEDULE = {
    0x012: (('mvprobe', 0x00f, 11),),
    0x031: (('mvlimit', 0x034, 6),),
    0x039: (('mvprobe', 0x03f, 4), ('mvlimit', 0x03a, 3), ('mvlimit', 0x047, 2), ('mvlimit', 0x045, 2)),
    0x093: (('mvprobe', 0x098, 4),),
    0x0a7: (('mvlimit', 0x0af, 4),),
    0x0b1: (('mvlimit', 0x0b7, 2),),
    0x0b6: (('mvlimit', 0x0bb, 2),),
    0x0bf: (('mvlimit', 0x0c7, 2),),
    0x0ca: (('mvlimit', 0x0d2, 2),),
    0x0cf: (('mvlimit', 0x0df, 2), ('mvlimit', 0x0d7, 4)),
    0x0e1: (('mvlimit', 0x0e1, 2),),
    0x0e5: (('mvlimit', 0x0ed, 2),),
    0x0f0: (('mvlimit', 0x0f8, 5),),
    0x121: (('mvlimit', 0x129, 4),),
    0x127: (('mvlimit', 0x12f, 2),),
    0x12e: (('mvlimit', 0x136, 9),),
    0x13b: (('mvlimit', 0x143, 4),),
    0x142: (('mvlimit', 0x14a, 2),),
    0x149: (('mvlimit', 0x151, 9),),
    0x16f: (('mvprobe', 0x172, 24),),
    0x1cf: (('mvprobe', 0x1ce, 2), ('mvprobe', 0x1e3, 3), ('mvprobe', 0x1db, 2)),
    0x1da: (('mvprobe', 0x1d2, 2),),
    0x1e9: (('mvprobe', 0x1eb, 16),),
    0x1fa: (('mvprobe', 0x1fc, 3),),
    0x215: (('mvprobe', 0x217, 4),),
    0x24f: (('mvprobe', 0x243, 2),),
    0x261: (('mvprobe', 0x260, 2), ('mvprobe', 0x275, 3), ('mvprobe', 0x26d, 2), ('mvprobe', 0x262, 2)),
    0x26c: (('mvprobe', 0x264, 2),),
    0x284: (('mvprobe', 0x286, 2),),
    0x28a: (('mvlimit', 0x29a, 3),),
    0x28e: (('mvlimit', 0x29e, 8),),
    0x29a: (('mvlimit', 0x2aa, 2),),
    0x2a8: (('mvturn', 0x2b4, 2),),
    0x2b5: (('mvturn', 0x2c1, 2),),
    0x2c2: (('mvturn', 0x2ce, 2),),
    0x2ce: (('mvturn', 0x2da, 2), ('mvturn', 0x2dc, 8)),
    0x312: (('mvprobe', 0x315, 7),),
    0x31e: (('mvprobe', 0x321, 17),),
    0x331: (('mvprobe', 0x334, 1),),
    0x337: (('mvprobe', 0x33a, 2),),
    0x348: (('mvprobe', 0x34b, 4),),
    0x360: (('mvprobe', 0x367, 3), ('mvprobe', 0x363, 4), ('mvturn', 0x370, 10)),
}


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    earlier = [(raw - base, size) for name, (raw, size) in LEAVES.items()
               if base <= raw < base + LENGTH and not name.startswith('motion_run_')]
    if len(earlier) != 117 or sum(n for _, n in earlier) != 920:
        raise ValueError('Unexpected earlier sprite motion placements')
    result = []
    for start, count in gaps(earlier, LENGTH, 'sprite motion'):
        cursor = start
        for owner, offset, size in SCHEDULE[start]:
            result.append((f'motion_run_{cursor:03x}_', owner, cursor, offset, size))
            cursor += size
        if cursor != start + count:
            raise ValueError(f'Incomplete sprite motion gap at {start:#x}')
    return tuple(result)
