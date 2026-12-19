"""Keep projection spans bounded and the branch-owning context fixed."""
import unittest

from held_projection import SIZE, SPANS, check_layout


class HeldProjection(unittest.TestCase):
    def test_exact_layout(self):
        check_layout()
        self.assertEqual(sum(stop - start for _, _, start, stop, _ in SPANS), SIZE)
        self.assertEqual([stop - start for _, _, start, stop, _ in SPANS], [472, 44, 30, 613])

    def test_gap_overlap_empty_or_outside(self):
        for row, index, value in ((1, 4, 0x1d9), (1, 4, 0x1d7), (1, 2, 0x204),
                                  (2, 2, -1), (2, 3, SIZE), (3, 3, SIZE - 1)):
            with self.subTest(row=row, field=index, value=value), self.assertRaises(ValueError):
                spans = [list(x) for x in SPANS]
                spans[row][index] = value
                check_layout(spans)

    def test_cannot_move_an_outer_call(self):
        spans = [list(x) for x in SPANS]
        # Move the finish source by one byte without changing the length.
        spans[-1][2] -= 1
        spans[-1][3] -= 1
        with self.assertRaisesRegex(ValueError, 'branch placement'):
            check_layout(spans)
