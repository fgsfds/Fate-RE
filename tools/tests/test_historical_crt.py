"""Validate historical runtime attribution without requiring vendor media."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import struct

import historical_crt as crt
from build_object_images import remaining_slices, read_inventory


class HistoricalRuntime(TestCase):
    def test_inventory_ownership_and_totals(self):
        rows = crt.inventory()
        self.assertEqual(sum(r['size'] for r in rows), 2263)
        self.assertEqual(len({r['name'] for r in rows}), 5)
        assembly = read_inventory('matching-assembly')
        intervals = []
        for row in rows:
            start = row['address'] + crt.RAW_BIAS
            end = start + row['size']
            intervals.append((start, end))
            owners = sorted([int(r['raw_offset'], 16), r['bytes']] for r in assembly
                            if int(r['raw_offset'], 16) < end
                            and int(r['raw_offset'], 16) + r['bytes'] > start)
            self.assertEqual(owners, row['owners'])
            cursor = start
            for offset, size in owners:
                self.assertLessEqual(offset, cursor)
                self.assertGreater(offset + size, cursor)
                cursor = min(end, offset + size)
            self.assertEqual(cursor, end)
        ordered = sorted(intervals)
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:])))
        self.assertEqual(crt.report()['source_credit_bytes'], 0)

    def test_partial_and_overlapping_replacements(self):
        self.assertEqual(list(remaining_slices(10, b'abcdefghij', [(8, 12), (11, 15), (18, 25)])),
                         [(15, b'fgh')])
        self.assertEqual(list(remaining_slices(10, b'abc', [(0, 20)])), [])
        self.assertEqual(list(remaining_slices(10, b'abc', [])), [(10, b'abc')])

    def test_unpinned_archive_rejected(self):
        with self.assertRaisesRegex(ValueError, 'pinned'):
            crt.bind_members(b'not a library')

    def test_symbolic_bindings_and_rejection(self):
        member = b'test member'
        fixes = [SimpleNamespace(segment=1, width=4, location=9, offset=i * 4,
                                 relative=bool(i), frame=(5, None), target=(0, 1),
                                 displacement=0) for i in range(2)]
        expected = [dict(site=i * 4, relative=bool(i), frame=[5, None], target=[0, 1],
                         displacement=0, original=0, object=1, offset=0x1020)
                    for i in range(2)]
        row = dict(name='test', member_offset=0, member_size=len(member),
                   sha256=crt.sha(member), publics=[], size=8, address=0x11000,
                   fixups=expected)
        segments = [None, dict(cls='CODE', data=bytes(8))]
        with patch.object(crt, 'LIB_SHA256', crt.sha(member)), \
             patch.object(crt, 'inventory', return_value=[row]), \
             patch.object(crt, 'read_object', return_value=(segments, [])), \
             patch.object(crt, 'read_fixups', return_value=fixes):
            address, code = crt.bind_members(member)[0]
            self.assertEqual(address, 0x11000 + crt.RAW_BIAS)
            self.assertEqual(struct.unpack('<II', code), (0x1020, 0x18))
            expected[1]['target'] = [0, 2]
            with self.assertRaisesRegex(ValueError, 'fixup differs'):
                crt.bind_members(member)
