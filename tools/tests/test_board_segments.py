"""Check the independent entry points in the per-board script objects."""
import unittest
from unittest.mock import patch

from verify_c_suite import verify_board_segments


class BoardSegments(unittest.TestCase):
    def setUp(self):
        self.segments = [None, {'cls': 'CODE', 'data': b'\xc3'},
                         {'cls': 'CODE', 'data': b'\xc3'}]
        self.publics = [(2, 0, 'update_board_2_script_'), (1, 0, 'update_board_1_script_')]

    def verify(self):
        with patch('verify_c_suite.read_object', return_value=(self.segments, self.publics)):
            verify_board_segments(b'fixture', (1, 2))

    def test_independent_returns(self):
        self.verify()

    def test_coalesced_entries(self):
        self.publics[0] = (1, 0, 'update_board_2_script_')
        with self.assertRaisesRegex(ValueError, 'Invalid Level script segment'):
            self.verify()

    def test_reversed_physical_order(self):
        self.publics = [(3 - seg, 0, name) for seg, _, name in self.publics]
        with self.assertRaisesRegex(ValueError, 'segment order'):
            self.verify()

    def test_padding_in_place_of_return(self):
        self.segments[1]['data'] = b'\x90'
        with self.assertRaisesRegex(ValueError, 'must return'):
            self.verify()

    def test_unaccounted_code(self):
        self.segments.append({'cls': 'CODE', 'data': b'\xc3'})
        with self.assertRaisesRegex(ValueError, 'unowned bytes'):
            self.verify()

    def test_invalid_segment_index(self):
        self.publics[0] = (3, 0, 'update_board_2_script_')
        with self.assertRaisesRegex(ValueError, 'Invalid Level script segment'):
            self.verify()
