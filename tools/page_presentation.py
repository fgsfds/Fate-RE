"""Bundled page presentation spans and the compiler-owned switch prefix.

Keep the previous C owners, including byte packing inside the Build helpers.
The main pass supplies the original table and both sides of the selector.
All DATA references, calls and CODE pointers come from the compiled objects.
"""
BASE, SIZE = 0x4b47e, 24
ENTRY, LENGTH = BASE + SIZE, 1655
OWNER = 'pgshow'
PUBLICS = {
    'pgshow': ('nextpage_', 1655,
                '68c0cf46033e87fb69bf95d9f4c7908839fc1018bded629a87881e6838038c27'),
    'pgcheck': ('nextpage_guard_', 1655,
                'c1fa11e389405e23179d1f17b91baab785a7ed18a950de1dd1bb67b2e108409d'),
    'pgindex': ('nextpage_index_', 1660,
                '7135dddbc7af7d806d72ed15dc91d745639afc433a34b256655042ed5a7805f2'),
}
PREFIXES = {
    'nextpage_': '64ea1906702a6074913eeeab21b2f30764cea51bc1139e302eaea9952d1c6d88',
    'nextpage_guard_': '8cbb6306066f12609949ad406cc4e799e511e892ca55ecd170b8c35ff41d2a29',
    'nextpage_index_': '08d5b3cfa4d21595dc7da9a61c4ad034c923bb94c6f4fdd0ba3d5ac1e53c0fbf',
}
RECORDS = {
    'nextpage_': 'b817dfde3586f5eeb1d1acb810ee575420dc6af89f67531cbd5ef52e40f3f4bf',
    'nextpage_guard_': 'f182c79f914d95a637346ee4ac0a7e28b10183c2751351ee476c0c46f07991f3',
    'nextpage_index_': '84f24d4d3d9f0d664cc171c80079f3277f3aeaab6601bec7f5e3fc5a6328c832',
}


def bind(blob):
    from switch_context import bind_prefix
    return bind_prefix(blob, PUBLICS[OWNER][0], BASE, SIZE)


# Half-open routine offsets. The previous C owners supply the gaps.
DISPLAY = (
    (0x000, 0x09f), (0x0a2, 0x0a5), (0x0ae, 0x0bf), (0x0d8, 0x0de),
    (0x0e7, 0x0ed), (0x0f3, 0x16a), (0x186, 0x21e), (0x223, 0x227),
    (0x22d, 0x231), (0x236, 0x238), (0x246, 0x248), (0x24e, 0x252),
    (0x27c, 0x27e), (0x283, 0x28b), (0x291, 0x292), (0x297, 0x299),
    (0x2a7, 0x2a9), (0x2af, 0x2b3), (0x2dd, 0x2df), (0x2e4, 0x2ec),
    (0x2f2, 0x2f5), (0x2fa, 0x2fc), (0x30a, 0x30c), (0x312, 0x316),
    (0x340, 0x342), (0x347, 0x34f), (0x355, 0x358), (0x35d, 0x35f),
    (0x36d, 0x36f), (0x375, 0x379), (0x3a3, 0x402), (0x40a, 0x4cf),
    (0x4e8, 0x4ea), (0x4f9, 0x57b), (0x594, 0x59e), (0x5a5, 0x620),
    (0x66f, 0x677),
)


def placements():
    for lo, hi in DISPLAY:
        yield f'page_display_{lo:03x}_', OWNER, lo, lo, hi-lo
    # The guard must run before zero-extension overwrites the flags. The
    # precomputed CRTC value must follow the copy out of AL. Keep the original
    # branch displacement and select complete instructions at each join.
    yield 'page_backend_check_', 'pgcheck', 0x16a, 0x16a, 13
    yield 'page_backend_clear_', OWNER, 0x177, 0x16f, 2
    yield 'page_backend_index_', 'pgindex', 0x179, 0x16f, 13
