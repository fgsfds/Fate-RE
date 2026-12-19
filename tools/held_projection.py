"""Watcom contexts for the sprite projection. All offsets are half-open.

The outer context owns every branch and call. Two straight-line ranges
use the same C function compiled with different projection temporaries.
The first prepares the stack arguments. The second consumes the projected
coordinates, returning to the outer code just before the two shifts.
"""
ENTRY, SIZE = 0x111a1, 1159
DATA = {
    '_advance_clock': 0x229b,
    '_mouse_side': 0x2bf0,
    '_mouse_forward': 0x2bf2,
    '_mouse_vertical': 0x2bf4,
    '_held_sprite_type': 0x2bf6,
    '_held_sprite': 0x2bf8,
    '_holding_sprite': 0x2bfa,
    '_mouse_motion_disabled': 0x2bfc,
    '_cursor_mode': 0x3be5,
    '_release_timer': 0x3e0c,
    '_player_sector': 0x5acfc,
    '_player_z': 0x5ad1c,
    '_player_y': 0x5ad5c,
    '_player_x': 0x5ad9c,
    '_player_angle': 0x6308c,
    '_mouse_buttons': 0x7dee2,
    '_vertical_bias': 0x7f8c4,
    '_held_previous_x': 0x7f8c8,
    '_held_previous_y': 0x7f8cc,
    '_held_previous_z': 0x7f8d0,
    '_tile_height': 0x1f4020,
    '_sprite': 0x2040a0,
    '_sine_table': 0x2300a0,
}
FUNCTIONS = {
    'find_sprite_type_': 0x11035,
    'spawn_sprite_at_position_': 0x11073,
    'set_sprite_motion_': 0x339b9,
    'get_z_range_': 0x562f9,
    'add_listed_sprite_': 0x134c2,
    'deletesprite_': 0x50a09,
}

# Public, complete CODE size, CODE digest, symbolic FIXUPP digest.
CONTEXTS = {
    'heldspr': ('update_mouse_held_sprite_', 1159,
        '8b39b4e1a5b637a5ca887dc88b2ab224d98ded510178a17e6b99342030a8f256',
        '09993c3b45db0c09e750251e3cfd0e9deabfdc61e1ef9a2483d548b96af64ddf'),
    'heldproj': ('held_projection_setup_', 1153,
        '87a7e4e98f75b2739df52f3f9f96c3100156713d96350acc5e0d90c23d6d017b',
        'e85024afbc6a71c3a377eebabcede347df2f7dbc615b8d90238308f41058c73f'),
    'helddx': ('held_projection_delta_', 1151,
        '59c14afc34b51796e634383aaf969d797e9fbf21be125c3fd35531b2f33c7925',
        '97f5b02ab63af42bf1b83f42515d5a16437e0670b3c78ff48f906df7a6ae325b'),
}

# Name, context, start, end and destination relative to the outer entry.
SPANS = (
    ('held_sprite_prepare', 'heldspr', 0, 0x1d8, 0),
    ('held_sprite_project', 'heldproj', 0x1d8, 0x204, 0x1d8),
    ('held_sprite_delta', 'helddx', 0x203, 0x221, 0x204),
    ('held_sprite_finish', 'heldspr', 0x222, SIZE, 0x222),
)


def check_layout(spans=SPANS):
    cursor = 0
    for _, unit, start, end, dest in spans:
        if dest != cursor or not 0 <= start < end <= CONTEXTS[unit][1]:
            raise ValueError('Invalid held-sprite projection span')
        if unit == 'heldspr' and start != dest:
            raise ValueError('Held-sprite branch placement differs')
        cursor += end - start
    if cursor != SIZE:
        raise ValueError('Incomplete held-sprite projection')


check_layout()
