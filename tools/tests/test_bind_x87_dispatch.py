"""Exercise x87 dispatch binding without requiring a Watcom installation."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bind_x87_dispatch import bind_x87_dispatch, target_addresses


class DispatchBinding(unittest.TestCase):
    def test_split_handler_keeps_its_entry_address(self):
        self.assertEqual(target_addresses()['fnsave'], 0x6872d)

    def test_whole_arithmetic_handlers_resolve_from_their_exported_names(self):
        from verify_c_leaf import X87_POP_GROUPS
        from verify_assembly_suite import ROUTINES
        for start, names in X87_POP_GROUPS.values():
            for i, symbol in enumerate(names):
                name = symbol.removeprefix('x87_target_').removesuffix('_')
                with self.subTest(name=name):
                    address = start + 75 * i - 0x25600
                    self.assertEqual(target_addresses()[name], address)
                    self.assertFalse(any(address <= row[3] < address + 75 for row in ROUTINES))

    def setUp(self):
        self.segments = [None] * 6 + [{'cls': 'CODE', 'data': bytes(704)}]
        self.publics = ((6, 0, '_x87_address_dispatch'), (6, 192, '_x87_memory_dispatch'),
                        (6, 448, '_x87_register_dispatch'))
        self.externals = (None, 'x87_target_example_')
        self.fixups = [SimpleNamespace(segment=6, offset=i*4, location=9, width=4,
                                       relative=False, frame=(1, 2), target=(2, 1),
                                       displacement=0) for i in range(176)]

    def bind(self):
        parsed = (self.segments, self.publics, self.externals, {2}, self.fixups)
        with patch('verify_c_leaf.parsed_leaf_object', return_value=parsed), \
                patch('bind_x87_dispatch.target_addresses', return_value={'example': 0x680ae}):
            return bind_x87_dispatch(b'fixture')

    def test_all_pointer_targets_are_bound(self):
        code, bindings = self.bind()
        self.assertEqual(len(bindings), 176)
        self.assertEqual(code, bytes.fromhex('ae800500') * 176)
        self.assertEqual(bindings[700], 0x580ae)

    def test_missing_relocation_is_rejected(self):
        self.fixups.pop()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            self.bind()

    def test_non_pointer_relocation_is_rejected(self):
        self.fixups[3].relative = True
        with self.assertRaisesRegex(ValueError, 'relocation form'):
            self.bind()

    def test_unknown_handler_is_rejected(self):
        self.externals = (None, 'x87_target_unknown_')
        with self.assertRaisesRegex(ValueError, 'Unresolved'):
            self.bind()

    def test_nonzero_addend_is_rejected(self):
        self.segments[6]['data'] = b'\x01' + bytes(703)
        with self.assertRaisesRegex(ValueError, 'relocation form'):
            self.bind()


if __name__ == '__main__':
    unittest.main()
