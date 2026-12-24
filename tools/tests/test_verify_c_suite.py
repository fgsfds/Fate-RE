import unittest
from test_match_objects import record
from verify_c_leaf import INTERNAL_LEAF_JUMPS, LEAF_CODE_SLICES, LEAVES
from verify_c_suite import (COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, NETWORK_PACKET_GROUP,
                            OBJECT_NAMES, verify_group_layout)


def fixture(second=4, size=8):
    blob = record(0x96, b'\x05_TEXT\x04CODE')
    blob += record(0x99, b'\x69'+size.to_bytes(4, 'little')+b'\x01\x02\x00')
    blob += record(0xa1, b'\x01'+bytes(4)+bytes(size))
    blob += record(0x91, b'\x00\x01\x01a'+bytes(5)+b'\x01b'+second.to_bytes(4, 'little')+b'\x00')
    return blob


class CompilerGroups(unittest.TestCase):
    def test_video_groups_preserve_the_complete_adjacent_procedures(self):
        for unit, origin, size in (('vesabios', 0x6901d, 751), ('vesapage', 0x6973c, 228)):
            extent, symbols = GROUPS[unit]
            self.assertEqual(extent, size)
            cursor = origin
            for symbol in symbols:
                self.assertEqual(OBJECT_NAMES[symbol], unit)
                self.assertEqual(LEAVES[symbol][0], cursor)
                self.assertNotIn(symbol, LEAF_CODE_SLICES)
                self.assertNotIn(symbol, INTERNAL_LEAF_JUMPS)
                cursor += LEAVES[symbol][1]
            self.assertEqual(cursor, origin + size)

    def test_packet_group_uses_whole_adjacent_publics_and_compiler_returns(self):
        start = LEAVES['netinitconnection_'][0]
        position = 0
        self.assertEqual(len(NETWORK_PACKET_GROUP), 11)
        self.assertEqual(LEAVES['getpacket_'], (0x67f85, 1429))
        for symbol, offset in NETWORK_PACKET_GROUP:
            with self.subTest(symbol=symbol):
                self.assertEqual(OBJECT_NAMES[symbol], 'netinitc')
                self.assertEqual(position, offset)
                self.assertEqual(LEAVES[symbol][0], start + offset)
                self.assertNotIn(symbol, LEAF_CODE_SLICES)
                self.assertNotIn(symbol, INTERNAL_LEAF_JUMPS)
            position += LEAVES[symbol][1]
        self.assertEqual(position, 4727)

    def test_line_prefix_slice_checks_the_full_compiler_public_extent(self):
        self.assertEqual(GROUPS['gfxlpre'], (184, ('dispatch_device_line_prefix_',)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['gfxlpre'],
                         (('dispatch_device_line_prefix_', 0),))

    def test_slope_setup_c_public_has_exact_compiler_extent(self):
        self.assertEqual(GROUPS['slpcfg'], (140, ('setupslopevlin_', 'setupslopevlin2_')))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['slpcfg'],
                         (('setupslopevlin_', 0), ('setupslopevlin2_', 69)))

    def test_exact_layout(self):
        verify_group_layout(fixture(), 8, [('a', 0), ('b', 4)])

    def test_exact_shared_body_layout(self):
        verify_group_layout(fixture(second=0, size=1), 1, [('a', 0), ('b', 0)])
        with self.assertRaisesRegex(ValueError, 'public'):
            verify_group_layout(fixture(second=1, size=1), 1, [('a', 0), ('b', 0)])

    def test_reject_moved_public(self):
        with self.assertRaisesRegex(ValueError, 'public'):
            verify_group_layout(fixture(second=5), 8, [('a', 0), ('b', 4)])

    def test_reject_extra_tail(self):
        with self.assertRaisesRegex(ValueError, 'size'):
            verify_group_layout(fixture(size=9), 8, [('a', 0), ('b', 4)])

    def test_reject_extra_public(self):
        with self.assertRaisesRegex(ValueError, 'public'):
            verify_group_layout(fixture(), 8, [('a', 0)])

    def test_reject_embedded_data(self):
        blob = fixture()+record(0x99, b'\x69\x01\x00\x00\x00\x01\x01\x00')
        with self.assertRaisesRegex(ValueError, 'non-code'):
            verify_group_layout(blob, 8, [('a', 0), ('b', 4)])
