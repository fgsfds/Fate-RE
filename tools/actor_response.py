"""Timer and tile loads following the two successful range checks."""
from actor_action_distances import PATHS

# EAX or ESI input. Each group uses immediate stores, a register timer,
# or both values in byte registers. Paths follow the original address order.
VARIANTS = (0, 1, 4, 3, 4, 5, 4, 5, 4, 3, 0, 1, 2, 0)
PUBLICS = ('response_direct_', 'response_timer_', 'response_bytes_')
FIELDS = ((2, 9, 25), (2, 13, 26), (6, 12, 27))
DATA = {'_actor_engaged': 0x7e0f8, '_actor_visibility_timer': 0x7f48a, '_mode_five_tile': 0x7abca}


def placements():
    for (_, _, y), variant in zip(PATHS, VARIANTS, strict=True):
        address = y + 27 + 4  # Keep the Y guard and stack-index load in the caller.
        kind = variant % 3
        yield f'actor_response_{address:x}_', address, 29 + kind, PUBLICS[kind], f'ar{variant}'
