"""Bind the complete actor routing function and its 25 board entries."""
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
LOOKUP = FUNCTION_ADDRESSES['route_find_actor_sprite_'] - BASE
SIZE = PREFIX + 1786
TEXT = '859400cf379d50ca37499a35024829ef7b3f4a2d10daad9e53313314fb6197df'
RECORDS = '2cb0dd5473a7929d95066ce151d3e3d9fbebae2e25ef806a835528d48f8ef868'


def bind(blob, loaded=False, base=BASE):
    code, data, refs, calls = bind_switch_group(
        blob, base=base, loaded=loaded, symbol=PUBLIC, prefix_size=PREFIX,
        data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
    if len(code) != SIZE or sha256(read_object(blob)[0][1]['data']).hexdigest() != TEXT:
        raise ValueError('Unexpected actor route compiler context')
    records = context_records(read_externals(blob), flat_frame_groups(blob), read_fixups(blob))
    if context_record_digest(records) != RECORDS:
        raise ValueError('Unexpected actor route OMF records')

    origin = base if loaded else base - 0x10000
    setup = FUNCTION_ADDRESSES['resolve_route_sectors_'] - BASE
    if len(refs) != 26 or any(not PREFIX <= refs[i] - origin < setup for i in range(0, PREFIX, 4)):
        raise ValueError('Actor route table leaves the board dispatch')
    return code, data, refs, calls
