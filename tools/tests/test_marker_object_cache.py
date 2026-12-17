import unittest
from unittest.mock import patch

import compare_watcom_markers as markers
from test_watcom_marker_retry import object_with_code


class MarkerObjectCache(unittest.TestCase):
    def test_cache_is_keyed_by_complete_object_bytes(self):
        first = object_with_code(bytes.fromhex('90c3'))
        second = object_with_code(bytes.fromhex('40c3'))
        markers.object_metadata.cache_clear()
        self.addCleanup(markers.object_metadata.cache_clear)
        with patch.object(markers, 'read_object', wraps=markers.read_object) as parse:
            original = markers.object_metadata(first)
            self.assertIs(markers.object_metadata(bytes(first)), original)
            self.assertNotEqual(markers.object_metadata(second)[0], original[0])
            self.assertEqual(parse.call_count, 2)

    def test_index_orders_relocations_and_preserves_first_public(self):
        from types import SimpleNamespace

        markers.object_index.cache_clear()
        self.addCleanup(markers.object_index.cache_clear)
        fixups = tuple(SimpleNamespace(segment=s, offset=o) for s, o in ((1, 9), (2, 4), (1, 2)))
        metadata = ([], [(1, 5, 'entry'), (1, 12, 'next'), (2, 0, 'entry')], fixups, ())
        with patch.object(markers, 'object_metadata', return_value=metadata):
            names, publics, relocations, offsets = markers.object_index(b'indexed')
        self.assertEqual(names['entry'], (1, 5))
        self.assertEqual(publics, {1: (5, 12), 2: (0,)})
        self.assertEqual(offsets, {1: (2, 9), 2: (4,)})
        self.assertEqual([f.offset for f in relocations[1]], [2, 9])

    def test_invalid_objects_are_not_cached(self):
        markers.object_metadata.cache_clear()
        self.addCleanup(markers.object_metadata.cache_clear)
        with patch.object(markers, 'read_object', side_effect=ValueError('invalid')) as parse:
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, 'invalid'):
                    markers.object_metadata(b'invalid')
            self.assertEqual(parse.call_count, 2)
