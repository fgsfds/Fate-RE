"""Original profile-one, mode-two placements from complete Watcom functions.

The primary unit supplies the two attack checks, visibility and movement.
The step unit preserves the final height logic and the long exits. The
sample unit supplies destination selection. All instruction bytes survive
unchanged except for object-relative calls resolved by symbolic FIXUPP.
"""
ENTRY, LENGTH = 0x163f2, 1718
PUBLICS = {
    'act1m2': ('profile_one_mode_two_', 1713,
               'e09bd7f6a24efb848d7f38924a6fd7dd27af9e2329011e87fc3da1b19d2f98ed'),
    'act1step': ('profile_one_step_', 1720,
                 '21cfd4dafb2df8b4a64b619b960df38a2f8df138d3a95c0a55e99b20aa415fca'),
    'act1aim': ('profile_one_sample_', 1718,
                '23d750fd945ff760a38c5752ec6b7d62ff26f2d19aa209fa53c36cedbec49941'),
}

# Original offset, compiler offset and unit. A block ends at the next start.
BLOCKS = (
    (0, 0, 'act1m2', 'entry'),
    (38, 38, 'act1aim', 'inactive'),
    (47, 47, 'act1m2', 'reaction'),
    (122, 124, 'act1step', 'first_strip'),
    (173, 173, 'act1m2', 'first_tick'),
    (195, 197, 'act1step', 'restore_frame'),
    (228, 228, 'act1m2', 'second_strip'),
    (262, 264, 'act1step', 'frozen'),
    (268, 268, 'act1m2', 'second_tick'),
    (290, 290, 'act1aim', 'sprite_target'),
    (419, 419, 'act1m2', 'visibility'),
    (1040, 1042, 'act1aim', 'sample'),
    (1139, 1136, 'act1m2', 'sector_check'),
    (1146, 1148, 'act1aim', 'retry'),
    (1152, 1149, 'act1m2', 'hitag'),
    (1175, 1177, 'act1aim', 'choose_destination'),
    (1367, 1362, 'act1m2', 'idle_frame'),
    (1602, 1604, 'act1step', 'moving_frame'),
)


def placements():
    for i, (start, offset, unit, label) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'profile_one_ranged_{label}_', unit, start, offset, end - start
