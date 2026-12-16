import unittest
from unittest.mock import patch
from test_match_objects import record
from verify_c_leaf import (
    CODE_OFFSETS, FUNCTION_ADDRESSES, INTERNAL_EPILOGUE_ALIASES, INTERNAL_LEAF_JUMPS, INTERNAL_SHORT_RETURNS, LEAVES, LEAF_ENTRY_PREFIXES, LEAF_ENTRY_PREFIX_FIXUPS, LEAF_CODE_SLICES, LEAF_CONTEXT_FIXUPS, leaf_public_name,
    bind_leaf, bind_leaf_details, bind_short_returns, verify_leaf_relocations,
)


def fixture(fixup=bytes.fromhex('e4 00 14 01 01'), code=b'\x04\x00\x00\x00',
            *, name=b'leaf', external=b'global'):
    blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
    blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\x01\x02\x00')
    blob += record(0x9a, b'\x03')
    blob += record(0x8c, bytes((len(external),)) + external + b'\x00')
    blob += record(0xa1, b'\x01' + bytes(4) + code)
    blob += record(0x91, b'\x00\x01' + bytes((len(name),)) + name + bytes(5))
    # Use an explicit external target, not a segment target.
    blob += record(0x9d, fixup)
    return blob


class CompiledLeaf(unittest.TestCase):
    def test_private_prefix_requires_first_public_at_pinned_offset(self):
        from verify_c_leaf import private_code_start

        publics = ((1, 20, 'example_'), (2, 0, 'other_'))
        with patch.dict('verify_c_leaf.LEAF_PRIVATE_PREFIXES', {'example_': 20}):
            self.assertEqual(private_code_start('example_', 1, 20, publics), 0)
            self.assertEqual(private_code_start('ordinary_', 1, 20, publics), 20)
            with self.assertRaises(ValueError):
                private_code_start('example_', 1, 19, publics)
            with self.assertRaises(ValueError):
                private_code_start('example_', 1, 20, publics + ((1, 0, 'earlier_'),))

    def test_profile_two_movement_uses_complete_contexts_and_no_snapshot_aliases(self):
        import actor_profile_two_movement as movement
        from verify_c_leaf import LEAF_CONTEXT_RECORD_SHA256
        from verify_c_suite import OBJECT_NAMES

        previous = 0
        objects = set()
        for symbol, unit, start, offset, size in movement.placements():
            self.assertEqual(previous, start)
            self.assertGreater(size, 0)
            public, length, _ = movement.PUBLICS[unit]
            self.assertLessEqual(offset + size, length)
            self.assertEqual(LEAVES[symbol], (0x3a150 + start, size))
            self.assertEqual(LEAF_CODE_SLICES[symbol], (public, offset, offset + size, length))
            self.assertEqual(OBJECT_NAMES[symbol], unit)
            self.assertEqual(LEAF_CONTEXT_RECORD_SHA256[public], movement.RECORDS[public])
            objects.add(unit)
            previous += size
        self.assertEqual(previous, 2241)
        self.assertEqual(objects, set(movement.PUBLICS))
        for old in ('mode_two_sprite_snapshot_a_', 'mode_two_sprite_snapshot_b_'):
            self.assertNotIn(old, LEAVES)
            self.assertNotIn(old, LEAF_CODE_SLICES)
            self.assertNotIn(old, OBJECT_NAMES)

    def test_actor_angle_normalization_slices_are_registered_c(self):
        from verify_c_suite import OBJECT_NAMES
        expected = {
            'actor_angle_normalize_mode_two_three_': (0x3c2da, 38),
            'actor_angle_normalize_mode_one_three_': (0x3e269, 38),
            'actor_angle_normalize_mode_one_six_': (0x3e8be, 38),
        }
        for symbol, span in expected.items():
            self.assertEqual(LEAVES[symbol], span)
            self.assertEqual(LEAF_CODE_SLICES[symbol],
                             ('update_actor_common_', 0x10a, 0x130, 697))
            self.assertEqual(leaf_public_name(symbol), 'update_actor_common_')
            self.assertEqual(OBJECT_NAMES[symbol], 'actcomm')

    def test_actor_common_compiler_spans_are_registered_at_profile_placements(self):
        from verify_c_suite import OBJECT_NAMES
        expected = {
            'actor_common_mode_two_four_1735b_': (0x1735b, 0x114),
            'actor_common_mode_one_four_1860e_': (0x1860e, 0x114),
        }
        for symbol, (address, c_start) in expected.items():
            self.assertEqual(LEAVES[symbol], (address + 0x25600, 28))
            self.assertEqual(LEAF_CODE_SLICES[symbol],
                             ('update_actor_common_', c_start, c_start + 28, 697))
            self.assertEqual(leaf_public_name(symbol), 'update_actor_common_')
            self.assertEqual(OBJECT_NAMES[symbol], 'actcomm')

    def test_allocate_dos_buffer_exact_span_has_no_relocations(self):
        self.assertEqual(LEAVES['allocate_dos_buffer_'], (0x8bb4a, 54))
        self.assertEqual(LEAF_CONTEXT_FIXUPS['allocate_dos_buffer_'], {})

    def test_dispatch_device_line_setup_prefix_is_registered_at_original_span(self):
        symbol = 'dispatch_device_line_prefix_'
        self.assertEqual(FUNCTION_ADDRESSES[symbol], 0x71d0f)
        self.assertEqual(FUNCTION_ADDRESSES['execute_graphics_line_kernel_'], 0x73988)
        self.assertEqual(FUNCTION_ADDRESSES['end_graphics_device_'], 0x7005b)
        self.assertEqual(CODE_OFFSETS[symbol], 0x9730f)
        self.assertEqual(LEAVES[symbol], (0x9730f, 62))
        self.assertEqual(LEAF_CODE_SLICES[symbol], (symbol, 0, 62, 184))
        self.assertEqual(LEAF_CONTEXT_FIXUPS[symbol], {
            0x12: ('begin_graphics_device_', True),
            0x1c: ('_graphics_device', False),
            0x23: ('_drawing_action', False),
            0x90: ('_pixel_mask', False),
            0x97: ('_pixel_color', False),
            0x9f: ('_pixel_selector', False),
            0xa4: ('_pixel_address', False),
            0xa9: ('execute_graphics_line_kernel_', True),
            0xae: ('end_graphics_device_', True),
        })

    def test_slope_setup_is_c_at_original_span_with_typed_fixups(self):
        symbol = 'setupslopevlin_'
        self.assertEqual(FUNCTION_ADDRESSES[symbol], 0x74f20)
        self.assertEqual(LEAVES[symbol], (0x9a520, 69))
        self.assertEqual(LEAF_CONTEXT_FIXUPS[symbol], {
            0x02: ('_code_operand_6503a', False),
            0x08: ('_code_operand_65033', False),
            0x10: ('_code_operand_64f8c', False),
            0x24: ('_code_operand_6502b', False),
            0x2c: ('_code_operand_65028', False),
            0x34: ('_code_operand_65023', False),
            0x3a: ('_asm1', False),
            0x40: ('_asm2', False),
        })
        self.assertEqual(CODE_OFFSETS['_code_operand_6503a'], 0x6503a)

    def test_second_slope_setup_is_c_with_all_nine_typed_code_fixups(self):
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES
        symbol = 'setupslopevlin2_'
        self.assertEqual(FUNCTION_ADDRESSES[symbol], 0x74e70)
        self.assertEqual(LEAVES[symbol], (0x9a470, 71))
        self.assertEqual(LEAF_CODE_SLICES[symbol], (symbol, 0, 71, 71))
        self.assertEqual(LEAF_CONTEXT_FIXUPS[symbol], {
            2: ('_code_operand_64edc', False),
            8: ('_code_operand_64ef9', False),
            14: ('_code_operand_64ee4', False),
            20: ('_code_operand_64f05', False),
            26: ('_code_operand_64ecd', False),
            32: ('_code_operand_64ef0', False),
            38: ('_code_operand_64f10', False),
            60: ('_code_operand_64ec7', False),
            66: ('_code_operand_64eea', False),
        })
        expected_code_offsets = {
            '_code_operand_64edc': 0x64edc, '_code_operand_64ef9': 0x64ef9,
            '_code_operand_64ee4': 0x64ee4, '_code_operand_64f05': 0x64f05,
            '_code_operand_64ecd': 0x64ecd, '_code_operand_64ef0': 0x64ef0,
            '_code_operand_64f10': 0x64f10, '_code_operand_64ec7': 0x64ec7,
            '_code_operand_64eea': 0x64eea,
        }
        self.assertEqual({name: CODE_OFFSETS[name] for name in expected_code_offsets},
                         expected_code_offsets)
        self.assertEqual(OBJECT_NAMES[symbol], 'slpcfg')
        self.assertEqual(GROUPS['slpcfg'], (140, ('setupslopevlin_', symbol)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['slpcfg'], (
            ('setupslopevlin_', 0), (symbol, 69),
        ))

    def test_float_edge_helpers_are_covered_at_original_spans(self):
        self.assertEqual(LEAVES['float_positive_zero_'], (0x995da, 3))
        self.assertEqual(LEAVES['float_largest_finite_'], (0x995dd, 11))

    def test_retained_entry_prefix_keeps_relative_call_address(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 2}):
            obj = fixture(bytes.fromhex('a4 03 16 01 01'), b'\x90\x90\xe8' + bytes(4))
            code, refs = bind_leaf_details(obj, 'leaf', {}, address=0x100, functions={'global': 0x200})
            self.assertEqual(code, b'\xe8' + (0xfb).to_bytes(4, 'little'))
            self.assertEqual(refs, {})

    def test_retained_entry_prefix_rejects_fixups(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 2}):
            obj = fixture(code=bytes(5))
            with self.assertRaisesRegex(ValueError, 'Relocation in retained assembly prefix'):
                bind_leaf_details(obj, 'leaf', {'global': 0x200})

    def test_allowlisted_prefix_data_fixup_is_bound_then_excluded(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 4}), patch.dict(
                LEAF_ENTRY_PREFIX_FIXUPS, {'leaf': {0: ('global', False)}}):
            obj = fixture(bytes.fromhex('e4 00 16 01 01'), code=bytes(4) + b'\xc3')
            code, refs = bind_leaf_details(obj, 'leaf', {'global': 0x200})
            self.assertEqual((code, refs), (b'\xc3', {}))
            with self.assertRaisesRegex(ValueError, 'Unbound leaf symbol'):
                bind_leaf_details(obj, 'leaf', {})

    def test_allowlisted_prefix_relative_call_is_excluded(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 5}), patch.dict(
                LEAF_ENTRY_PREFIX_FIXUPS, {'leaf': {1: ('global', True)}}):
            obj = fixture(bytes.fromhex('a4 01 16 01 01'), b'\xe8' + bytes(4) + b'\xc3')
            code, refs = bind_leaf_details(obj, 'leaf', {}, address=0x100,
                                           functions={'global': 0x200})
            self.assertEqual((code, refs), (b'\xc3', {}))

    def test_prefix_fixup_cannot_cross_kept_body_boundary(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 2}), patch.dict(
                LEAF_ENTRY_PREFIX_FIXUPS, {'leaf': {0: ('global', False)}}):
            with self.assertRaisesRegex(ValueError, 'crosses retained assembly prefix'):
                bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01'), code=bytes(5)), 'leaf', {'global': 0x200})

    def test_prefix_fixup_identity_and_completeness_are_checked(self):
        for expected in ({0: ('other', False)}, {0: ('global', True)}):
            with self.subTest(expected=expected), patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 4}), patch.dict(
                    LEAF_ENTRY_PREFIX_FIXUPS, {'leaf': expected}):
                with self.assertRaisesRegex(ValueError, 'Unexpected retained assembly prefix'):
                    bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01'), code=bytes(4) + b'\xc3'), 'leaf', {'global': 0x200})
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 4}), patch.dict(
                LEAF_ENTRY_PREFIX_FIXUPS, {'leaf': {0: ('global', False)}}):
            with self.assertRaisesRegex(ValueError, 'Missing retained assembly prefix'):
                bind_leaf_details(fixture(b'', bytes(4) + b'\xc3'), 'leaf', {'global': 0x200})

    def test_prefix_code_pointer_metadata_has_no_negative_sites(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'leaf': 4}), patch.dict(
                LEAF_ENTRY_PREFIX_FIXUPS, {'leaf': {0: ('global', False)}}):
            metadata = {}
            code, refs = bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01'), code=bytes(4) + b'\xc3'), 'leaf', {},
                                           absolute_code={'global': 0x200}, code_bindings=metadata)
            self.assertEqual((code, refs, metadata), (b'\xc3', {}, {}))

    def test_code_slices_bind_one_public_at_its_original_address(self):
        obj = fixture(bytes.fromhex('e4 01 16 01 01 a4 07 16 01 01'),
                      b'\xa1' + bytes(4) + b'\xc3\xe8' + bytes(4) + b'\xc3')
        with patch.dict(LEAF_CODE_SLICES, {
                'head': ('leaf', 0, 6, 12), 'tail': ('leaf', 6, 12, 12)}):
            self.assertEqual(leaf_public_name('head'), 'leaf')
            head, refs = bind_leaf_details(obj, 'head', {'global': 0x200},
                                           address=0x100, functions={'global': 0x400})
            self.assertEqual((head, refs), (b'\xa1' + (0x200).to_bytes(4, 'little') + b'\xc3', {1: 0x200}))
            tail, refs = bind_leaf_details(obj, 'tail', {'global': 0x200},
                                           address=0x106, functions={'global': 0x400})
            self.assertEqual((tail, refs), (b'\xe8' + (0x2f5).to_bytes(4, 'little') + b'\xc3', {}))
            with self.assertRaisesRegex(ValueError, 'Unbound leaf symbol'):
                bind_leaf_details(obj, 'head', {'global': 0x200}, address=0x100)

    def test_code_slice_rebases_retained_data_fixups(self):
        obj = fixture(bytes.fromhex('e4 05 16 01 01'), bytes(4) + b'\xa1' + bytes(4) + b'\xc3')
        with patch.dict(LEAF_CODE_SLICES, {'view': ('leaf', 4, 10, 10)}):
            code, refs = bind_leaf_details(obj, 'view', {'global': 0x200})
            self.assertEqual((code, refs), (b'\xa1' + (0x200).to_bytes(4, 'little') + b'\xc3', {1: 0x200}))

    def test_code_slice_rejects_changed_public_extent_and_invalid_bounds(self):
        obj = fixture(b'', bytes(8))
        for start, end, size in ((0, 4, 9), (-1, 4, 8), (4, 4, 8), (0, 9, 8), (5, 3, 8)):
            with self.subTest(bounds=(start, end, size)), patch.dict(
                    LEAF_CODE_SLICES, {'view': ('leaf', start, end, size)}):
                with self.assertRaisesRegex(ValueError, 'Compiler public extent'):
                    bind_leaf_details(obj, 'view', {})

    def test_code_slice_rejects_fixups_crossing_either_boundary(self):
        obj = fixture(bytes.fromhex('e4 01 16 01 01'), b'\xa1' + bytes(4) + b'\xc3')
        for start, end in ((3, 6), (0, 3)):
            with self.subTest(bounds=(start, end)), patch.dict(
                    LEAF_CODE_SLICES, {'view': ('leaf', start, end, 6)}):
                with self.assertRaisesRegex(ValueError, 'Relocation crosses selected leaf boundary'):
                    bind_leaf_details(obj, 'view', {'global': 0x200})

    def test_code_slice_cannot_silently_combine_with_an_entry_prefix(self):
        with patch.dict(LEAF_CODE_SLICES, {'view': ('leaf', 1, 5, 5)}), patch.dict(
                LEAF_ENTRY_PREFIXES, {'view': 1}):
            with self.assertRaisesRegex(ValueError, 'cannot also retain an entry prefix'):
                bind_leaf_details(fixture(b'', bytes(5)), 'view', {})

    def test_internal_jump_between_discontiguous_leaves(self):
        for relative, error in ((-6, None), (-7, 'Unexpected internal leaf jump target')):
            body = b'\x90\xc3\xe9' + relative.to_bytes(4, 'little', signed=True)
            blob = record(0x96, b'\x05_TEXT\x04CODE')
            blob += record(0x99, b'\x69' + len(body).to_bytes(4, 'little') + b'\x01\x02\x00')
            blob += record(0xa1, b'\x01' + bytes(4) + body)
            blob += record(0x91, b'\x00\x01\x06parent' + bytes(5)
                           + b'\x06caller\x02' + bytes(4))
            with self.subTest(relative=relative), patch.dict(INTERNAL_LEAF_JUMPS, {
                    'caller': {0: ('parent', 1)}}):
                options = dict(address=0x1200, functions={'parent': 0x1000})
                if error is not None:
                    with self.assertRaisesRegex(ValueError, error):
                        bind_leaf_details(blob, 'caller', {}, **options)
                    continue
                code, bindings = bind_leaf_details(blob, 'caller', {}, **options)
                self.assertEqual(code, b'\xe9' + (-0x204).to_bytes(4, 'little', signed=True))
                self.assertEqual(bindings, {})

    def test_conditional_internal_jump_preserves_condition_and_rebases_target(self):
        body = b'\x90\xc3\x0f\x85' + (-7).to_bytes(4, 'little', signed=True)
        blob = record(0x96, b'\x05_TEXT\x04CODE')
        blob += record(0x99, b'\x69' + len(body).to_bytes(4, 'little') + b'\x01\x02\x00')
        blob += record(0xa1, b'\x01' + bytes(4) + body)
        blob += record(0x91, b'\x00\x01\x06parent' + bytes(5)
                       + b'\x06caller\x02' + bytes(4))
        with patch.dict(INTERNAL_LEAF_JUMPS, {'caller': {0: ('parent', 1, 0x85)}}):
            code, refs = bind_leaf_details(blob, 'caller', {}, address=0x1200,
                                          functions={'parent': 0x1000})
        self.assertEqual(code, b'\x0f\x85' + (-0x205).to_bytes(4, 'little', signed=True))
        self.assertEqual(refs, {})

    def test_conditional_internal_jump_rejects_changed_condition_or_target(self):
        for opcode, relative, error in ((0x84, -7, 'Invalid internal leaf jump'),
                                        (0x85, -8, 'Unexpected internal leaf jump target')):
            body = b'\x90\xc3\x0f' + bytes((opcode,)) + relative.to_bytes(4, 'little', signed=True)
            blob = record(0x96, b'\x05_TEXT\x04CODE')
            blob += record(0x99, b'\x69' + len(body).to_bytes(4, 'little') + b'\x01\x02\x00')
            blob += record(0xa1, b'\x01' + bytes(4) + body)
            blob += record(0x91, b'\x00\x01\x06parent' + bytes(5)
                           + b'\x06caller\x02' + bytes(4))
            with self.subTest(opcode=opcode, relative=relative), patch.dict(
                    INTERNAL_LEAF_JUMPS, {'caller': {0: ('parent', 1, 0x85)}}):
                with self.assertRaisesRegex(ValueError, error):
                    bind_leaf_details(blob, 'caller', {}, address=0x1200,
                                      functions={'parent': 0x1000})

    def test_internal_jump_rejects_unsupported_condition_encoding(self):
        with patch.dict(INTERNAL_LEAF_JUMPS, {'leaf': {0: ('parent', 1, 0x75)}}):
            with self.assertRaisesRegex(ValueError, 'Unsupported internal leaf jump form'):
                bind_leaf_details(fixture(b'', b'\x0f\x85'+bytes(4)), 'leaf', {},
                                  address=0x1200, functions={'parent': 0x1000})

    def test_shared_epilogue_alias_checks_local_instructions(self):
        epilogue = bytes.fromhex('5f5e5a595bc3')
        for tail in (epilogue, b'\x90' + epilogue[1:]):
            jump = b'\xe9' + (-len(tail) - 5).to_bytes(4, 'little', signed=True)
            body = tail + jump
            blob = record(0x96, b'\x05_TEXT\x04CODE')
            blob += record(0x99, b'\x69' + len(body).to_bytes(4, 'little') + b'\x01\x02\x00')
            blob += record(0xa1, b'\x01' + bytes(4) + body)
            blob += record(0x91, b'\x00\x01\x05local' + bytes(5)
                           + b'\x06caller' + len(tail).to_bytes(4, 'little') + b'\x00')
            with self.subTest(tail=tail), patch.dict(INTERNAL_LEAF_JUMPS, {
                    'caller': {0: ('local', 0)}}), patch.dict(INTERNAL_EPILOGUE_ALIASES, {
                    ('local', 0): ('shared', epilogue)}):
                options = dict(address=0x1200, functions={'shared': 0x1500})
                if tail != epilogue:
                    with self.assertRaisesRegex(ValueError, 'Compiler-local epilogue'):
                        bind_leaf_details(blob, 'caller', {}, **options)
                else:
                    code, bindings = bind_leaf_details(blob, 'caller', {}, **options)
                    self.assertEqual(code, b'\xe9' + (0x2fb).to_bytes(4, 'little', signed=True))
                    self.assertEqual(bindings, {})

    def test_short_return_rebases_only_the_declared_local_branch(self):
        with patch.dict(INTERNAL_SHORT_RETURNS, {'test': ('shared', 3, ((0, 0x7c),))}):
            code = bytearray.fromhex('7c0190c3')
            bind_short_returns(code, 'test', 0x100, {'shared': 0xff}, set())
            self.assertEqual(code, bytes.fromhex('7cfd90c3'))
            for invalid, target, fields, message in (
                    ('7e0190c3', 0xff, set(), 'Invalid short return branch'),
                    ('7c0190c3', 0xff, {1}, 'Invalid short return branch'),
                    ('7c0090c3', 0xff, set(), 'Unexpected local short return target'),
                    ('7c019090', 0xff, set(), 'Expected compiler-local near return'),
                    ('7c0190c3', 0x182, set(), 'outside short branch range')):
                with self.subTest(invalid=invalid, target=target, fields=fields):
                    with self.assertRaisesRegex(ValueError, message):
                        bind_short_returns(bytearray.fromhex(invalid), 'test', 0x100,
                                           {'shared': target}, fields)

    def test_absolute_code_binding_and_le_target(self):
        metadata = {}
        code, bindings = bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01')),
            'leaf', {}, absolute_code={'global': 0x3215b}, code_bindings=metadata)
        self.assertEqual(bindings, {0: 0x3215f})  # Preserve the encoded addend 4.
        self.assertEqual(metadata, bindings)
        self.assertEqual(code, (0x3215f).to_bytes(4, 'little'))
        verify_leaf_relocations(code, bindings, {0x40000: 0x4215f}, 0x40000,
                                code_bindings=metadata)

    def test_code_metadata_required(self):
        with self.assertRaisesRegex(ValueError, 'requires code_bindings'):
            bind_leaf(fixture(bytes.fromhex('e4 00 16 01 01')), 'leaf', {},
                      absolute_code={'global': 100})

    def test_reject_ambiguous_absolute_symbol(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01')), 'leaf',
                              {'global': 100}, absolute_code={'global': 100}, code_bindings={})

    def test_reject_stale_output_metadata(self):
        with self.assertRaisesRegex(ValueError, 'stale metadata'):
            bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01')), 'leaf', {},
                              absolute_code={'global': 100}, code_bindings={0: 104})

    def test_reject_stale_verification_metadata(self):
        code = (104).to_bytes(4, 'little')
        for metadata in ({0: 105}, {1: 104}, {4: 104}):
            with self.subTest(metadata=metadata), self.assertRaisesRegex(ValueError, 'Stale'):
                verify_leaf_relocations(code, {0: 104}, {0x40000: 0x10068}, 0x40000,
                                        code_bindings=metadata)
        with self.assertRaisesRegex(ValueError, 'Stale'):
            verify_leaf_relocations(bytes(4), {0: 104}, {0x40000: 0x10068}, 0x40000,
                                    code_bindings={0: 104})

    def test_code_target_cannot_silently_use_data_base(self):
        code = (104).to_bytes(4, 'little')
        with self.assertRaisesRegex(ValueError, 'relocation'):
            verify_leaf_relocations(code, {0: 104}, {0x40000: 0x80068}, 0x40000,
                                    code_bindings={0: 104})
        with self.assertRaisesRegex(ValueError, 'relocation'):
            verify_leaf_relocations(code, {0: 104}, {0x40000: 0x10068}, 0x40000)

    def test_mixed_data_and_code_metadata(self):
        code = (104).to_bytes(4, 'little') + (200).to_bytes(4, 'little')
        verify_leaf_relocations(code, {0: 104, 4: 200},
                                {0x40000: 0x10068, 0x40004: 0x800c8}, 0x40000,
                                code_bindings={0: 104})

    def test_relative_and_absolute_code_namespaces_are_distinct(self):
        blob = fixture(bytes.fromhex('e4 00 16 01 01 a4 04 16 01 01'))
        blob = blob.replace(record(0x99, b'\x69\x04\x00\x00\x00\x01\x02\x00'),
                            record(0x99, b'\x69\x08\x00\x00\x00\x01\x02\x00'))
        blob = blob.replace(record(0xa1, b'\x01' + bytes(4) + b'\x04\x00\x00\x00'),
                            record(0xa1, b'\x01' + bytes(4) + b'\x04\x00\x00\x00' + bytes(4)))
        metadata = {}
        code, bindings = bind_leaf_details(blob, 'leaf', {}, address=0x40000,
            functions={'global': 0x4215b}, absolute_code={'global': 0x3215b}, code_bindings=metadata)
        self.assertEqual(bindings, {0: 0x3215f})
        self.assertEqual(metadata, bindings)
        self.assertEqual(int.from_bytes(code[4:], 'little'), 0x4215b - 0x40008)
        verify_leaf_relocations(code, bindings, {0x40000: 0x4215f}, 0x40000,
                                code_bindings=metadata)

    def test_absolute_does_not_fall_back_to_loaded_function_address(self):
        with self.assertRaisesRegex(ValueError, 'Unbound'):
            bind_leaf_details(fixture(bytes.fromhex('e4 00 16 01 01')), 'leaf', {},
                              functions={'global': 0x4215b}, code_bindings={})

    def test_external_binding(self):
        code, count = bind_leaf(fixture(bytes.fromhex('e4 00 16 01 01')), 'leaf', {'global': 100})
        self.assertEqual((code, count), ((104).to_bytes(4, 'little'), 1))

    def test_unbound_symbol(self):
        with self.assertRaisesRegex(ValueError, 'Unbound'):
            bind_leaf(fixture(bytes.fromhex('e4 00 16 01 01')), 'leaf', {})

    def test_reject_segment_target(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            bind_leaf(fixture(), 'leaf', {})

    def test_reject_duplicate_fixup(self):
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            bind_leaf(fixture(bytes.fromhex('e4 00 16 01 01')*2), 'leaf', {'global': 1})

    def test_missing_symbol(self):
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            bind_leaf(fixture(), 'other', {})

    def test_original_pointer_targets(self):
        verify_leaf_relocations(bytes(8), {2: 100},
                                {0x10002: 0x80064, 0x20000: 1}, 0x10000)

    def test_missing_original_pointer(self):
        with self.assertRaisesRegex(ValueError, 'relocation'):
            verify_leaf_relocations(bytes(8), {2: 100}, {}, 0x10000)

    def test_unexpected_original_pointer(self):
        with self.assertRaisesRegex(ValueError, 'relocation'):
            verify_leaf_relocations(bytes(8), {}, {0x10002: 0x80064}, 0x10000)

    def test_wrong_original_target(self):
        with self.assertRaisesRegex(ValueError, 'relocation'):
            verify_leaf_relocations(bytes(8), {2: 100}, {0x10002: 0x80068}, 0x10000)

    def test_relative_external_binding(self):
        code, count = bind_leaf(fixture(bytes.fromhex('a4 00 16 01 01')), 'leaf', {},
                                address=0x10000, functions={'global': 0x12000})
        self.assertEqual((code, count), ((0x2000).to_bytes(4, 'little'), 0))

    def test_relative_backward_binding(self):
        code, count = bind_leaf(fixture(bytes.fromhex('a4 00 16 01 01')), 'leaf', {},
                                address=0x12000, functions={'global': 0x10000})
        self.assertEqual((code, count), ((0xffffe000).to_bytes(4, 'little'), 0))

    def test_relative_small_model_call(self):
        blob = fixture(bytes.fromhex('a4 01 56 01'), b'\xe8' + bytes(4))
        blob = blob.replace(record(0x9a, b'\x03'), b'')
        code, count = bind_leaf(blob, 'leaf', {}, address=0x10000,
                                functions={'global': 0x12000})
        self.assertEqual((code, count), (b'\xe8' + (0x1ffb).to_bytes(4, 'little'), 0))

    def test_reject_frame_by_target_for_other_relative_operands(self):
        for code in (b'\xe9' + bytes(4), b'\xe8\x01' + bytes(3)):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'frame'):
                blob = fixture(bytes.fromhex('a4 01 56 01'), code)
                bind_leaf(blob, 'leaf', {}, address=0x10000, functions={'global': 0x12000})

    def test_small_model_absolute_data_binding(self):
        code = bytes(7) + b'\xbe' + bytes(4)
        blob = fixture(bytes.fromhex('e4 08 56 01'), code,
                       name=b'get_fill_pattern_', external=b'_fill_pattern')
        bound, sites = bind_leaf_details(blob, 'get_fill_pattern_', {'_fill_pattern': 0x16c84})
        self.assertEqual(bound, code[:8] + (0x16c84).to_bytes(4, 'little'))
        self.assertEqual(sites, {8: 0x16c84})
        verify_leaf_relocations(bound, sites, {0x719a9: 0x96c84}, 0x719a1)

    def test_reject_other_small_model_absolute_data_operands(self):
        for name, external, opcode, value in (
                (b'leaf', b'_fill_pattern', 0xbe, 0),
                (b'get_fill_pattern_', b'global', 0xbe, 0),
                (b'get_fill_pattern_', b'_fill_pattern', 0xbf, 0),
                (b'get_fill_pattern_', b'_fill_pattern', 0xbe, 1)):
            with self.subTest(name=name, external=external, opcode=opcode, value=value):
                code = bytes(7) + bytes((opcode,)) + value.to_bytes(4, 'little')
                blob = fixture(bytes.fromhex('e4 08 56 01'), code, name=name, external=external)
                with self.assertRaisesRegex(ValueError, 'frame'):
                    bind_leaf(blob, name.decode(), {external.decode(): 0x16c84})

    def test_relative_requires_address(self):
        with self.assertRaisesRegex(ValueError, 'requires loaded'):
            bind_leaf(fixture(bytes.fromhex('a4 00 16 01 01')), 'leaf', {},
                      functions={'global': 0x10000})

    def test_relative_cannot_use_data_symbol(self):
        with self.assertRaisesRegex(ValueError, 'Unbound'):
            bind_leaf(fixture(bytes.fromhex('a4 00 16 01 01')), 'leaf',
                      {'global': 0x10000}, address=0x12000)

    def test_reject_unsupported_frames(self):
        for frame in ('e4 00 56 01', 'e4 00 06 01 01', 'e4 00 26 01 01',
                      'e4 00 46 01', 'e4 00 16 02 01'):
            with self.subTest(frame=frame), self.assertRaisesRegex(ValueError, 'frame'):
                bind_leaf(fixture(bytes.fromhex(frame)), 'leaf', {'global': 100})

    def test_reject_nonflat_group(self):
        blob = fixture(bytes.fromhex('e4 00 16 01 01'))
        # Rebuild LNAMES to preserve the record checksum.
        old = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
        blob = blob.replace(old, record(0x96, b'\x05_TEXT\x04CODE\x04DATA'))
        with self.assertRaisesRegex(ValueError, 'frame'):
            bind_leaf(blob, 'leaf', {'global': 100})

    def test_reject_nonempty_flat_group(self):
        blob = fixture(bytes.fromhex('e4 00 16 01 01'))
        blob = blob.replace(record(0x9a, b'\x03'), record(0x9a, b'\x03\xff\x01'))
        with self.assertRaisesRegex(ValueError, 'frame'):
            bind_leaf(blob, 'leaf', {'global': 100})


class WholeRoutineLeaves(unittest.TestCase):
    def test_whole_animation_object(self):
        from verify_assembly_suite import ROUTINES
        from verify_c_suite import GROUPS, OBJECT_NAMES
        from verify_c_leaf import LEAF_CONTEXT_RECORD_SHA256, LEAF_SECTION_BRANCHES
        symbol = 'update_weapon_animation_'
        self.assertEqual(LEAVES[symbol], (0x4f2d4, 1307))
        self.assertEqual(OBJECT_NAMES[symbol], 'wanim')
        self.assertEqual(GROUPS['wanim'], (1307, (symbol,)))
        self.assertIn(symbol, LEAF_CONTEXT_RECORD_SHA256)
        self.assertNotIn(symbol, LEAF_CODE_SLICES)
        self.assertNotIn(symbol, LEAF_SECTION_BRANCHES)
        self.assertFalse(any(r[1] == 'fate/weapon_animation.asm' for r in ROUTINES))
        self.assertTrue({'wanstate', 'wanxfer'}.isdisjoint(OBJECT_NAMES.values()))

    def test_complete_player_projectile(self):
        import player_projectile as shot
        from verify_assembly_suite import DATA_POINTER_SITES, GROUP_SLICES, ROUTINES
        from verify_c_suite import GROUPS
        self.check_placements(shot)
        self.assertEqual((shot.ENTRY, shot.LENGTH), (0x124a1, 1347))
        self.assertFalse(any(row[1] == 'fate/player_projectile.asm' for row in ROUTINES))
        self.assertNotIn('fire_player_projectile', DATA_POINTER_SITES)
        self.assertNotIn('fire_player_projectile', GROUP_SLICES)
        for old_unit in ('sprbolt', 'sprsprd', 'sprheav'):
            self.assertNotIn(old_unit, GROUPS)

    def test_complete_actor_projectile_and_switch_table(self):
        import actor_projectile as shot
        from restoration_registry import switch_groups
        from verify_assembly_suite import DATA_POINTER_SITES, GROUP_SLICES, ROUTINES
        from verify_c_suite import GROUPS, COMPILER_GROUP_PUBLIC_LAYOUTS
        self.check_placements(shot)
        self.assertEqual((shot.BASE, shot.SIZE, shot.ENTRY, shot.LENGTH), (0x129e4, 24, 0x129fc, 1817))
        self.assertEqual(switch_groups()[shot.OWNER + '.obj'][1:3], (shot.BASE, shot.SIZE))
        for unit, (public, length, _) in shot.PUBLICS.items():
            self.assertEqual(GROUPS[unit], (length + shot.SIZE, ()))
            self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS[unit], ((public, shot.SIZE),))
        self.assertFalse(any(row[1] == 'fate/actor_projectile.asm' for row in ROUTINES))
        for symbol in ('activate_sprite_at_position', 'projectile_dispatch'):
            self.assertNotIn(symbol, DATA_POINTER_SITES)
            self.assertNotIn(symbol, GROUP_SLICES)

    def test_complete_moving_sprite_physics(self):
        import moving_sprite_motion
        from verify_assembly_suite import ROUTINES
        self.check_placements(moving_sprite_motion)
        self.assertEqual((moving_sprite_motion.ENTRY, moving_sprite_motion.LENGTH), (0x13860, 1343))
        self.assertFalse(any('moving_physics_retained' in row[0] or 'moving_sprite_physics' in row[1]
                             for row in ROUTINES))

    def test_contexts_cover_both_board_loaders(self):
        import board_loader
        import board_setup
        for module in (board_loader, board_setup):
            with self.subTest(module=module.__name__):
                self.check_placements(module)

    def check_placements(self, module):
        from verify_c_suite import OBJECT_NAMES
        from verify_c_leaf import LEAF_CONTEXT_SHA256, LEAF_CONTEXT_RECORD_SHA256
        cursor = 0
        used = set()
        for symbol, unit, start, position, size in module.placements():
            public, total, digest = module.PUBLICS[unit]
            self.assertEqual(start, cursor)
            self.assertGreater(size, 0)
            self.assertGreaterEqual(position, 0)
            self.assertLessEqual(position + size, total)
            self.assertEqual(OBJECT_NAMES[symbol], unit)
            self.assertEqual(LEAVES[symbol], (0x25600 + module.ENTRY + start, size))
            self.assertEqual(LEAF_CODE_SLICES[symbol], (public, position, position + size, total))
            self.assertEqual(LEAF_CONTEXT_SHA256[public], digest)
            self.assertEqual(LEAF_CONTEXT_RECORD_SHA256[public], module.RECORDS[public])
            cursor += size
            used.add(unit)
        self.assertEqual(cursor, module.LENGTH)
        self.assertEqual(used, set(module.PUBLICS))


class HorizontalLineSizeLeaves(unittest.TestCase):
    def test_register_bound_store_spans_keep_code_fixup_types_and_offsets(self):
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES
        expected = {
            'hline_x_bits_stores_': (0x995f0, 15, {
                1: ('_machxbits1', False, 2),
                6: ('_machxbits2', False, 2),
                11: ('_machxbits3', False, 2),
            }),
            'hline_dimension_stores_': (0x99601, 104, {
                1: ('_hxsiz1', False, 2), 6: ('_hxsiz2', False, 2),
                11: ('_hxsiz3', False, 2), 16: ('_machnegxbits1', False, 2),
                22: ('_hysiz1', False, 3), 28: ('_hysiz2', False, 3),
                34: ('_hysiz3', False, 3), 40: ('_hmach3a', False, 2),
                46: ('_hmach3b', False, 2), 52: ('_hmach3c', False, 2),
                58: ('_hmach3d', False, 2),
                64: ('_hoffs1', False, 2), 70: ('_hoffs2', False, 2),
                76: ('_hoffs3', False, 2), 82: ('_hoffs4', False, 2),
                88: ('_hoffs5', False, 2), 94: ('_hoffs6', False, 2),
                100: ('_hoffs7', False, 2),
            }),
            'hline_mask_stores_': (0x99674, 24, {
                2: ('_hmach2a', False, 1), 8: ('_hmach2b', False, 1),
                14: ('_hmach2c', False, 1), 20: ('_hmach2d', False, 1),
            }),
            'masked_hline_setup_stores_': (0x9a080, 75, {
                1: ('_mmach1d', False, 2), 6: ('_mmach5d', False, 2),
                11: ('_mmach9d', False, 2), 16: ('_asm3', False),
                21: ('_mmach2d', False, 2), 26: ('_mmach2da', False, 2),
                31: ('_mmach2db', False, 2), 36: ('_mmach6d', False, 2),
                41: ('_mmach10d', False, 2), 46: ('_asm1', False),
                51: ('_mmach3d', False, 2), 56: ('_mmach7d', False, 2),
                61: ('_asm2', False), 66: ('_mmach4d', False, 2),
                71: ('_mmach8d', False, 2),
            }),
            'translucent_hline_setup_stores_': (0x9a1f0, 65, {
                1: ('_tmach1d', False, 2), 6: ('_tmach5d', False, 2),
                11: ('_tmach9d', False, 2), 16: ('_asm3', False),
                21: ('_tmach2d', False, 2), 26: ('_tmach6d', False, 2),
                31: ('_tmach10d', False, 2), 36: ('_asm1', False),
                41: ('_tmach3d', False, 2), 46: ('_tmach7d', False, 2),
                51: ('_asm2', False), 56: ('_tmach4d', False, 2),
                61: ('_tmach8d', False, 2),
            }),
        }
        for symbol, (raw, size, fixups) in expected.items():
            self.assertEqual(LEAVES[symbol], (raw, size))
            self.assertEqual(LEAF_CODE_SLICES[symbol], (symbol, 0, size, size + 1))
            self.assertEqual(LEAF_CONTEXT_FIXUPS[symbol], fixups)
            self.assertEqual(OBJECT_NAMES[symbol], 'hldim')
        self.assertEqual(GROUPS['hldim'], (288, tuple(expected)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['hldim'], (
            ('hline_x_bits_stores_', 0),
            ('hline_dimension_stores_', 16),
            ('hline_mask_stores_', 121),
            ('masked_hline_setup_stores_', 146),
            ('translucent_hline_setup_stores_', 222),
        ))
        expected_code_offsets = {
            '_machxbits1': 0x641d2, '_machxbits2': 0x641ec,
            '_machxbits3': 0x64110, '_hxsiz1': 0x6415a,
            '_hxsiz2': 0x64182, '_hxsiz3': 0x641a3,
            '_machnegxbits1': 0x641d5, '_hysiz1': 0x6415d,
            '_hysiz2': 0x64185, '_hysiz3': 0x641a6,
            '_hmach3a': 0x64230, '_hmach3b': 0x6424f,
            '_hmach3c': 0x64271, '_hmach3d': 0x64296,
            '_hoffs1': 0x64161, '_hoffs2': 0x64189,
            '_hoffs3': 0x641aa, '_hoffs4': 0x64247,
            '_hoffs5': 0x64269, '_hoffs6': 0x6428e,
            '_hoffs7': 0x642b0, '_hmach2a': 0x64233,
            '_hmach2b': 0x64252, '_hmach2c': 0x6427a,
            '_hmach2d': 0x64299,
            '_mmach1d': 0x64b48, '_mmach5d': 0x64b61,
            '_mmach9d': 0x64aea, '_mmach2d': 0x64b22,
            '_mmach2da': 0x64b73, '_mmach2db': 0x64b7b,
            '_mmach6d': 0x64b9b, '_mmach10d': 0x64afe,
            '_mmach3d': 0x64b35, '_mmach7d': 0x64b4e,
            '_mmach4d': 0x64b42, '_mmach8d': 0x64b5b,
            '_tmach1d': 0x64cae, '_tmach5d': 0x64cc7,
            '_tmach9d': 0x64c5c, '_tmach2d': 0x64cdd,
            '_tmach6d': 0x64cf4, '_tmach10d': 0x64c70,
            '_tmach3d': 0x64c9b, '_tmach7d': 0x64cb4,
            '_tmach4d': 0x64ca8, '_tmach8d': 0x64cc1,
        }
        self.assertEqual({name: CODE_OFFSETS[name] for name in expected_code_offsets},
                         expected_code_offsets)


class FpuAddressHelperLeaves(unittest.TestCase):
    def test_displacement_helpers_are_exact_c_group_spans(self):
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES
        from verify_c_leaf import FPU_ADDRESS_HELPERS, FPU_ADDRESS_PUBLIC_OFFSETS, LEAF_CODE_SLICES
        self.assertEqual(sum(size for _, size in FPU_ADDRESS_HELPERS.values()), 166)
        self.assertEqual(GROUPS['fpuaddr'], (166, tuple(FPU_ADDRESS_HELPERS)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['fpuaddr'], tuple(
            (name, FPU_ADDRESS_PUBLIC_OFFSETS[name]) for name in FPU_ADDRESS_HELPERS))
        for name, (raw, size) in FPU_ADDRESS_HELPERS.items():
            self.assertEqual(OBJECT_NAMES[name], 'fpuaddr')
            self.assertEqual(LEAF_CODE_SLICES[name],
                             (name, 0, size, size))
            self.assertGreaterEqual(raw, 0x35600)
        from verify_assembly_suite import ROUTINES
        self.assertFalse(set(FPU_ADDRESS_HELPERS).intersection(row[0] + '_' for row in ROUTINES))


class HorizontalLineSetupLeaf(unittest.TestCase):
    def test_setup_hline_has_exact_c_span_and_code_fixups(self):
        from verify_c_leaf import (FUNCTION_ADDRESSES, LEAVES, LEAF_CODE_SLICES,
                                   LEAF_CONTEXT_FIXUPS)
        from verify_c_suite import (COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES)
        symbol = 'setuphlineasm4_'
        self.assertEqual(LEAVES[symbol], (0x99710, 50))
        self.assertEqual(FUNCTION_ADDRESSES[symbol], 0x74110)
        self.assertEqual(LEAF_CODE_SLICES[symbol], (symbol, 0, 50, 50))
        self.assertEqual(LEAF_CONTEXT_FIXUPS[symbol], {
            4: ('_hmach4a', False, 2), 9: ('_hmach4b', False, 2),
            16: ('_hmach4c', False, 2), 21: ('_hmach4d', False, 2),
            27: ('_hmach1a', False, 2), 33: ('_hmach1b', False, 2),
            39: ('_hmach1c', False, 2), 45: ('_hmach1d', False, 2),
        })
        self.assertEqual(OBJECT_NAMES[symbol], 'hset')
        self.assertEqual(GROUPS['hset'], (50, (symbol,)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['hset'], ((symbol, 0),))
        from verify_assembly_suite import ROUTINES
        self.assertNotIn(symbol, {row[0] for row in ROUTINES})

    def test_wall_cross_slice_offsets_match_the_independent_inventory(self):
        from verify_c_leaf import LEAVES
        self.assertEqual(LEAVES['drawsprite_wall_cross_intersection_denominator_'],
                         (0x74282, 2))
        self.assertEqual(LEAVES['drawsprite_wall_cross_prepare_divide_x_'],
                         (0x74288, 4))
        from verify_c_leaf import LEAF_CONTEXT_SHA256
        self.assertEqual(LEAF_CONTEXT_SHA256['map_portal_wall_is_already_visible_'],
                         'c492b1d74288365b10a643d3f3ee6af7cbe7386247eda5f6a45439bb892eb99f')

class FreeRestorationCoverage(unittest.TestCase):
    def test_free_is_compiler_generated_and_leaves_no_assembly_span(self):
        from verify_c_leaf import FUNCTION_ADDRESSES, LEAVES
        from verify_c_suite import OBJECT_NAMES
        from verify_assembly_suite import DATA_POINTER_SITES, ROUTINES
        symbol = 'free_'
        self.assertEqual(LEAVES[symbol], (0x86d0a, 94))
        self.assertEqual(FUNCTION_ADDRESSES[symbol], 0x6170a)
        self.assertEqual(OBJECT_NAMES[symbol], 'dosfree')
        self.assertFalse(any(row[0] == symbol for row in ROUTINES))
        self.assertNotIn(symbol, DATA_POINTER_SITES)


class VesaTailSlice(unittest.TestCase):
    def test_segment_load_is_c_and_assembly_starts_after_it(self):
        from verify_c_leaf import (CODE_OFFSETS, FUNCTION_ADDRESSES, LEAVES,
                                   LEAF_CODE_SLICES)
        from verify_c_suite import OBJECT_NAMES
        from verify_assembly_suite import ROUTINES
        symbol = 'load_video_dos_segment_'
        self.assertEqual(LEAVES[symbol], (0x690cf, 6))
        self.assertEqual(CODE_OFFSETS[symbol], 0x690cf)
        self.assertEqual(FUNCTION_ADDRESSES[symbol], 0x43acf)
        self.assertEqual(LEAF_CODE_SLICES[symbol], ('get_vesa_mode_info_', 0x7f, 0x85, 221))
        self.assertEqual(OBJECT_NAMES[symbol], 'allocvid')
        copy_call = 'allocate_video_dos_copy_far_call_'
        self.assertEqual(LEAVES[copy_call], (0x690eb, 32))
        self.assertEqual(LEAF_CODE_SLICES[copy_call],
                         ('get_vesa_mode_info_', 0x9e, 0xbe, 221))
        self.assertEqual(OBJECT_NAMES[copy_call], 'allocvid')
        prefix = next(row for row in ROUTINES
                      if row[0] == 'allocate_video_dos_memory_tail_retained_0')
        suffix = next(row for row in ROUTINES
                      if row[0] == 'allocate_video_dos_memory_tail_retained_36')
        self.assertEqual(prefix[3:5], (0x43ad5, 0x16))
        self.assertEqual(prefix[5], {})
        self.assertEqual(suffix[3:5], (0x43b0b, 0x1d))
        self.assertEqual(suffix[5], {7: 0x93fec})
