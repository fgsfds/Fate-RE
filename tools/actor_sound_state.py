"""Actor state updates immediately after sight and action sound dispatch."""
from actor_profile_sounds import OWNERS, DISPATCH, size

# Public offset, private prefix, placed size and complete OMF data fields.
# A four-byte stack teardown follows each placed body except the final RET.
FIRED = 'actor_has_fired'
KIND = 'actor_kind'
SECTOR = 'actor_sector'
TOGGLE = 'loop_toggle_a'
CONTEXTS = {
    'clear_fired_': (0, 6, 12, {14: FIRED}),
    'resume_chase_': (22, 6, 19, {14: FIRED, 20: KIND}),
    'finish_chase_': (51, 6, 19, {14: FIRED, 20: KIND}),
    'clear_kind_': (80, 6, 12, {14: KIND}),
    'clear_kind_high_': (102, 6, 12, {14: KIND}),
    'lose_sector_': (124, 6, 22, {14: SECTOR, 24: 'lost_actor_kind'}),
    'finish_search_': (156, 6, 27, {23: SECTOR, 29: KIND}),
    'track_stack_sprite_': (193, 12, 78, {
        26: 'sprite_x', 33: 'actor_x', 39: 'sprite_y', 46: 'actor_y', 57: 'sprite_sector',
        63: FIRED, 73: SECTOR, 79: KIND, 86: TOGGLE}),
    'track_sprite_': (287, 6, 74, {
        20: 'sprite_x', 26: FIRED, 33: 'actor_x', 39: 'sprite_y', 48: 'actor_y',
        55: 'sprite_sector', 61: KIND, 69: SECTOR, 76: TOGGLE}),
    'read_action_toggle_': (371, 0, 7, {3: TOGGLE}),
}
PATHS = {
    'three': (('track_stack_sprite_',), ('clear_fired_',), ('finish_chase_',)),
    'four': (('track_sprite_',), ('resume_chase_',), ('finish_chase_',)),
    'five': (('clear_kind_', 'read_action_toggle_'), ('lose_sector_',), ('finish_search_',)),
    'six': (('read_action_toggle_',), ('clear_kind_high_',), ('clear_kind_',)),
}


def placements():
    for _, mode, base, _ in OWNERS:
        for (offset, switch), operations in zip(DISPATCH[mode], PATHS[mode], strict=True):
            address = base + offset + size(switch)
            for public in operations:
                length = CONTEXTS[public][2]
                yield f'post_sound_{address:x}_', address, length, public
                address += length
