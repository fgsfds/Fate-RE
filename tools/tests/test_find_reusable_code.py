import unittest
from pathlib import Path
from unittest.mock import patch

import find_reusable_code as search


class InstructionWindowTests(unittest.TestCase):
    def test_excludes_control_flow_and_relocations(self):
        code = bytes.fromhex('31c9 31d2 6655 cd10 665d eb00 90 c3')
        windows = list(search.instruction_windows(code, {4, 5}, 2, 16))
        self.assertTrue(any(start == 0 and end == 4 for start, end, _ in windows))
        self.assertTrue(all(not (start <= 4 < end) for start, end, _ in windows))
        self.assertTrue(all(not (start < 12 and end > 10) for start, end, _ in windows))

    def test_respects_instruction_and_size_bounds(self):
        code = bytes.fromhex('b801000000 31c9 90 c3')
        windows = list(search.instruction_windows(code, set(), 3, 7))
        self.assertTrue(any(start == 0 and end == 7 for start, end, _ in windows))
        self.assertTrue(all(3 <= end - start <= 7 for start, end, _ in windows))
        self.assertTrue(all(start != 1 for start, _, _ in windows))


class SearchObjectTests(unittest.TestCase):
    def test_native_ranges_exclude_inline_and_unmatched_bytes(self):
        segments = [None, {'data': b'abcdef'}]
        publics = [(1, 0, 'example_')]
        row = {'symbol': 'example_', 'status': 'measured', 'bytes': 6,
               'raw_offset': '0x0', 'inline_offsets': [[1, 3]]}
        self.assertEqual(search.native_ranges([row], publics, segments, [], b'abcdef')[1],
                         [(0, 6, {1, 2})])
        self.assertFalse(search.native_ranges([row], publics, segments, [], b'abcdeg'))
        self.assertFalse(search.native_ranges([dict(row, status='unknown')], publics, segments, [], b'abcdef'))

    def test_unsupported_is_strict_by_default(self):
        with patch.object(Path, 'read_bytes', return_value=b'object'), \
                patch.object(search, 'parsed_leaf_object', side_effect=ValueError('LIDATA not supported')):
            with self.assertRaisesRegex(ValueError, 'LIDATA'):
                search.read_search_object(Path('sample.obj'))

    def test_opt_in_skip_warns(self):
        with patch.object(Path, 'read_bytes', return_value=b'object'), \
                patch.object(search, 'parsed_leaf_object', side_effect=ValueError('LIDATA not supported')):
            with self.assertWarnsRegex(UserWarning, 'sample.obj.*LIDATA'):
                self.assertIsNone(search.read_search_object(Path('sample.obj'), True))

    def test_other_errors_are_never_skipped(self):
        with patch.object(Path, 'read_bytes', return_value=b'object'), \
                patch.object(search, 'parsed_leaf_object', side_effect=ValueError('invalid record')):
            with self.assertRaisesRegex(ValueError, 'invalid record'):
                search.read_search_object(Path('sample.obj'), True)


if __name__ == '__main__':
    unittest.main()
