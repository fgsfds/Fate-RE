import unittest
from unittest.mock import patch

from bind_initialized_data import bind_initialized_data
from omf_fixups import Fixup


class InitializedDataBinding(unittest.TestCase):
    def bind(self, fixes, symbols=None, payload=b'\x04\0\0\0'):
        segments = [None, {'cls': 'DATA', 'data': payload}]
        with patch('bind_initialized_data.read_object', return_value=(segments, [(1, 0, '_table')])), \
             patch('bind_initialized_data.read_externals', return_value=[None, '_table']), \
             patch('bind_initialized_data.read_fixups', return_value=fixes):
            return bind_initialized_data(b'', '_table', len(payload),
                                         {'_table': 0x100} if symbols is None else symbols)

    def test_external_with_addend(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        self.assertEqual(self.bind([fix]), (b'\x04\x01\0\0', {0: 0x104}))

    def test_unknown_target(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        with self.assertRaisesRegex(ValueError, 'Unknown DATA pointer'):
            self.bind([fix], {})

    def test_rejects_overlaps_and_relative_fixups(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        relative = Fixup(1, 0, 4, 9, True, (1, 2), (2, 1), 0)
        for fixes in ([fix, fix], [relative]):
            with self.subTest(fixes=fixes), self.assertRaisesRegex(ValueError, 'Unsupported DATA pointer'):
                self.bind(fixes)
