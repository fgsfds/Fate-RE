"""Place compiler output only in the gaps between the earlier board phases."""
from functools import lru_cache

from placement_gaps import gaps

ENTRY, LENGTH = 0x2a56e, 3579
OWNER = 'tagcode'
PUBLICS = {
    OWNER: ('tagcode_', LENGTH,
            'c351537052338884de1a86a7ccae1840093ca13e1c638218d0036fafd0b84f51'),
}
RECORDS = {
    'tagcode_': '57e0d4073e3de700f7964f894fdac43d646b5683c84a2bc9f2684a3e5814e687',
}


@lru_cache(maxsize=1)
def placements():
    from verify_c_leaf import LEAVES
    base = ENTRY + 0x25600
    prior = [(raw - base, length) for name, (raw, length) in LEAVES.items()
             if name.startswith('board_') and base <= raw < base + LENGTH]
    if len(prior) != 258 or sum(n for _, n in prior) != 2919:
        raise ValueError('Unexpected board update placement inventory')
    return tuple((f'tagcode_pass_{start:04x}_', OWNER, start, start, count)
                 for start, count in gaps(prior, LENGTH, 'board update'))
