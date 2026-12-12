"""Complete tile sound switches through playback in both actor profiles."""

# Each row holds the sight switch and the two action switches. Locations
# are relative to the start of the enclosing assembly span.
DISPATCH = {
    'five': ((0x27b, 'sight_dispatch_'), (0x3dc, 'action_dispatch_'), (0x530, 'alternate_dispatch_')),
    'four': ((0x39, 'alt_sight_dispatch_'), (0x1d1, 'action_dispatch_'), (0x320, 'action_dispatch_')),
    'three': ((0x38, 'stack_sight_dispatch_'), (0x1e0, 'stack_dispatch_'), (0x32d, 'stack_dispatch_')),
    'six': ((0x38, 'stack_sight_dispatch_'), (0x19b, 'stack_dispatch_'), (0x2e7, 'stack_dispatch_')),
}
# These spans begin after any earlier angle or common-actor replacements.
OWNERS = (
    ('two', 'three', 0x16d00, 1051), ('two', 'four', 0x17377, 1037),
    ('two', 'five', 0x17784, 1573), ('one', 'five', 0x17da9, 1573),
    ('one', 'four', 0x1862a, 1037), ('one', 'three', 0x18c8f, 1051),
    ('one', 'six', 0x192e4, 974),
)
# Unit, placed length, and offsets of the four coordinate-load pairs.
# Stack sight uses a near jump after the first case.
CONTEXTS = {
    'sight_dispatch_': ('m5sight', 231, (67, 107, 147, 187)),
    'alt_sight_dispatch_': ('sndalt', 231, (67, 107, 147, 187)),
    'stack_sight_dispatch_': ('sndstk', 242, (69, 114, 156, 198)),
    'action_dispatch_': ('m5act', 209, (63, 97, 131, 165)),
    'alternate_dispatch_': ('actedx', 209, (63, 97, 131, 165)),
    'stack_dispatch_': ('actstack', 211, (65, 99, 133, 167)),
}


def size(public):
    return CONTEXTS[public][1]


def extent(public):
    # The private fallthrough store and return are never placed.
    return size(public) + 16


LAYOUT = {unit: (extent(public), ((public, 0),)) for public, (unit, _, _) in CONTEXTS.items()}


def choices(mode):
    return DISPATCH[mode]


def placements():
    for _, mode, base, _ in OWNERS:
        for offset, public in choices(mode):
            prefix = 'sight' if 'sight' in public else 'action'
            yield f'{prefix}_tile_{base + offset:x}_', base + offset, public, CONTEXTS[public][0]
