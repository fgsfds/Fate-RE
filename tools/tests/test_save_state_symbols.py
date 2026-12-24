"""Independent evidence for the serialized variable names and storage extents."""
from copy import deepcopy
import unittest

from check_save_field_io import DS, verify_fixed_fields
from verify_c_leaf import DATA_OFFSETS, SAVE_FIELD_LAYOUT


class SaveStateSymbols(unittest.TestCase):
    def setUp(self):
        self.layout = deepcopy(SAVE_FIELD_LAYOUT)
        self.offsets = DATA_OFFSETS.copy()
        self.pointers = {row['address'] + 11: DS + row['data_offset']
                         for routine in self.layout['routines'] for run in routine['runs']
                         for row in run['records']}

    def verify(self):
        return verify_fixed_fields(self.layout, self.offsets, self.pointers)

    def test_all_fixed_sized_transfers_have_symbols(self):
        self.assertEqual(self.verify(), 443)
        del self.offsets['_player_x']
        with self.assertRaisesRegex(AssertionError, 'save field symbol'):
            self.verify()

    def test_paired_names_must_agree_with_the_player_context(self):
        a, b = '_activation_near_sprite', '_activation_near_wall'
        self.offsets[a], self.offsets[b] = self.offsets[b], self.offsets[a]
        for routine in self.layout['routines']:
            for run in routine['runs']:
                for row in run['records']:
                    if '_' + row['name'] in (a, b):
                        row['data_offset'] = self.offsets['_' + row['name']]
        with self.assertRaisesRegex(AssertionError, 'player field'):
            self.verify()

    def test_an_interior_reference_invalidates_opaque_storage(self):
        self.pointers[0x10000] = DS + self.offsets['_save_state_5addc'] + 1
        with self.assertRaisesRegex(AssertionError, 'opaque field references'):
            self.verify()

    def test_cursor_and_order_are_distinct_invariants(self):
        first = self.layout['routines'][0]['runs'][0]
        first['records'].reverse()
        with self.assertRaisesRegex(AssertionError, 'save field order'):
            self.verify()
        first['records'].reverse()
        next(iter(first['private_fixups'].values()))[0] = '_first_player'
        with self.assertRaisesRegex(AssertionError, 'save cursor symbol'):
            self.verify()
