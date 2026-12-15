"""Bind the 25 board entries and the C prefix up to the actor lookup."""
from hashlib import sha256

from bind_melee_group import bind_switch_group
from match_objects import read_object
from omf_fixups import read_externals, read_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, context_record_digest, context_records, flat_frame_groups,
)

BASE, PREFIX = 0x1d38a, 100
PUBLIC = 'route_actor_toward_target_'
ENTRY = BASE + PREFIX
SIZE = FUNCTION_ADDRESSES['route_find_actor_sprite_'] - BASE
BODY_SIZE = 1787

# Pin the complete output, including the unplaced compiler context. Neither
# digest supplies contents or fixup sites to the link.
TEXT = 'bdb1ffbd20eab3594c85d0a6b800fee2921638d7b4a3717e17e9fe74dd2e23ee'
RECORDS = '1965f4c27fa50943ca12456e660677a69bb89cfcad93bf07b100b1b592b5de95'


def bind(blob, loaded=False, base=BASE):
    code, data, refs, calls = bind_switch_group(
        blob, base=base, loaded=loaded, symbol=PUBLIC, prefix_size=PREFIX,
        data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
    if len(code) != PREFIX + BODY_SIZE or sha256(read_object(blob)[0][1]['data']).hexdigest() != TEXT:
        raise ValueError('Unexpected actor route compiler context')
    records = context_records(read_externals(blob), flat_frame_groups(blob), read_fixups(blob))
    if context_record_digest(records) != RECORDS:
        raise ValueError('Unexpected actor route OMF records')

    # The cache hit jumps straight to the continuation and the final loop
    # falls through to the same address. Keep both native edges unchanged.
    def placed(fields):
        if any(offset < SIZE < offset + 4 for offset in fields):
            raise ValueError('Actor route fixup straddles the continuation')
        return {offset: value for offset, value in fields.items() if offset < SIZE}

    origin = base if loaded else base - 0x10000
    if len(refs) != 26 or any(not PREFIX <= refs[i] - origin < SIZE for i in range(0, PREFIX, 4)):
        raise ValueError('Actor route table leaves the placed prefix')
    return code[:SIZE], placed(data), placed(refs), placed(calls)
