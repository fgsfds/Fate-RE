"""Watcom 10.5 overhead lines and sprites alongside earlier C placements."""
ENTRY, LENGTH = 0x3279b, 4638
PUBLICS = {
    'ovratio': ('overlay_ratio_', 4631,
                'e98ebdddaafe1809291c67d9b338cf6cc322e5d51234e55532b9937e04209b20'),
    'ovmode': ('overlay_mode_', 4638,
                '7f79735cde10ae3f05fad58417c81e56dc5d4324fc4a2f1da55af05fcd9f2b7f'),
    'ovrate': ('overlay_rate_', 4548,
                '0a5111255e96bba615174d216a2bf593fb6c5d2252481498bfbf6068ce19a8c1'),
    'ovtype': ('overlay_type_', 4621,
                '491771f4840ed7b3b542919ff89d8f6d28048aa45b359be7701d3ba5efafaf6a'),
    'ovangle': ('overlay_angle_', 4624,
                'aaf3cbf2e308795da2efbd53694aed9252f73ade207d1834d2ff094dd3f787b5'),
}
RECORDS = {
    'overlay_ratio_': '31c2920adba1a31ad3b55471a7fc8d3f04fb33b343eff76e87f72dbb117abfed',
    'overlay_mode_': 'fb8e41bc96e8c23af9e2a375f1b3605cf0836ab6ab54212da913e4dc8e6dad9f',
    'overlay_rate_': '7e2603b287dea92ede721441d5d109434991c4ec0d66e8cb950781192df0876b',
    'overlay_type_': 'cd66ebe633cbb735f8d959b1a9ffa462b97c305699bb132191894d93b3f92fc3',
    'overlay_angle_': '488c0221117b1bcf838dfda7e9ef8e078b72f44406608728c09655af5c928bab',
}

# Each tuple gives the destination offset, source offset and byte count.
# Offsets start at the respective publics. Only copy complete instructions.
# Preserve all previous C placements and keep each math helper intact.
RUNS = {
    'ovratio': (
        (0x000, 0x000, 13), (0x05d, 0x05a, 6), (0x077, 0x074, 6), (0x119, 0x122, 2), (0x15c, 0x165, 2),
        (0x168, 0x171, 2), (0x1c3, 0x1c5, 2), (0x1df, 0x1e1, 2), (0x1f8, 0x1fa, 2), (0x283, 0x282, 15),
        (0x2bb, 0x2b7, 15), (0x314, 0x30d, 15), (0x34c, 0x342, 15), (0x45c, 0x456, 2),
        (0x4a3, 0x4a0, 4), (0x4bb, 0x4b8, 2), (0x537, 0x53a, 6), (0x557, 0x55a, 6), (0x5c5, 0x5c5, 15),
        (0x5f2, 0x5ef, 15), (0x636, 0x62f, 8), (0x667, 0x65d, 15), (0x68d, 0x680, 15),
        (0x6b8, 0x6ae, 2), (0x6e9, 0x6e7, 6), (0x6fe, 0x703, 6), (0x847, 0x852, 2), (0x8a5, 0x8b0, 6),
        (0x923, 0x92c, 2), (0x9ad, 0x9fc, 6), (0x9c5, 0xa14, 6), (0xa40, 0xa49, 15),
        (0xa71, 0xa77, 15), (0xaae, 0xaaf, 15), (0xadd, 0xadb, 15), (0xb83, 0xb78, 2),
        (0xb95, 0xb88, 2), (0xc21, 0xc14, 15), (0xc4b, 0xc3e, 15), (0xc7d, 0xc70, 6),
        (0xc97, 0xc8a, 6), (0xcc5, 0xcb8, 6), (0xcfe, 0xcf1, 6), (0xd65, 0xd55, 15),
        (0xd96, 0xd83, 15), (0xdd3, 0xdbd, 15), (0xe08, 0xdef, 15), (0xe26, 0xe0d, 2),
        (0xe4b, 0xe2f, 15), (0xe79, 0xe5a, 15), (0xeb7, 0xe95, 15), (0xee1, 0xebc, 15),
        (0xf77, 0xf5d, 3), (0xfd3, 0xfc6, 4), (0x10d4, 0x10cd, 15), (0x110c, 0x1102, 15),
        (0x116c, 0x115f, 15), (0x11a4, 0x1194, 15), (0x1214, 0x120d, 10),
    ),
    'ovmode': (
        (0x42d, 0x42a, 28), (0x501, 0x501, 2), (0x108b, 0x108b, 2),
    ),
    'ovrate': (
        (0x4aa, 0x484, 8), (0x4b5, 0x48f, 4), (0x4c0, 0x49a, 4), (0x4d0, 0x4aa, 2), (0x4df, 0x4b9, 2),
        (0x4f0, 0x4ca, 2), (0x829, 0x806, 4), (0xbf0, 0xbb5, 5),
    ),
    'ovtype': (
        (0x56a, 0x56d, 30),
    ),
    'ovangle': (
        (0x823, 0x812, 6), (0x9ba, 0x99f, 2), (0x9de, 0x9ce, 6), (0xa03, 0x9ed, 6),
    ),
}


def placements():
    for unit, rows in RUNS.items():
        for dest, source, count in rows:
            yield f'overlay_lines_{dest:03x}_', unit, dest, source, count
