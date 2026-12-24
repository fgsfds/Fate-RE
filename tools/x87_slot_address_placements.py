"""Verified instruction locations for x87 slot address calculations."""

PLACEMENTS = (
    (0x8ea2f, 'slot', 'eax'),
    (0x8ea6b, 'slot', 'ebx'),
    (0x8eaa7, 'source', 'edx'),
    (0x8eaef, 'slot', 'eax'),
    (0x8eafe, 'slot', 'ebx'),
)

PLACEMENTS += (
    (0x8ea3e, 'slot', 'esi'),
)
