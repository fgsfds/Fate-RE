import unittest
from unittest.mock import patch

from bind_initialized_data import bind_data_fields, bind_initialized_data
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

    def test_pooled_and_external_data_fields(self):
        fixes = [Fixup(4, 0, 4, 9, False, (1, 2), (0, 2), 0),
                 Fixup(4, 4, 4, 9, False, (1, 2), (2, 1), 0)]
        actual = bind_data_fields(4, b'\x03\0\0\0\x10\0\0\0', [None, '_rows'], fixes,
                                  {'_rows': 0x100, '_names': 0x200},
                                  constants={2: ('_names', b'AB\0C\0')})
        self.assertEqual(actual, (b'\x03\x02\0\0\x10\x01\0\0', {0: 0x203, 4: 0x110}))

    def test_rejects_unknown_pool_and_non_string_offsets(self):
        for segment, addend in ((3, 0), (2, 1), (2, 2), (2, 5), (2, 0xffffffff)):
            fix = Fixup(4, 0, 4, 9, False, (1, 2), (0, segment), 0)
            with self.subTest(segment=segment, addend=addend), self.assertRaises(ValueError):
                bind_data_fields(4, addend.to_bytes(4, 'little'), [None], [fix],
                                 {'_names': 8}, constants={2: ('_names', b'AB\0C\0')})

    def test_key_menu_only_accepts_the_empty_label(self):
        from verify_key_bindings import pool_anchor
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (0, 2), 0)
        pool = dict(name='CONST', cls='DATA', data=bytes(719))
        self.assertEqual(pool_anchor([None, None, pool], fix, bytes(4)), '_key_blank_name')
        for bad in (dict(pool, name='_DATA'), dict(pool, cls='CODE'),
                    dict(pool, data=b'x' + bytes(718)), dict(pool, data=bytes(718))):
            with self.assertRaises(ValueError):
                pool_anchor([None, None, bad], fix, bytes(4))
        with self.assertRaises(ValueError):
            pool_anchor([None, None, pool], fix, b'\1\0\0\0')

    def test_rejects_overlaps_and_relative_fixups(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        relative = Fixup(1, 0, 4, 9, True, (1, 2), (2, 1), 0)
        for fixes in ([fix, fix], [relative]):
            with self.subTest(fixes=fixes), self.assertRaisesRegex(ValueError, 'Unsupported DATA pointer'):
                self.bind(fixes)
