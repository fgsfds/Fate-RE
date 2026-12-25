"""Check separation of compiler comparison inputs and final CODE placements."""
import unittest

import board_update_layout as board
import clip_polygon_layout as polygon
from placement_gaps import comparison_slices, gaps
from verify_c_leaf import CONTROL_LEAVES, LEAVES
from verify_c_suite import OBJECT_NAMES


class PlacementControls(unittest.TestCase):
    def test_comparison_inputs_are_verified_but_never_placed(self):
        self.assertEqual(len(CONTROL_LEAVES), 471)
        self.assertFalse(CONTROL_LEAVES.keys() & LEAVES.keys())
        self.assertFalse(CONTROL_LEAVES.keys() - OBJECT_NAMES.keys())
        for module, count, placed, kept in ((board, 257, 2, 2), (polygon, 214, 42, 340)):
            start = module.ENTRY + 0x25600
            self.assertEqual(sum(start <= offset < start + module.LENGTH
                                 for offset, _ in CONTROL_LEAVES.values()), count)
            parts = module.placements()
            self.assertEqual(len(parts), placed)
            self.assertEqual(sum(n for _, n in module.RETAIN.values()), kept)
            spans = list(module.RETAIN.values())
            for name, (offset, size) in module.RETAIN.items():
                self.assertEqual(LEAVES[name], (start + offset, size))
            for name, owner, dest, source, size in parts:
                self.assertEqual(OBJECT_NAMES[name], owner)
                self.assertEqual(LEAVES[name], (start + dest, size))
                self.assertEqual(dest, source)
                spans.append((dest, size))
            self.assertEqual(list(gaps(spans, module.LENGTH, module.OWNER)), [])

    def test_retained_instructions_cannot_move_or_change_size(self):
        base = board.ENTRY + 0x25600
        for addr, size in ((base + 0xd17, 2), (base + 0xd18, 3)):
            leaves = {'board_late_d18_': (addr, size)}
            with self.assertRaisesRegex(ValueError, 'retained C span'):
                comparison_slices(leaves, board, 'board_', (1, size))
        with self.assertRaisesRegex(ValueError, 'split control inventory'):
            comparison_slices({}, board, 'board_', (1, 2))

    def test_reject_duplicate_empty_and_out_of_bounds_ranges(self):
        for spans in ([(1, 1), (1, 1)], [(1, 0)], [(-1, 1)], [(7, 2)]):
            with self.assertRaisesRegex(ValueError, 'Invalid test placement'):
                list(gaps(spans, 8, 'test'))
