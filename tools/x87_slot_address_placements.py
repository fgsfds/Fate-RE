"""Verified instruction locations for x87 slot address calculations."""

PLACEMENTS = (
    (0x8dfba, 'source', 'edx'),
    (0x8dfbe, 'slot', 'ebx'),
    (0x8dfcf, 'source', 'edx'),
    (0x8dfd3, 'slot', 'ebx'),
    (0x8e008, 'source', 'edx'),
    (0x8e00c, 'slot', 'ebx'),
    (0x8e01d, 'slot', 'edx'),
    (0x8e021, 'slot', 'ebx'),
    (0x8e032, 'source', 'edx'),
    (0x8e036, 'slot', 'ebx'),
    (0x8e047, 'slot', 'edx'),
    (0x8e04b, 'slot', 'ebx'),
    (0x8e601, 'slot', 'edx'),
    (0x8e893, 'slot', 'edx'),
    (0x8ea2f, 'slot', 'eax'),
    (0x8ea6b, 'slot', 'ebx'),
    (0x8eaa7, 'source', 'edx'),
    (0x8eaef, 'slot', 'eax'),
    (0x8eafe, 'slot', 'ebx'),
)

PLACEMENTS += (
    (0x8ea3e, 'slot', 'esi'),
)
