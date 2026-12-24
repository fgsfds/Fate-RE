"""Compiler-generated slope control flow at its natural offsets in the full renderer."""

ENTRY = 0x5f1f8
PUBLICS = {'grflow': ('slope_control_flow_', 3295,
                      'c2d58e12697b2cfe634d8173b9a2079962aa5006e7c0feeb8c9fee9ba636778a')}
RECORDS = {'slope_control_flow_': '70ffddcfafa6dbfc939b873da61a0f6e6febf97db3bf9078d9cbbfb548251691'}

# The full unit supplies the plane selection through the last loadtile call.
# The restored tile touch starts at the next instruction.
ENTRY_BYTES = 294

# Keep earlier C placements and the original arithmetic helpers. All branches
# retain their compiler displacements, including edges into other placements.
RUNS = (
    (0x383, 6), (0x531, 10), (0x55e, 2), (0x5bc, 2), (0x5e0, 2),
    (0x613, 2), (0x710, 2), (0x78e, 2), (0x7b7, 2), (0x805, 2),
    (0x8af, 2), (0x8b9, 2), (0x8d9, 2), (0x8e2, 2), (0x8f5, 2),
    (0x8f9, 2), (0x931, 2), (0x937, 2), (0x96d, 5), (0x97a, 2),
    (0x998, 2), (0x99c, 2), (0x9a1, 2), (0x9b4, 2), (0x9b8, 2),
    (0x9dc, 6), (0xa0b, 2), (0xa7e, 2), (0xa88, 6), (0xb08, 5),
    (0xb65, 6), (0xbed, 2), (0xc6f, 7), (0xcd2, 13),
)


def placements():
    return (('grouscan_', 'grflow', 0, 0, ENTRY_BYTES),) + tuple(
        (f'slope_flow_{offset:03x}_', 'grflow', offset, offset, size) for offset, size in RUNS)
