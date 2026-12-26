"""Exercise x87 dispatch binding without requiring a Watcom installation."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bind_x87_dispatch import bind_x87_dispatch, target_addresses


class DispatchBinding(unittest.TestCase):
    def test_split_handler_keeps_its_entry_address(self):
        self.assertEqual(target_addresses()['fnsave'], 0x6872d)

    def test_state_entries_have_whole_owners_and_a_shared_decoder_symbol(self):
        from verify_c_leaf import CODE_OFFSETS, FUNCTION_ADDRESSES, X87_STATE_HANDLERS
        from verify_assembly_suite import ROUTINES
        self.assertEqual(CODE_OFFSETS['decode_next'] + 0x10000, FUNCTION_ADDRESSES['decode_next'])
        self.assertNotEqual(target_addresses()['fprem1'], target_addresses()['fprem'])
        for public, (start, size) in X87_STATE_HANDLERS.items():
            name = public.removeprefix('x87_target_').removesuffix('_')
            with self.subTest(name=name):
                self.assertEqual(target_addresses()[name], start)
                self.assertFalse(any(row[3] < start + size and start < row[3] + row[4] for row in ROUTINES))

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
        self.segments = [None] * 6 + [{'cls': 'CODE', 'data': bytes(992)}]
        self.publics = ((6, 0, '_x87_address_dispatch'), (6, 192, '_x87_memory_dispatch'),
                        (6, 448, '_x87_register_dispatch'), (6, 704, '_x87_sign_test_dispatch'),
                        (6, 736, '_x87_constant_dispatch'), (6, 768, '_x87_d9_stack_dispatch'),
                        (6, 800, '_x87_d9_math_dispatch'), (6, 832, '_x87_fnop_dispatch'),
                        (6, 864, '_x87_fucompp_dispatch'), (6, 896, '_x87_fpu_control_dispatch'),
                        (6, 928, '_x87_fcompp_dispatch'), (6, 960, '_x87_fnstsw_dispatch'))
        self.externals = (None, 'x87_target_example_')
        self.fixups = [SimpleNamespace(segment=6, offset=i*4, location=9, width=4,
                                       relative=False, frame=(1, 2), target=(2, 1),
                                       displacement=0) for i in range(248)]

    def bind(self):
        parsed = (self.segments, self.publics, self.externals, {2}, self.fixups)
        with patch('verify_c_leaf.parsed_leaf_object', return_value=parsed), \
                patch('bind_x87_dispatch.target_addresses', return_value={'example': 0x680ae}):
            return bind_x87_dispatch(b'fixture')

    def test_all_pointer_targets_are_bound(self):
        code, bindings = self.bind()
        self.assertEqual(len(bindings), 248)
        self.assertEqual(code, bytes.fromhex('ae800500') * 248)
        self.assertEqual(bindings[988], 0x580ae)

    def test_focused_checks_include_the_last_pointer_and_its_le_target(self):
        from bind_x87_dispatch import DISPATCH_TABLES, verify_dispatch_tables
        from restore import registrations
        code, bindings = self.bind()
        registered = registrations()
        exe = bytearray(0x90000)
        pointers = {}
        for label, start, address, size in DISPATCH_TABLES:
            raw = address + 0x25600
            self.assertEqual(registered[f'_x87_{label}_dispatch'],
                             dict(object='fpudisp', raw_offset=raw, bytes=size))
            exe[raw:raw+size] = code[start:start+size]
            pointers.update({address + i: bindings[start + i] + 0x10000 for i in range(0, size, 4)})
        with patch('bind_x87_dispatch.bind_x87_dispatch', return_value=(code, bindings)):
            rows = verify_dispatch_tables(b'fixture', exe, pointers)
            self.assertEqual((len(rows), sum(row[3] for row in rows)), (12, 248))
            pointers[0x693d5 + 28] += 1
            with self.assertRaisesRegex(ValueError, 'LE relocation'):
                verify_dispatch_tables(b'fixture', exe, pointers)
            pointers[0x693d5 + 28] -= 1
            exe[0x693d5 + 0x25600 + 31] ^= 1
            with self.assertRaisesRegex(ValueError, 'dispatch differs: fnstsw'):
                verify_dispatch_tables(b'fixture', exe, pointers)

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
        self.segments[6]['data'] = bytes(988) + b'\x01\x00\x00\x00'
        with self.assertRaisesRegex(ValueError, 'relocation form'):
            self.bind()


class D9Segments(unittest.TestCase):
    def setUp(self):
        from verify_c_leaf import X87_D9_HANDLERS
        self.segments = [None]
        self.publics = []
        for name, (_, size) in X87_D9_HANDLERS.items():
            self.publics.append((len(self.segments), 0, name))
            self.segments.append({'cls': 'CODE', 'data': bytes(size)})

    def verify(self):
        from verify_c_leaf import X87_D9_HANDLERS
        from verify_c_suite import verify_handler_segments
        with patch('verify_c_suite.read_object', return_value=(self.segments, self.publics)):
            verify_handler_segments(b'fixture', X87_D9_HANDLERS, 'D9')

    def test_whole_segments_only(self):
        self.verify()
        self.segments[1]['data'] += b'\x90'
        with self.assertRaisesRegex(ValueError, 'Invalid D9 segment'):
            self.verify()

    def test_folded_constants_are_rejected(self):
        # Two constants have identical lengths and distinct entry points.
        _, _, name = self.publics[3]
        self.publics[3] = (self.publics[2][0], 0, name)
        with self.assertRaisesRegex(ValueError, 'Invalid D9 segment'):
            self.verify()

    def test_extra_data_is_rejected(self):
        self.segments.append({'cls': 'DATA', 'data': b'x'})
        with self.assertRaisesRegex(ValueError, 'unowned bytes'):
            self.verify()

    def test_reordered_publics_are_rejected(self):
        self.publics.reverse()
        with self.assertRaisesRegex(ValueError, 'public order'):
            self.verify()


class ExtendedSegments(unittest.TestCase):
    def test_identical_compare_bodies_must_have_distinct_segments(self):
        from verify_c_leaf import X87_EXTENDED_HANDLERS as handlers
        from verify_c_suite import verify_handler_segments
        segments = [None] + [{'cls': 'CODE', 'data': bytes(size)} for _, size in handlers.values()]
        publics = [(index, 0, name) for index, name in enumerate(handlers, 1)]
        with patch('verify_c_suite.read_object', return_value=(segments, publics)):
            verify_handler_segments(b'fixture', handlers, 'transfer')
            publics[-1] = (publics[-2][0], 0, publics[-1][2])
            with self.assertRaisesRegex(ValueError, 'Invalid transfer segment'):
                verify_handler_segments(b'fixture', handlers, 'transfer')

    def test_new_register_groups_are_contiguous_and_disjoint(self):
        from verify_c_leaf import X87_REGISTER_GROUPS
        from verify_assembly_suite import ROUTINES
        for unit, (start, ops) in X87_REGISTER_GROUPS.items():
            address = start
            for name, size in ops:
                self.assertEqual(target_addresses()[name], address)
                address += size
            self.assertEqual(address, {'fpud8reg': 0x68a58, 'fpuddreg': 0x69182}[unit])
            self.assertFalse(any(row[3] < address and start < row[3] + row[4] for row in ROUTINES))


if __name__ == '__main__':
    unittest.main()
