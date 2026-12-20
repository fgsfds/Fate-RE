"""Use the complete polygon clipper between the earlier compiled sections."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH, JUMP = 0x5b230, 3463, 3458
OWNER = 'clpoly'
PUBLICS = {
    OWNER: ('clippoly_', 3464,
            '3c8e971826b5d408564e3b2651da34152c48cacb12de62d92148129c8577b634'),
    'clreturn': ('clip_shared_return_', LENGTH,
                 'b80b9efb9eb98fb1d9bf4386a27692410c7d60853594d91e24a39850ae421ccb'),
}
RECORDS = {
    'clippoly_': '37877e5cb74d00321d961dadaac01fbe4760210513c260bffd63cb02f0220637',
    'clip_shared_return_': 'adf1c5f14a313b780af9c078cc0f0be57a073ac59de4e832a6013e064d43a821',
}


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    prior = [(raw - base, length) for name, (raw, length) in LEAVES.items()
             if name.startswith('clippoly_') and base <= raw < base + LENGTH]
    if len(prior) != 258 or sum(n for _, n in prior) != 2825:
        raise ValueError('Unexpected polygon clipping placements')
    parts = [(f'clip_edge_{start:04x}_', OWNER, start, start, count)
             for start, count in gaps(prior, JUMP, 'polygon clipper')]
    # Keep the normal compiler-generated ADD ESP. Use just the symbolic
    # jump into the ceiling sprite routine from the second complete build.
    parts.append(('clip_polygon_restore_', 'clreturn', JUMP, JUMP, LENGTH - JUMP))
    return tuple(parts)
