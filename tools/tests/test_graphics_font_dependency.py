"""Check complete vendor segments and reject unsupported or missing references."""
from pathlib import Path
from struct import pack
import unittest

from graphics_font_dependency import GRAPH_LIBRARY, load_fonts, member_data
from omf_fixups import decode


class FontMembers(unittest.TestCase):
    def test_full_library(self):
        blob = (Path(__file__).resolve().parents[2] / GRAPH_LIBRARY).read_bytes()
        rows = list(load_fonts(blob))
        self.assertEqual([len(row[3]) for row in rows], [2598, 3224, 3584])
        _, _, ds, font, refs = rows[1]
        self.assertEqual(refs, {3202: ds + 2048, 3206: ds})
        self.assertEqual(font[3202:], pack('<II', ds + 2048, ds) + bytes(14))
        with self.assertRaisesRegex(ValueError, 'hash'):
            list(load_fonts(blob[:-1]))

    def test_386_dialect_is_explicit(self):
        field = bytes.fromhex('d4 03 50 01 00 08 00 00')
        ordinary, = decode(field, True, (1, 90, 8), {})
        extended, = decode(field, True, (1, 90, 8), {}, metaware=True)
        self.assertEqual((ordinary.location, ordinary.width), (5, 2))
        self.assertEqual((extended.location, extended.width, extended.offset), (9, 4, 93))
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            decode(field, True, (1, 90, 6), {}, metaware=True)

    def test_symbolic_target_moves_with_data(self):
        def record(kind, body):
            return pack('<BH', kind, len(body) + 1) + body + b'\0'

        header = record(0x88, b'\x80\xaa80386')
        fields = record(0xa0, b'\1' + bytes(12))
        end = record(0x8a, b'\0')
        ref = b'\xd4\0\x50\1' + pack('<I', 4)
        for base in (0, 0x10000):
            body, targets = member_data(header + fields + record(0x9c, ref) + end, 8, base)
            self.assertEqual(body, pack('<II', base + 4, 0))
            self.assertEqual(targets, {0: base + 4})
        for broken in (ref + ref, ref[:3] + b'\2' + ref[4:], ref[:4] + pack('<I', 8)):
            with self.assertRaises(ValueError):
                member_data(header + fields + record(0x9c, broken) + end, 8, 0)
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            member_data(header + fields + end, 9, 0)
