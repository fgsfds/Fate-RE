"""Extended-value loads shared by floating-point runtime paths.

Each group is one consecutive sequence of loads from the same value.
Offsets refer to the pinned executable's raw file positions.
"""

LOAD_GROUPS = (
    (0x8f852, ('high', 'low_eax')),
    (0x8fd03, ('high', 'low_eax')),
    (0x901b5, ('exponent_si', 'high', 'low_eax')),
    (0x8ede2, ('exponent_si', 'high', 'low_eax')),
    (0x8efb7, ('exponent_si', 'high', 'low_eax')),
    (0x8eb83, ('exponent_si', 'high', 'low_eax')),
    (0x8ebb1, ('exponent_si', 'high', 'low_eax')),
    (0x8f2da, ('exponent', 'high', 'low_eax')),
    (0x8edd6, ('exponent_edx', 'high_edx', 'low_edx')),
    (0x8efab, ('exponent_edx', 'high_edx', 'low_edx')),
    (0x8eb77, ('exponent_edx', 'high_edx', 'low_edx')),
    (0x8fa06, ('exponent_edi', 'high_edi', 'low_edi')),
    (0x8f6f3, ('exponent_edi', 'high_edi', 'low_edi')),
    (0x90095, ('exponent_ax_edi', 'high_edi', 'low_edi')),
    (0x8f849, ('exponent_di_edx', 'high_edx', 'low_edx')),
)
FIELD_SIZES = {
    'exponent': 4, 'exponent_si': 4, 'high': 3, 'low_eax': 2,
    'exponent_edx': 4, 'exponent_di_edx': 4, 'exponent_edi': 4,
    'exponent_ax_edi': 4, 'high_edx': 3, 'high_edi': 3,
    'low_edx': 2, 'low_edi': 2,
}


def placements():
    for start, fields in LOAD_GROUPS:
        cursor = start
        for field in fields:
            size = FIELD_SIZES[field]
            yield cursor, field, size
            cursor += size
