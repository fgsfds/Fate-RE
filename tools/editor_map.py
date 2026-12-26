"""The eight-function editor group and the C portions of its planar primitives."""
ENTRY = 0x55227
SIZE = 3077
PUBLIC = 'draw2dscreen_'
GROUP = (('printscreeninterrupt_', 0), ('drawline256_', 3), ('drawline16_', 1126),
         ('qsetmode640350_', 2351), ('qsetmode640480_', 2494), ('clear2dscreen_', 2746),
         ('draw2dgrid_', 2844), (PUBLIC, 3519))
PRIMITIVES = (('map_wall_magnitude_', 0), ('map_set_color_', 7),
              ('map_start_pixel_', 10), ('map_latch_pixel_', 22))
DIGESTS = {
    PUBLIC: 'b2199c82956507f7d9dee1a8041ba862217049af112c3fa912add96646e7c991',
    'map_wall_magnitude_': '64ff6e3457e66ec82aabbfe015aa2e6166907a0acd3c382470201d975765e1eb',
    'map_set_color_': 'e4e56360759bf93066d9667b250f094343ee6e8e9be6498a616a4413a14424c7',
    'map_start_pixel_': '4fe35074efabaa02b74c7f9e530f509283fdf4a51ea27aba507c07e063bc7ea5',
    'map_latch_pixel_': '496a86f226aabbee08a1310ddd51d8da02782aba5f9ee3ee0fc627fe8b6ee9b9',
}
RECORD_DIGEST = '7e09b84d9c5495f13e080ac152367a2a80d586d8c8371011fbc5cf33b15bb620'

# Sixteen pixels per marker. Each call expands in place. Three-byte and
# six-byte LEAs between calls depend on the displacement from the centre.
WALL = (0x3b2, 0x3d6, 0x3fa, 0x41e, 0x442, 0x466, 0x48a, 0x4ae,
        0x4d2, 0x4f6, 0x51a, 0x53b, 0x55f, 0x583, 0x5a4, 0x5c8)
SPRITE = (0x79a, 0x7be, 0x7e2, 0x806, 0x82a, 0x84e, 0x872, 0x893,
          0x8b7, 0x8db, 0x8fc, 0x920, 0x944, 0x968, 0x98c, 0x9b0)


def primitives():
    # Keep the original JNS from klabs and the SHL AX / ROR AH operations.
    for pos in (0x1e0, 0x1ec):
        yield pos, 'map_wall_magnitude_', 0, 2, 7
        yield pos + 4, 'map_wall_magnitude_', 4, 6, 7
    for markers in (WALL, SPRITE):
        yield markers[0] - 10, 'map_start_pixel_', 7, 11, 12
        yield markers[0] - 2, 'map_set_color_', 0, 2, 3
        for pos in markers:
            yield pos, 'map_start_pixel_', 0, 11, 12
            yield pos + 13, 'map_latch_pixel_', 0, 17, 18


def placements():
    """Use the natural compiler offsets everywhere outside the C primitives."""
    cursor = 0
    for pos, public, lo, hi, length in primitives():
        if not cursor <= pos < SIZE or not 0 <= lo < hi <= length:
            raise ValueError('Invalid editor primitive')
        if pos > cursor:
            yield cursor, PUBLIC, cursor, pos, SIZE
        yield pos, public, lo, hi, length
        cursor = pos + hi - lo
    if cursor >= SIZE:
        raise ValueError('Missing editor return')
    yield cursor, PUBLIC, cursor, SIZE, SIZE


def symbol(offset):
    return f'editor_map_{offset:03x}_'
