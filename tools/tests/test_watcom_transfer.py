import unittest
from types import SimpleNamespace
from unittest.mock import patch

import review_watcom_transfer as review


class TransferTests(unittest.TestCase):
    def test_reviewed_instruction_transfer(self):
        with (patch.object(review, 'read_object', return_value=([], [])),
              patch.object(review, 'read_fixups', return_value=[]),
              patch.object(review, 'read_externals', return_value=[]),
              patch.object(review, 'compare', return_value=(4, 3, [(0, 3)], [], 1)),
              patch.object(review, 'decode', return_value=SimpleNamespace(
                  instructions=[SimpleNamespace(address=i) for i in (0, 1, 2, 3)]))):
            result = review.transfer(b'a', b'b', b'm', 'sample_', 1, 2)
            self.assertEqual(result['inline_offsets'], [[0, 1], [2, 3]])
            self.assertEqual(result['inline_bytes'], 2)
            with self.assertRaisesRegex(ValueError, 'outside measured'):
                review.transfer(b'a', b'b', b'm', 'sample_', 3, 4)

    def test_reject_different_objects(self):
        with patch.object(review, 'read_object', side_effect=[([], []), ([1], [])]):
            with self.assertRaisesRegex(ValueError, 'Ordinary objects differ'):
                review.transfer(b'a', b'b', b'm', 'sample_', 0, 1)

    def test_disjoint_transfers_check_new_markers(self):
        row = dict(bytes=6, previous_inline=6, transferred=[1, 2],
                   inline_offsets=[[0, 1], [2, 6]])
        with (patch.object(review, 'transfer', return_value=row),
              patch.object(review, 'compare', return_value=(6, 3, [(0, 1), (4, 6)], [], 1))):
            result = review.transfer_ranges(b'a', b'b', b'm', b'n', 'sample_', [(1, 2), (2, 4)])
            self.assertEqual(result['inline_offsets'], [[0, 1], [4, 6]])
            with self.assertRaisesRegex(ValueError, 'disjoint'):
                review.transfer_ranges(b'a', b'b', b'm', b'n', 'sample_', [(1, 3), (2, 4)])
        with (patch.object(review, 'transfer', return_value=row),
              patch.object(review, 'compare', return_value=(6, 4, [(0, 4)], [], 1))):
            with self.assertRaisesRegex(ValueError, 'New marker'):
                review.transfer_ranges(b'a', b'b', b'm', b'n', 'sample_', [(1, 2), (2, 4)])


if __name__ == '__main__':
    unittest.main()
