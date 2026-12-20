"""Place complete Watcom 10.5 world sprite passes between existing C runs."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH = 0x4d6ca, 11175
OWNER = 'sprbody'
PUBLICS = {
    'sprbody': ('render_world_sprite_', 11111,
                '5ee4106b30b71e9e3e0b3a5a5d41b41a02f998e8cbf5aaba8cde7d36bec1f4c5'),
    'sprproj': ('render_sprite_projection_', 11181,
                'e6f1a1a405edfd8d35e6bf37511f0cd02f852aad09c41af653cd8f4def25e9b1'),
    'sprclip': ('render_sprite_occlusion_', 11185,
                '952b85433739db5cf27959fd8a98be69c281887177292859c933b451035ba592'),
}
RECORDS = {
    'render_world_sprite_': '8b5604a37c4e0a27346fdea244404323a3ee8543df75d6a9a51f613fef233ad6',
    'render_sprite_projection_': '946dc4c7c6063860c73933a4ad4c0a317e61cd8cdbbb0e7067b27310e4624ca1',
    'render_sprite_occlusion_': '0a7e96cf8e09abc4ebcc0f2eae8350f532d5c31c4d251298a29e14bb1d516870',
}
# Full instruction count and the three byte-clear helper invocations.
COVERAGE = {
    'sprbody': (3027, (0x675, 0x16e4, 0x284d)),
    'sprproj': (3042, (0x68f, 0x171b, 0x288c)),
    'sprclip': (3045, (0x68e, 0x171e, 0x2892)),
}
REFERENCES = {'sprbody': 582, 'sprproj': 587, 'sprclip': 587}
TOTALS = (352, 1510, 1)

# Each row changes the source of subsequent gaps. Offsets are relative
# to the sprite entry. The delta locates the same instruction in the
# compiler public. None leaves an unmodified control transfer in NASM.
# No displacement is rewritten when placing an internal branch.
PASSES = (
    (0x0000, 'sprbody', 0),
    (0x0092, None, 0),
    (0x017f, 'sprbody', 0),
    (0x018b, None, 0),
    (0x019b, 'sprproj', 6),
    (0x01b0, 'sprbody', 0),
    (0x0246, 'sprproj', 6),
    (0x027d, 'sprbody', 0),
    (0x035f, 'sprclip', 10),
    (0x03b5, 'sprbody', 4),
    (0x03c9, 'sprproj', 5),
    (0x03df, 'sprbody', -10),
    (0x0404, 'sprproj', 0),
    (0x041a, 'sprbody', -24),
    (0x0466, None, 0),
    (0x047a, 'sprbody', -24),
    (0x04fe, None, 0),
    (0x0557, 'sprproj', 1),
    (0x066d, None, 0),
    (0x0691, 'sprbody', -25),
    (0x06cb, 'sprproj', 1),
    (0x0795, None, 0),
    (0x07a5, 'sprbody', -23),
    (0x082f, 'sprproj', 1),
    (0x08c4, 'sprbody', -24),
    (0x09b2, 'sprbody', -26),
    (0x09f5, 'sprbody', -22),
    (0x09fc, 'sprbody', -24),
    (0x0a38, 'sprclip', 10),
    (0x0a64, None, 0),
    (0x0a7b, 'sprbody', -16),
    (0x0bb2, None, 0),
    (0x0bce, 'sprbody', -16),
    (0x0c75, None, 0),
    (0x0cd8, 'sprbody', -16),
    (0x0ce0, None, 0),
    (0x0cfa, 'sprbody', -16),
    (0x0d46, None, 0),
    (0x0d7f, 'sprbody', -16),
    (0x0da5, None, 0),
    (0x0dbf, 'sprbody', -16),
    (0x0e0c, None, 0),
    (0x0e43, 'sprbody', -16),
    (0x0e5d, None, 0),
    (0x0e8c, 'sprbody', -16),
    (0x0ea5, 'sprbody', -14),
    (0x0ebe, 'sprbody', -5),
    (0x0efb, 'sprbody', -21),
    (0x0f40, 'sprbody', -14),
    (0x0f6a, 'sprbody', -16),
    (0x12c2, 'sprbody', -23),
    (0x12ec, 'sprproj', 0),
    (0x1351, 'sprbody', -37),
    (0x13a4, 'sprclip', 1),
    (0x1438, None, 0),
    (0x1450, 'sprbody', -42),
    (0x1457, None, 0),
    (0x14f1, 'sprbody', -44),
    (0x14f5, None, 0),
    (0x155a, 'sprbody', -54),
    (0x1562, 'sprproj', -2),
    (0x159b, None, 0),
    (0x15a1, 'sprbody', -56),
    (0x167a, 'sprproj', -2),
    (0x16fd, None, 0),
    (0x1720, 'sprbody', -57),
    (0x175a, 'sprproj', -2),
    (0x17e9, 'sprclip', 1),
    (0x188b, 'sprbody', -64),
    (0x1a1b, 'sprbody', -60),
    (0x1a91, 'sprbody', -50),
    (0x1ab6, 'sprbody', -60),
    (0x1ad2, 'sprbody', -58),
    (0x1ae7, 'sprbody', -62),
    (0x1b40, 'sprbody', -59),
    (0x1b4b, 'sprclip', 10),
    (0x1b67, 'sprbody', -59),
    (0x1c04, 'sprbody', -61),
    (0x1c0d, None, 0),
    (0x1c17, 'sprbody', -61),
    (0x1c20, None, 0),
    (0x1c34, 'sprbody', -63),
    (0x1c7b, 'sprbody', -54),
    (0x1c92, 'sprbody', -56),
    (0x1c9b, None, 0),
    (0x1ca5, 'sprbody', -56),
    (0x1cae, None, 0),
    (0x1cc2, 'sprbody', -58),
    (0x1e8b, 'sprproj', 6),
    (0x1f2d, 'sprbody', -58),
    (0x1ffc, 'sprproj', 6),
    (0x2024, 'sprbody', -58),
    (0x2190, None, 0),
    (0x21be, 'sprbody', -58),
    (0x2330, 'sprclip', 10),
    (0x2376, 'sprbody', -58),
    (0x2867, None, 0),
    (0x288a, 'sprbody', -58),
    (0x2963, 'sprbody', -60),
    (0x29e5, 'sprproj', 5),
    (0x2a73, 'sprbody', -61),
    (0x2aa6, None, 0),
    (0x2ab4, 'sprbody', -61),
    (0x2aed, 'sprbody', -63),
    (0x2b18, 'sprbody', -61),
    (0x2b74, 'sprbody', -64),
    (0x2ba2, 'sprproj', 6),
)


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    prior = [(raw - base, length) for name, (raw, length) in LEAVES.items()
             if name.startswith('drawsprite_') and base <= raw < base + LENGTH]
    if len(prior) != 1001 or sum(n for _, n in prior) != 9456:
        raise ValueError('Unexpected world sprite placement inventory')

    result = []
    index = 0
    limits = [start for start, _, _ in PASSES] + [LENGTH]
    if limits[0] != 0 or limits != sorted(set(limits)):
        raise ValueError('Invalid sprite pass ordering')
    for start, size in gaps(prior, LENGTH, 'world sprite'):
        end = start + size
        while start < end:
            if limits[index + 1] == start:
                index += 1
            _, unit, delta = PASSES[index]
            stop = min(end, limits[index + 1])
            if stop <= start:
                raise ValueError('Sprite pass boundary is inside an older C run')
            if unit is not None:
                if start + delta < 0 or stop + delta > PUBLICS[unit][1]:
                    raise ValueError('Sprite run outside compiler public')
                result.append((f'world_sprite_pass_{start:04x}_', unit, start, start + delta, stop - start))
            start = stop
    if len(result) != TOTALS[0] or sum(row[-1] for row in result) != TOTALS[1]:
        raise ValueError('Unexpected world sprite coverage')
    return tuple(result)
