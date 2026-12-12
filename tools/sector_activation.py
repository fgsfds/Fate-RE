"""Whole, unmodified Watcom blocks of the registered-sector dispatcher.

Both objects compile the same function at the same entry. The frame layout
has the original first-wall and tag slots. The regular layout has the
original closing path and jump distances. The lookup range includes the
initial jump into the loop. All splits preserve instruction boundaries
and original offsets. No branch or stack operand is rewritten here.
"""
ENTRY = 0x28710
LENGTH = 3079
PUBLICS = {
    'actsect': ('activate_sector_', LENGTH,
                'b5fee6146e9b518bed52afd20fcdec96ea609f2f4772254f0b26af0456fa1a44'),
    'actframe': ('activate_sector_frame_', LENGTH + 2,
                 'e1b257d994f6ee3368658464344d4059b2146bf1c56b279f72d15839990fa907'),
}

BLOCKS = (
    (0, 'entry', 'actframe'),
    (51, 'lookup', 'actsect'),
    (109, 'doors', 'actframe'),
    (1753, 'wall_lock', 'actsect'),
    (1820, 'find_panels', 'actframe'),
    (1990, 'panel_limit', 'actsect'),
    (2010, 'midpoint', 'actframe'),
    (2132, 'open_panels', 'actsect'),
    (2618, 'previous_wall', 'actframe'),
    (2643, 'close_panels', 'actsect'),
)


def placements():
    for i, (start, label, unit) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'sector_activation_{label}_', unit, start, end
