import hashlib
from pathlib import Path
import unittest

from historical_vendor import bind_members
from omf_metaware import extended_records, record_features
from test_match_objects import record


class MetaWare(unittest.TestCase):
    def test_requires_marker_and_complete_records(self):
        with self.assertRaisesRegex(ValueError, 'marker'):
            extended_records(record(0x98, b''))
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            extended_records(b'\x88\x04\x00')

    def test_converts_offset_tags_only_after_marker(self):
        marker = record(0x88, b'\x80\xaa80386')
        original = record(0x98, b'abc') + marker + record(0x98, b'def')
        result = extended_records(original)
        self.assertEqual(result[0], 0x98)
        self.assertEqual(result[-7], 0x99)
        with self.assertRaisesRegex(ValueError, 'iterated'):
            extended_records(marker + record(0xa2, b''))

    def test_record_features_ignore_payload_lookalikes(self):
        marker = b'\x80\xaa80386'
        self.assertEqual(record_features(record(0xa0, marker)), (False, False))
        self.assertEqual(record_features(record(0x88, marker) + record(0xa2, b'')), (True, True))
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            record_features(b'\x88\x05\x00')

    def test_pinned_graph_member(self):
        root = Path(__file__).resolve().parents[2]
        library = (root / 'tools/inputs/watcom/lib386/dos/GRAPH.LIB').read_bytes()
        parts = bind_members('graphics105', library)
        self.assertEqual(sum(len(b) for _, b in parts), 3035)
        occupied = {offset + i for offset, data in parts for i in range(len(data))}
        for start, size in ((0x9755f, 4), (0x9781b, 4), (0x99148, 24)):
            self.assertTrue(occupied.isdisjoint(range(start, start + size)))
        multiply, = (b[0x993cd - a:0x99444 - a] for a, b in parts
                     if a <= 0x993cd and a + len(b) >= 0x99444)
        import json
        inventory = json.loads((root / 'tools/data/matching-assembly.json').read_text())
        row, = (r for r in inventory['spans'] if r['raw_offset'] == '0x993cd')
        self.assertEqual(hashlib.sha256(multiply).hexdigest(), row['sha256'])

    def test_pinned_clib105_members(self):
        root = Path(__file__).resolve().parents[2]
        library = (root / 'tools/inputs/watcom/lib386/dos/CLIB3R.LIB').read_bytes()
        self.assertEqual(sum(len(data) for _, data in bind_members('clib105', library)), 1083)
        with self.assertRaisesRegex(ValueError, 'library hash'):
            bind_members('clib105', library[:-1])

    def test_pinned_emu387_code_segment(self):
        root = Path(__file__).resolve().parents[2]
        library = (root / 'tools/inputs/watcom/lib386/dos/EMU387.LIB').read_bytes()
        selected = list(bind_members('emu387', library))
        self.assertEqual(sum(len(data) for _, data in selected), 4877)
        occupied = {offset + i for offset, data in selected for i in range(len(data))}
        for start, size in ((0x8e643, 38), (0x8e9f5, 73), (0x8eaa3, 42)):
            self.assertTrue(occupied.isdisjoint(range(start, start + size)))
