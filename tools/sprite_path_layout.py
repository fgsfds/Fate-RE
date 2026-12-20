"""Recover all waypoint-selection gaps from complete Watcom C functions."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH = 0x19c7d, 834
PUBLICS = {
    'pathtarg': ('select_sprite_path_target_', 838,
            'f397707d288914a53af74908e49311692bd69a85d9ecd226862205c0c45257c9'),
    'ptrace': ('trace_sprite_target_', 834,
            '0608a4c5862437813ebf05c8e35d5a8f9594fbe99023898661b0471dda7a61f3'),
    'preload': ('reload_trace_sector_', 849,
            '979591f5d6d369c6dd2e3d100c3073657cd225e2238d34a614a1af3c8aa20e6a'),
    'pcache': ('cache_sprite_target_', 836,
            'd0c32322a58e7ce7aa4e65dc35eef56bd867b9cd0d57fe2bdd43b7f3b5b08f23'),
}
RECORDS = {
    'select_sprite_path_target_': 'd2171bdbe4b0c5060eddd6b25bc214a6e393c72c29bee4de2f09509a74f90d30',
    'trace_sprite_target_': '15ee61ade2d3189ecf668f34df783316194f0eac084df183970e9f8a238505d6',
    'reload_trace_sector_': '15772e1cdb14d0c259a66a0d8080f0dca55eacf4ff7c6ad5ce9f62af4768b04b',
    'cache_sprite_target_': 'a2872eaa1420324403531ffa3339292a2bac981a19cda4f4a716b765a8dd0f20',
}

# Offsets relative to each public. The main trace pass supplies the
# same-offset runs. Watcom schedules some independent loads earlier or
# later, including the two reads after three pushed visibility arguments.
# All loader and call operands are taken from the objects' OMF records.
SCHEDULE = {
    0x015: (('pathtarg', 0x006, 2), ('pathtarg', 0x01b, 4)),
    0x04c: (('pcache', 0x04c, 4), ('ptrace', 0x050, 5)),
    0x08a: (('preload', 0x080, 4),),
    0x091: (('pathtarg', 0x090, 7), ('pathtarg', 0x09e, 4)),
    0x0f2: (('ptrace', 0x0ee, 6),),
    0x280: (('ptrace', 0x27e, 4),),
    0x29e: (('preload', 0x29e, 4),),
    0x2a4: (('ptrace', 0x2ad, 1),),
    0x2a9: (('pathtarg', 0x2a7, 7),),
    0x2b4: (('pathtarg', 0x2ae, 2),),
    0x2de: (('pcache', 0x2e0, 6),),
    0x2e7: (('pcache', 0x2e9, 14),),
    0x31a: (('pcache', 0x31c, 5),),
    0x327: (('pcache', 0x329, 13),),
}


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    earlier = [(raw - base, size) for name, (raw, size) in LEAVES.items()
               if base <= raw < base + LENGTH and not name.startswith('waypoint_run_')]
    if len(earlier) != 43 or sum(n for _, n in earlier) != 668:
        raise ValueError('Unexpected earlier sprite path placements')
    result = []
    for start, count in gaps(earlier, LENGTH, 'sprite path'):
        cursor = start
        for owner, offset, size in SCHEDULE.get(start, (('ptrace', start, count),)):
            result.append((f'waypoint_run_{cursor:03x}_', owner, cursor, offset, size))
            cursor += size
        if cursor != start + count:
            raise ValueError(f'Incomplete sprite path gap at {start:#x}')
    return tuple(result)
