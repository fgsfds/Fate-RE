import unittest

from heap_field_placements import ORIGINAL_SIZES, PLACEMENTS, install


class HeapFieldPlacementTests(unittest.TestCase):
    def test_splits_preserve_every_original_byte(self):
        leaves, slices = {}, {}
        for name, size in ORIGINAL_SIZES.items():
            # Use the pinned addresses of the four original compiler fragments.
            start = {'select_heap_free_cursor_': 0x8a5bd,
                     'scan_heap_free_block_': 0x8a5d1,
                     'prepare_heap_split_': 0x8a5f1,
                     'split_heap_block_': 0x8a601}[name]
            leaves[name] = (start, size)
            slices[name] = (name, 0, size, size)
        original = {n: set(range(a, a + size)) for n, (a, size) in leaves.items()}
        native, retained = install(leaves, slices, {}, {})
        addresses = [i for name in native + retained
                     for i in range(leaves[name][0], sum(leaves[name]))]
        self.assertEqual(len(addresses), len(set(addresses)))
        self.assertEqual(set(addresses), set().union(*original.values()))
        self.assertEqual(len(native), len(PLACEMENTS))

    def test_rejects_changed_fragment_layout(self):
        leaves = {'select_heap_free_cursor_': (0x8a5bd, 19)}
        slices = {'select_heap_free_cursor_': ('select_heap_free_cursor_', 0, 19, 19)}
        with self.assertRaisesRegex(ValueError, 'Unexpected heap fragment'):
            install(leaves, slices, {}, {})
