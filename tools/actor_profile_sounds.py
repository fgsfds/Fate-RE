"""Private sound-choice compiler groups and their exact actor placements."""

# Offsets are relative to the enclosing assembly span. Each path has four
# alternatives followed by a common playback call. Original jumps stay in NASM.
DI_SIGHT = ('sight_sound_31_', 'sight_sound_56_', 'sight_sound_84_', 'sight_sound_70_')
STACK_SIGHT = tuple(name.replace('sight_', 'stack_') for name in DI_SIGHT)
ALT_SIGHT = (DI_SIGHT[0], 'alternate_sound_56_', *DI_SIGHT[2:])
ACTIONS = ('action_sound_56_', 'action_sound_84_', 'action_sound_70_')
PLAY = 'emit_actor_sound_'
PATHS = {
    'five': (
        (DI_SIGHT, (0x2b8, 0x2e0, 0x308, 0x330, 0x356)),
        ((DI_SIGHT[0], *ACTIONS), (0x415, 0x43d, 0x45f, 0x481, 0x4a1)),
        (('second_action_sound_', *ACTIONS), (0x569, 0x591, 0x5b3, 0x5d5, 0x5f5)),
    ),
    'four': (
        (ALT_SIGHT, (0x76, 0x9e, 0xc6, 0xee, 0x114)),
        ((DI_SIGHT[0], *ACTIONS), (0x20a, 0x232, 0x254, 0x276, 0x296)),
        ((DI_SIGHT[0], *ACTIONS), (0x359, 0x381, 0x3a3, 0x3c5, 0x3e5)),
    ),
    'three': (
        (STACK_SIGHT, (0x75, 0xa2, 0xcc, 0xf6, 0x11e)),
        ((STACK_SIGHT[0], *ACTIONS), (0x219, 0x243, 0x265, 0x287, 0x2a7)),
        ((STACK_SIGHT[0], *ACTIONS), (0x366, 0x390, 0x3b2, 0x3d4, 0x3f4)),
    ),
    'six': (
        (STACK_SIGHT, (0x75, 0xa2, 0xcc, 0xf6, 0x11e)),
        ((STACK_SIGHT[0], *ACTIONS), (0x1d4, 0x1fe, 0x220, 0x242, 0x262)),
        ((STACK_SIGHT[0], *ACTIONS), (0x320, 0x34a, 0x36c, 0x38e, 0x3ae)),
    ),
}
# These spans begin after any earlier angle or common-actor replacements.
OWNERS = (
    ('two', 'three', 0x16d00, 1051), ('two', 'four', 0x17377, 1037),
    ('two', 'five', 0x17784, 1573), ('one', 'five', 0x17da9, 1573),
    ('one', 'four', 0x1862a, 1037), ('one', 'three', 0x18c8f, 1051),
    ('one', 'six', 0x192e4, 974),
)
LAYOUT = {
    'm5sight': (169, (('sight_sound_31_', 0), ('sight_sound_56_', 39),
                      ('sight_sound_84_', 78), ('sight_sound_70_', 117),
                      ('emit_actor_sound_', 156))),
    'm5act': (138, (('action_sound_56_', 0), ('action_sound_84_', 33),
                    ('action_sound_70_', 66), ('second_action_sound_', 99))),
    'sndstk': (164, (('stack_sound_31_', 0), ('stack_sound_56_', 41),
                     ('stack_sound_84_', 82), ('stack_sound_70_', 123))),
    'sndalt': (39, (('alternate_sound_56_', 0),)),
}
UNITS = {public: unit for unit, (_, layout) in LAYOUT.items() for public, _ in layout}


def size(public):
    if public == PLAY:
        return 12
    if public in STACK_SIGHT:
        return 40
    return 32 if public in ACTIONS else 38


def choices(mode):
    for alternatives, offsets in PATHS[mode]:
        yield from zip(offsets, (*alternatives, PLAY), strict=True)


def placements():
    for profile, mode, base, _ in OWNERS:
        for offset, public in choices(mode):
            yield f'mode_{mode}_{profile}_sound_{offset:x}_', base + offset, public, UNITS[public]
