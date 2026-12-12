"""Private sound-choice compiler groups and their exact actor placements."""

# Offsets are relative to the enclosing assembly span. Sight choices
# retain their jumps. Each action switch includes all paths and playback.
DI_SIGHT = ('sight_sound_31_', 'sight_sound_56_', 'sight_sound_84_', 'sight_sound_70_')
STACK_SIGHT = tuple(name.replace('sight_', 'stack_') for name in DI_SIGHT)
ALT_SIGHT = (DI_SIGHT[0], 'alternate_sound_56_', *DI_SIGHT[2:])
PLAY = 'emit_actor_sound_'
SIGHT = {
    'five': (DI_SIGHT, (0x2b8, 0x2e0, 0x308, 0x330, 0x356)),
    'four': (ALT_SIGHT, (0x76, 0x9e, 0xc6, 0xee, 0x114)),
    'three': (STACK_SIGHT, (0x75, 0xa2, 0xcc, 0xf6, 0x11e)),
    'six': (STACK_SIGHT, (0x75, 0xa2, 0xcc, 0xf6, 0x11e)),
}
DISPATCH = {
    'five': ((0x3dc, 'action_dispatch_'), (0x530, 'alternate_dispatch_')),
    'four': ((0x1d1, 'action_dispatch_'), (0x320, 'action_dispatch_')),
    'three': ((0x1e0, 'stack_dispatch_'), (0x32d, 'stack_dispatch_')),
    'six': ((0x19b, 'stack_dispatch_'), (0x2e7, 'stack_dispatch_')),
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
    'm5act': (225, (('action_dispatch_', 0),)),
    'actstack': (227, (('stack_dispatch_', 0),)),
    'actedx': (225, (('alternate_dispatch_', 0),)),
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
    if public.endswith('_dispatch_'):
        return 211 if public == 'stack_dispatch_' else 209
    return 38


def extent(public):
    return size(public) + (16 if public.endswith('_dispatch_') else 1)


def choices(mode):
    alternatives, offsets = SIGHT[mode]
    yield from zip(offsets, (*alternatives, PLAY), strict=True)
    yield from DISPATCH[mode]


def placements():
    for profile, mode, base, _ in OWNERS:
        for offset, public in choices(mode):
            symbol = (f'action_tile_{base + offset:x}_' if public.endswith('_dispatch_')
                      else f'mode_{mode}_{profile}_sound_{offset:x}_')
            yield symbol, base + offset, public, UNITS[public]
