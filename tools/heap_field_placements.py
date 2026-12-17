"""Native heap-field operations placed within existing allocator fragments."""

# Original fragment sizes preserve the Watcom public layout when coverage is split.
ORIGINAL_SIZES = {
    'select_heap_free_cursor_': 20,
    'scan_heap_free_block_': 28,
    'prepare_heap_split_': 16,
    'split_heap_block_': 30,
}

# Original address, native public, offset within that public, byte count.
PLACEMENTS = (
    (0x8a5bd, 'exceeds_heap_capacity_', 0, 3),
    (0x8a5c2, 'heap_cursor_', 0, 3),
    (0x8a5c5, 'heap_skipped_size_', 0, 3),
    (0x8a5cc, 'heap_first_free_', 0, 3),
    (0x8a5d1, 'heap_block_size_', 0, 2),
    (0x8a5e0, 'heap_sentinel_', 0, 3),
    (0x8a5e3, 'heap_next_free_', 0, 3),
    (0x8a5ea, 'record_largest_free_', 0, 3),
    (0x8a5f3, 'record_heap_allocation_', 4, 3),
    (0x8a5f6, 'count_heap_allocation_', 0, 3),
    (0x8a5f9, 'heap_next_in_count_', 0, 3),
    (0x8a605, 'set_heap_cursor_', 0, 3),
    (0x8a608, 'set_block_size_', 0, 2),
    (0x8a60a, 'set_allocated_size_', 0, 2),
    (0x8a60c, 'heap_previous_in_base_', 0, 3),
    (0x8a60f, 'set_block_previous_', 0, 3),
    (0x8a612, 'set_block_next_', 0, 3),
    (0x8a615, 'set_previous_next_', 0, 3),
    (0x8a61a, 'set_next_previous_', 0, 3),
)


def install(leaves, slices, hashes, fixups):
    """Split old placements while keeping their compiler public contexts intact."""
    native_symbols, retained_symbols = [], []
    for original, size in ORIGINAL_SIZES.items():
        raw, old_size = leaves[original]
        public, lo, hi, total = slices[original]
        if (old_size, lo, hi, total) != (size, 0, size, size):
            raise ValueError(f'Unexpected heap fragment {original}')
        placements = [(a, p, off, n) for a, p, off, n in PLACEMENTS if raw <= a < raw + size]
        cursor = raw
        gaps = []
        for address, native, offset, length in placements:
            if address < cursor or address + length > raw + size:
                raise ValueError('Overlapping heap field placement')
            if cursor < address:
                gaps.append((cursor, address))
            symbol = f'heap_field_{address:x}_'
            leaves[symbol] = (address, length)
            slices[symbol] = (native, offset, offset + length, CONTEXTS[native][0])
            native_symbols.append(symbol)
            cursor = address + length
        if cursor < raw + size:
            gaps.append((cursor, raw + size))
        if not gaps:
            raise ValueError('Heap fragment must retain its public layout entry')
        for i, (start, end) in enumerate(gaps):
            symbol = original if i == 0 else f'{original}part_{i}_'
            leaves[symbol] = (start, end - start)
            slices[symbol] = (public, start - raw, end - raw, size)
            retained_symbols.append(symbol)
    if len(native_symbols) != len(PLACEMENTS):
        raise ValueError('Heap field placement outside original fragments')
    for public, (_, digest) in CONTEXTS.items():
        hashes[public] = digest
        fixups[public] = {}
    return native_symbols, retained_symbols


# Pinned complete compiler contexts, including their returns.
CONTEXTS = {
    'heap_cursor_': (4, '22075dbfcfa2d11d93bdaf8350aab9e810399e88173b060b144e93b523dfe0ad'),
    'heap_skipped_size_': (4, '467490f8739053920422ba836b026c27c42031fb58c1caa13279ef81225d7dce'),
    'heap_first_free_': (4, 'd60751c114e5e8eaae70bb653da53e9c1ce9e8af169da75c1a0ec9f412847dfd'),
    'heap_block_size_': (3, 'be62b5bf9bef76ab3026055f37b7812727d260eae535e8ac3035be03472573ba'),
    'heap_next_free_': (4, '910706151e63a4cf73463073a26a61aeb4ec9834a60da3aaa25e3ef089ea4168'),
    'heap_sentinel_': (4, '959ed73fdbe0eaa32338fcd11f836da55ccbe6974ef571e6ba77572eba873283'),
    'record_heap_allocation_': (13, '84ce942d83b28e8c765afc50ea3d96ea4fb791597cd213091d95b10b2ad1bd11'),
    'record_largest_free_': (4, 'ce8a7bfe70d8e58c859e1b4b8ab34c782e47425e3280918ec89e2c296abd9e5c'),
    'set_heap_cursor_': (4, '699c835544b5b89a66599c23be82357c698843efdb8a18847ce078c57c815ead'),
    'count_heap_allocation_': (4, 'ac3f8b06c825885de230ee470e219f6826167dd8cd740dd33b108a8a4c5fb92c'),
    'exceeds_heap_capacity_': (12, '80e9d3a01d5883ef74374f1b0a2042c3a230dc767436abc6e0d8e16f36d67b42'),
    'heap_next_in_count_': (4, '6a76bf60b2f182222b0ab39b8fa926c011bccec09a53129306283caf99d3f79c'),
    'heap_previous_in_base_': (4, 'f48522f1841f56e6bef23b0154a6bf240ddecf75acad434016dcdacd920e395b'),
    'set_block_size_': (3, '427ea0def1e495fa7dc989748b0d463be7c8bca29fe9d950a1e673c63c81c657'),
    'set_allocated_size_': (3, 'c59decde67d876c651a7c2d79e967fe204698ca8d92aead2d0811195d609da62'),
    'set_block_previous_': (4, '8af121e6c84f00ac9fda1f19cc9f1e2d07f6bc8661676d2a1c7b88fa8d0691ca'),
    'set_block_next_': (4, 'c12ce0e6fc3ba6fc5483ee2c7f2f0b7c8b60c8fae148458eecd67c94a35454b5'),
    'set_previous_next_': (4, '88cb12a0d0bea7b304ec8c19a5c1349cabc00c1f0006fdbe35578c7a6e37900c'),
    'set_next_previous_': (4, 'd400b6451319488a59b9b480743f59c0b1bd017453b3666386574418957b930f'),
}
