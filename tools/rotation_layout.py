"""Fill gaps between the earlier C passes from the complete 10.5 rotation unit."""
from functools import lru_cache

ENTRY, LENGTH = 0x573ac, 7561
OWNER = 'rotpair'
PUBLIC_OFFSETS = {OWNER: 555}
PRECEDING = {OWNER: (('rotatesprite_', 0),)}
PUBLICS = {
    OWNER: ('dorotatesprite_', LENGTH,
            'd0b7e71f5f89c323748b4c4048f6565da54dd5d30009c88027a0e13572343f04'),
}
RECORDS = {
    'dorotatesprite_': 'feb6fe9f2ef4a1525d1a3d5888af57d8a7642366bb37cc383b11c2018b8dbea2',
}


def gaps(spans, size):
    """The complete renderer has identical offsets in the object and image."""
    cursor = 0
    for start, count in sorted(spans):
        if start < cursor or count <= 0 or start + count > size:
            raise ValueError('Invalid rotation placement')
        if cursor < start:
            yield cursor, start - cursor
        cursor = start + count
    if cursor < size:
        yield cursor, size - cursor


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    prior = [(raw - base, length) for name, (raw, length) in LEAVES.items()
             if name.startswith('rotated_sprite_') and base <= raw < base + LENGTH]
    return tuple((f'rotation_pass_{start:04x}_', OWNER, start, start, count)
                 for start, count in gaps(prior, LENGTH))
