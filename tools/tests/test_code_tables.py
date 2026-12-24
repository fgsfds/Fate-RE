"""Require one complete, relocation-free object for each read-only CODE table."""
import unittest
from unittest.mock import patch

from restore import registrations
from verify_c_suite import CODE_TABLES, verify_code_table


class CodeTableTests(unittest.TestCase):
    def test_focused_and_full_ranges_agree(self):
        entries = registrations()
        for name, (_, _, address, size, layout) in CODE_TABLES.items():
            position = address + 0x25600
            for start, symbol in layout:
                row = entries[symbol]
                self.assertEqual(row['object'], name)
                self.assertEqual(row['raw_offset'], position)
                self.assertEqual(start, position - address - 0x25600)
                self.assertGreater(row['bytes'], 0)
                position += row['bytes']
            self.assertEqual(position, address + size + 0x25600)

    def test_bitmap_tables_require_the_right_public_and_no_extra_payload(self):
        masks = bytes([255 >> i for i in range(8)] +
                      [256 - (128 >> i) for i in range(8)] +
                      [(2 << i) - 1 for i in range(8)])
        public = (5, 0, '_bitmap_edge_masks')
        address = 0x73b48
        image = bytes(0x25600 + address) + masks

        def check(data=masks, symbol=public, extra=b'', fixups=(), pointers=None):
            segments = [None] * 5 + [dict(name='_TEXT', cls='CODE', data=data), dict(data=extra)]
            with patch('verify_c_suite.read_object', return_value=(segments, [symbol])), \
                    patch('omf_fixups.read_fixups', return_value=fixups):
                return verify_code_table('bmpmasks', b'obj', image, pointers or {})

        self.assertEqual(check(), masks)
        for change in (dict(symbol=(5, 1, public[2])), dict(data=masks[:-1]), dict(data=masks[::-1]),
                       dict(extra=b'x'), dict(fixups=[object()]), dict(pointers={address: 0x10000})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(**change)
