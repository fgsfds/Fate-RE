"""Timer and tile loads before sight and action dispatch."""
from actor_action_distances import PATHS

# Action paths keep the index in EAX or ESI. Each group uses immediate stores, a register timer,
# or both values in byte registers. Paths follow the original address order.
VARIANTS = (0, 1, 4, 3, 4, 5, 4, 5, 4, 3, 0, 1, 2, 0)
PUBLICS = ('response_direct_', 'response_timer_', 'response_bytes_')
# Field offsets relative to the first store sequence after the stack load.
FIELDS = ((2, 9, 25), (2, 13, 26), (6, 12, 27))
DATA = {'_actor_engaged': 0x7e0f8, '_actor_visibility_timer': 0x7f48a, '_mode_five_tile': 0x7abca}


def actions():
    for (_, _, y), variant in zip(PATHS, VARIANTS, strict=True):
        address = y + 27  # Immediately after the Y guard.
        kind = variant % 3
        yield f'actor_response_{address:x}_', address, 33 + kind, PUBLICS[kind], f'ar{variant}'


def sightings():
    from actor_profile_sounds import OWNERS, DISPATCH
    for _, mode, base, _ in OWNERS:
        kind = 0 if mode in ('three', 'six') else 1
        size = 33 + kind
        address = base + DISPATCH[mode][0][0] - size
        yield f'actor_response_{address:x}_', address, size, PUBLICS[kind], f'ar{6 + kind}'


def placements():
    yield from actions()
    yield from sightings()
