import unittest
import hashlib
from pathlib import Path
from unittest.mock import patch
import verify_assembly_suite as suite
from verify_assembly_suite import require_disjoint, verify_pointer_operands, c_coverage_ranges


class CoverageRanges(unittest.TestCase):
    def test_actor_common_c_spans_are_removed_from_assembly_coverage(self):
        from verify_c_leaf import ACTOR_COMMON_REUSED_SPANS
        for symbol, address, size, _ in ACTOR_COMMON_REUSED_SPANS:
            with self.subTest(symbol=symbol):
                self.assertFalse(any(row[3] <= address < row[3] + row[4]
                                     for row in suite.ROUTINES))
                self.assertFalse(any(row[3] < address + size and address < row[3] + row[4]
                                     for row in suite.ROUTINES))
        retained = [row for row in suite.ROUTINES
                    if row[1] in ('fate/actor_profile_two_mode_four.asm',
                                  'fate/actor_profile_one_mode_four.asm')]
        self.assertEqual(sum(row[4] for row in retained), 2 * (0x669 - 28 - 649 - 76 - 101 - 112 - 197 - 173))

    def test_actor_action_partitions(self):
        from actor_profile_sounds import OWNERS, placements, extent
        from verify_c_leaf import LEAVES, LEAF_CODE_SLICES
        from verify_c_suite import OBJECT_NAMES

        self.assertEqual(len(OWNERS), 7)
        self.assertEqual(len(list(placements())), 21)
        for profile, mode, base, length in OWNERS:
            with self.subTest(profile=profile, mode=mode):
                ranges = []
                for symbol, address, public, unit in placements():
                    if base <= address < base + length:
                        offset, size = LEAVES[symbol]
                        self.assertEqual(offset, address + 0x25600)
                        self.assertEqual(OBJECT_NAMES[symbol], unit)
                        self.assertEqual(LEAF_CODE_SLICES[symbol], (public, 0, size, extent(public)))
                        ranges.append((address, size))
                self.assertEqual(len(ranges), 3)
                self.assertEqual(sum(n for _, n in ranges), 664 if mode in ('three', 'six') else 649)
                from actor_action_distances import placements as distances
                checks = [(at, n) for _, at, n, _, _ in distances() if base <= at < base + length]
                self.assertEqual(len(checks), 4)
                self.assertEqual(sum(n for _, n in checks), 80 if mode in ('three', 'six') else 76)
                ranges.extend(checks)
                from actor_response import placements as responses
                state = [(at, n) for _, at, n, _, _ in responses() if base <= at < base + length]
                self.assertEqual(len(state), 3)
                expected = {'three': 100, 'four': 101, 'five': 103, 'six': 101}
                self.assertEqual(sum(n for _, n in state), expected[mode])
                ranges.extend(state)
                from actor_sound_state import placements as updates
                post = [(at, n) for _, at, n, _ in updates() if base <= at < base + length]
                self.assertEqual(len(post), 4 if mode == 'five' else 3)
                expected = {'three': 109, 'four': 112, 'five': 68, 'six': 31}
                self.assertEqual(sum(n for _, n in post), expected[mode])
                ranges.extend(post)
                rows = [r for r in suite.ROUTINES if base <= r[3] < base + length]
                from actor_visibility import placements as visibility
                sight = [(at, n) for _, at, n, _, _ in visibility() if base <= at < base + length]
                self.assertEqual(sum(n for _, n in sight), 222 if mode == 'five' else 0)
                ranges.extend(sight)
                from actor_goal import placements as goals
                movement = [(at, n) for _, at, n, _, _ in goals() if base <= at < base + length]
                self.assertEqual(sum(n for _, n in movement), 173 if mode == 'five' else 0)
                ranges.extend(movement)
                self.assertEqual(len(rows), 15 if mode == 'five' else 8)
                ranges.extend(r[3:5] for r in rows)
                cursor = base
                for address, n in sorted(ranges):
                    self.assertEqual(address, cursor)
                    cursor += n
                self.assertEqual(cursor, base + length)

    def constant_inventory(self, c_spans=()):
        payload = bytes.fromhex('01000200')
        raw = 0x35600
        exe = bytes(raw)+payload
        target = hashlib.sha256(exe).hexdigest()
        with patch.multiple(suite, TARGET_SHA256=target, ROUTINES=[],
                NON_ROUTINE_UNITS=[('table', 'table.asm', 'table.bin', 0x10000, 4, {})]), \
                patch.object(Path, 'read_bytes', return_value=payload), \
                patch.object(suite, 'read_le_fixups', return_value={'pointers': {}}):
            return suite.verify(exe, Path('fixture'), dict(target_sha256=target, spans=list(c_spans)))

    def test_declared_code_table_is_not_a_routine(self):
        result = self.constant_inventory()
        self.assertEqual((result['routines'], result['unique_code_bytes']), (0, 4))
        self.assertEqual(result['spans'], [])
        self.assertEqual(len(result['non_routine_code_spans']), 1)
        self.assertNotIn('public_entry', result['non_routine_code_spans'][0])

    def test_c_restored_assembly_routine_is_not_double_counted(self):
        payload = bytes.fromhex('e99af4ffff')
        raw = 0x35600
        exe = bytes(raw) + payload
        target = hashlib.sha256(exe).hexdigest()
        inventory = dict(target_sha256=target,
                         spans=[dict(raw_offset=hex(raw), bytes=len(payload))])
        routine = ('fnop', 'fpu_register.asm', 'fpu_register.bin', 0x10000, 5, {})
        with patch.multiple(suite, TARGET_SHA256=target, ROUTINES=[routine],
                            NON_ROUTINE_UNITS=[], GROUP_SLICES={}), \
             patch.object(Path, 'read_bytes', return_value=payload), \
             patch.object(suite, 'read_le_fixups', return_value={'pointers': {}}):
            result = suite.verify(exe, Path('fixture'), inventory)
        self.assertEqual(result['spans'], [])
        self.assertEqual(result['unique_code_bytes'], 0)

    def test_declared_code_table_cannot_overlap_c(self):
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            self.constant_inventory([dict(raw_offset='0x35602', bytes=1)])

    def test_generated_table_prefix_participates_in_overlap_gate(self):
        inventory = dict(spans=[dict(raw_offset='0x20', bytes=8)],
                         non_routine_code_spans=[dict(raw_offset='0x10', bytes=16)])
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            require_disjoint(c_coverage_ranges(inventory)+[(0x18, 0x20)])

    def test_legacy_inventory_without_prefix(self):
        self.assertEqual(c_coverage_ranges(dict(spans=[dict(raw_offset='0x20', bytes=8)])),
                         [(0x20, 0x28)])

    def test_adjacent_c_placements_cover_one_assembly_span(self):
        inventory = dict(spans=[dict(raw_offset='0x24', bytes=4),
                                dict(raw_offset='0x20', bytes=4)])
        self.assertEqual(c_coverage_ranges(inventory), [(0x20, 0x28)])

    def test_c_coverage_rejects_overlapping_placements(self):
        inventory = dict(spans=[dict(raw_offset='0x20', bytes=5),
                                dict(raw_offset='0x24', bytes=4)])
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            c_coverage_ranges(inventory)

    def test_mixed_pointer_bases(self):
        verify_pointer_operands(bytes.fromhex('0400000008000000'),
                                {0: 0x10004, 4: 0x80008}, {4})

    def test_missing_data_classification(self):
        with self.assertRaisesRegex(ValueError, 'operand'):
            verify_pointer_operands(bytes(4), {0: 0x80000})

    def test_unbound_data_metadata(self):
        with self.assertRaisesRegex(ValueError, 'metadata'):
            verify_pointer_operands(bytes(4), {}, {0})

    def test_pointer_field_bounds(self):
        for offset in (-1, 1, 4):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'operand'):
                verify_pointer_operands(bytes(4), {offset: 0x10000})

    def test_adjacent_unsorted_ranges(self):
        require_disjoint([(20, 30), (10, 20), (40, 41)])

    def test_overlap_and_duplicate_rejected(self):
        for ranges in ([(10, 30), (20, 40)], [(10, 20), (10, 20)]):
            with self.subTest(ranges=ranges), self.assertRaisesRegex(ValueError, 'Overlapping'):
                require_disjoint(ranges)

    def test_invalid_ranges_rejected(self):
        for pair in ((-1, 1), (10, 10), (20, 10)):
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, 'Invalid'):
                require_disjoint([pair])

    def test_extended_value_stores_are_owned_by_c_between_exact_asm_slices(self):
        expected = {
            'exp2_minus_one_retained_171': (0x6aa81, 0x32, 409, 508),
            'exp2_minus_one_retained_1ac': (0x6aabc, 0x28, 468, 508),
            'log2_multiply_retained_0': (0x6a3f1, 0x34, 95, 627),
            'log2_multiply_retained_3d': (0x6a42e, 0x06, 156, 627),
            'log2_extended_retained_0': (0x6a434, 0x6d, 162, 627),
            'log2_extended_retained_76': (0x6a4aa, 0x4f, 280, 627),
            'log2_extended_retained_ce': (0x6a502, 0xf4, 368, 627),
            'log2_extended_retained_1cb': (0x6a5ff, 0x06, 621, 627),
            'reduced_arctangent_retained_0': (0x6a0a6, 0x6c, 0, 355),
            'reduced_arctangent_retained_75': (0x6a11b, 0x84, 117, 355),
            'reduced_arctangent_retained_102': (0x6a1a8, 0x61, 258, 355),
            'evaluate_odd_polynomial_retained_0': (0x6ac22, 0x3b, 82, 154),
            'evaluate_odd_polynomial_retained_44': (0x6ac66, 0x04, 150, 154),
            'trig_reduce_and_evaluate_retained_0': (0x6a6cc, 0x42, 198, 737),
            'trig_reduce_and_evaluate_retained_4b_retained_0': (0x6a717, 0x19b, 273, 737),
            'trig_reduce_and_evaluate_retained_4b_retained_1a4': (0x6a8bb, 0x08, 693, 737),
            'divide_extended_retained_0': (0x697d3, 0x1e, 0, 763),
            'divide_extended_retained_27': (0x697fa, 0x03, 39, 763),
            'multiply_extended_retained_0': (0x699a8, 0x1e, 469, 763),
            'multiply_extended_retained_27': (0x699cf, 0x03, 508, 763),
            'add_extended_retained_0': (0x69574, 0x1e, 14, 468),
            'add_extended_retained_27': (0x6959b, 0x03, 53, 468),
            'add_extended_stack_retained_0': (0x6959e, 0x22, 56, 468),
            'add_extended_stack_retained_2b': (0x695c9, 0x05, 99, 468),
            'fldz_retained_0': (0x68d0d, 0x2f, 486, 573),
            'fldz_retained_38': (0x68d45, 0x1f, 542, 573),
            'fld1_retained_0': (0x68b71, 0x2f, 169, 573),
            'fld1_retained_3e': (0x68baf, 0x05, 231, 573),
            'fptan_retained_0': (0x68de0, 0x38, 124, 266),
            'fptan_retained_47': (0x68e27, 0x05, 195, 266),
            'extend_integer_retained_0': (0x69b92, 0x3a, 0, 198),
            'extend_integer_retained_43': (0x69bd5, 0x03, 67, 198),
            'partial_remainder_retained_0_retained_0': (0x6a209, 0x29, 0, 225),
            'partial_remainder_retained_0_retained_32': (0x6a23b, 0x22, 50, 225),
            'exp2_minus_one_retained_0_retained_0': (0x6a910, 0x7f, 40, 508),
            'exp2_minus_one_retained_0_retained_88': (0x6a998, 0xe0, 176, 508),
        }
        actual = {row[0]: row for row in suite.ROUTINES if row[0] in expected}
        from extended_field_placements import placements
        field_ranges = {(raw - 0x25600, size) for raw, _, size in placements()}
        from verify_c_leaf import (WORD_OP_SITES, EXPONENT_BIAS_SITES, EXTENDED_SIGN_SITES,
                                   EXTENDED_BIT_SITES, FP_IMMEDIATE_SITES, MORE_FIELD_SITES, EXTENDED_STORE_SITES)
        field_ranges.update((raw - 0x25600, 2) for raw, _ in WORD_OP_SITES)
        field_ranges.update((raw - 0x25600, 5) for raw, _ in EXPONENT_BIAS_SITES)
        field_ranges.update((raw - 0x25600, 4) for raw, _ in EXTENDED_SIGN_SITES)
        field_ranges.update((raw - 0x25600, size) for raw, size in EXTENDED_BIT_SITES)
        field_ranges.update((raw - 0x25600, size) for raw, size in FP_IMMEDIATE_SITES)
        field_ranges.update((raw - 0x25600, size) for raw, size in MORE_FIELD_SITES)
        field_ranges.update((raw - 0x25600, size) for raw, size in EXTENDED_STORE_SITES)
        from verify_c_leaf import FP_CONSTANT_SITES
        field_ranges.update((raw - 0x25600, 5) for _, raw in FP_CONSTANT_SITES)
        from x87_top_placements import TOP_TABLE_OFFSETS, CLEAR_TABLE_OFFSETS, EMPTY_TABLE_OFFSETS
        field_ranges.update((raw - 0x25600, 8) for raw in TOP_TABLE_OFFSETS + CLEAR_TABLE_OFFSETS + EMPTY_TABLE_OFFSETS)
        from x87_top_placements import STATUS_STORE_DX_OFFSETS, TAG_MERGE_AX_OFFSETS
        field_ranges.update((raw - 0x25600, 5) for raw in STATUS_STORE_DX_OFFSETS + TAG_MERGE_AX_OFFSETS)
        from open_result_placements import OPEN_RESULT_OFFSETS
        field_ranges.update((raw - 0x25600, 6) for raw in OPEN_RESULT_OFFSETS)
        from x87_top_placements import TOP_INDEX_OFFSETS
        field_ranges.update((raw - 0x25600, 13) for raw in TOP_INDEX_OFFSETS)
        from x87_top_placements import STATUS_DX_OFFSETS
        field_ranges.update((raw - 0x25600, 5) for raw in STATUS_DX_OFFSETS)
        from x87_top_placements import CLEAR_TAG_OFFSETS, SET_TAG_OFFSETS
        field_ranges.update((raw - 0x25600, 5) for raw in CLEAR_TAG_OFFSETS + SET_TAG_OFFSETS)
        from x87_top_placements import RAW_OFFSETS as X87_TOP_OFFSETS
        field_ranges.update((raw - 0x25600, 5) for raw in X87_TOP_OFFSETS)
        from verify_c_leaf import _X87_EXTRA_ADDRESSES
        field_ranges.update((raw - 0x25600, 4) for raw, _ in _X87_EXTRA_ADDRESSES)
        field_ranges.add((0x8c6aa - 0x25600, 14))
        field_ranges.add((0x8c6df - 0x25600, 17))
        from planar_selector_placements import PLACEMENTS as PLANAR_SELECTORS
        field_ranges.update((raw - 0x25600, size) for raw, size, *_ in PLANAR_SELECTORS)
        from planar_step_placements import PLACEMENTS as PLANAR_STEP
        field_ranges.update((raw - 0x25600, hi - lo) for raw, lo, hi in PLANAR_STEP)
        field_ranges.add((0x97804 - 0x25600, 4))
        field_ranges.add((0x8f0cf - 0x25600, 2))
        field_ranges.update((raw - 0x25600, 2) for raw in (0x8a3fe, 0x8a413, 0x8a4fa))
        from graphics_port_placements import PORTS
        field_ranges.update((raw - 0x25600, 5) for _, _, sites in PORTS for raw in sites)
        from planar_constant_placements import PLACEMENTS as PLANAR_CONSTANTS
        field_ranges.update((raw - 0x25600, 2) for raw, _ in PLANAR_CONSTANTS)
        from planar_scan_setup_placements import placements as scan_setup_placements
        field_ranges.update((raw - 0x25600, hi - lo) for raw, _, lo, hi in scan_setup_placements())
        from fpu_word_compare_placements import SPECIAL_CX, BOUNDARY_DX
        field_ranges.update((raw - 0x25600, 5) for raw in SPECIAL_CX + BOUNDARY_DX)
        from verify_c_leaf import X87_ADDRESS_PLACEMENTS
        field_ranges.update((raw - 0x25600, 4) for raw, _, _ in X87_ADDRESS_PLACEMENTS)
        for symbol, (address, size, offset, group_size) in expected.items():
            with self.subTest(symbol=symbol):
                if symbol.startswith('extend_integer_retained_'):
                    # Later frame splits can rename either side of this range.
                    from verify_c_leaf import LEAVES
                    end = address + size
                    spans = []
                    for name, source, _, start, length, _ in suite.ROUTINES:
                        if (source == 'runtime/fpu_extend_values.asm' and name.rsplit('_', 2)[-2] != 'c'
                                and address <= start and start + length <= end):
                            self.assertEqual(suite.GROUP_SLICES[name], (offset + start - address, group_size))
                            spans.append((start, length))
                    spans.extend((raw - 0x25600, length) for raw, length in LEAVES.values()
                                 if address <= raw - 0x25600 and raw - 0x25600 + length <= end)
                    cursor = address
                    for start, length in sorted(spans):
                        self.assertEqual(start, cursor)
                        cursor += length
                    self.assertEqual(cursor, end)
                    continue
                parts = [r for r in suite.ROUTINES if r[0].startswith(symbol + '_field_reads_')
                         or r[0].startswith(symbol + '_word_op_')
                         or r[0].startswith(symbol + '_extended_sign_')
                         or r[0].startswith(symbol + '_extended_bits_')
                         or r[0].startswith(symbol + '_fp_immediate_')
                         or r[0].startswith(symbol + '_fp_constant_')
                         or r[0].startswith(symbol + '_more_fields_')
                         or r[0].startswith(symbol + '_extended_store_')
                         or r[0].startswith(symbol + '_x87_table_')
                         or r[0].startswith(symbol + '_x87_tag_')
                         or r[0].startswith(symbol + '_x87_top_')
                         or r[0].startswith(symbol + '_x87_status_dx_')
                         or r[0].startswith(symbol + '_x87_top_index_')
                         or r[0].startswith(symbol + '_open_result_test_')
                         or r[0].startswith(symbol + '_x87_store_merge_')
                         or r[0].startswith(symbol + '_slot_address_')
                         or r[0].startswith(symbol + '_fpu_word_compare_')
                         or r[0].startswith(symbol + '_interrupt_register_save_')
                         or r[0].startswith(symbol + '_interrupt_register_load_')
                         or r[0].startswith(symbol + '_planar_selector_')
                         or r[0].startswith(symbol + '_planar_constant_')
                         or r[0].startswith(symbol + '_planar_step_')]
                if symbol in actual and not parts:
                    row = actual[symbol]
                    self.assertEqual((row[3], row[4]), (address, size))
                    self.assertEqual(suite.GROUP_SLICES[symbol], (offset, group_size))
                    continue
                if symbol in actual:
                    parts.append(actual[symbol])
                self.assertTrue(parts)
                cursor = address
                for name, _, _, start, length, _ in sorted(parts, key=lambda row: row[3]):
                    self.assertEqual(start, cursor)
                    self.assertEqual(suite.GROUP_SLICES[name], (offset + start - address, group_size))
                    if name.rsplit('_', 2)[-2] == 'c' and any(tag in name for tag in ('_field_reads_c_', '_word_op_c_', '_exponent_bias_c_', '_extended_sign_c_', '_extended_bits_c_', '_fp_immediate_c_', '_fp_constant_', '_more_fields_c_', '_extended_store_c_', '_x87_table_c_', '_x87_tag_c_', '_x87_top_c_', '_x87_status_dx_c_', '_x87_top_index_c_', '_open_result_test_c_', '_x87_store_merge_c_', '_slot_address_', '_fpu_word_compare_c_', '_interrupt_register_save_c_', '_interrupt_register_load_c_', '_planar_selector_c_', '_planar_step_c_', '_planar_constant_')):
                        self.assertIn((start, length), field_ranges)
                    cursor += length
                self.assertEqual(cursor, address + size)


class ActorProfileMovement(unittest.TestCase):
    def test_profile_two_movement_no_longer_needs_manual_assembly_fixups(self):
        from verify_assembly_suite import DATA_POINTER_SITES, GROUP_SLICES, ROUTINES

        owner = 'update_actor_profile_two_mode_one'
        self.assertFalse(any(name.startswith(owner) for name in DATA_POINTER_SITES))
        self.assertFalse(any(name.startswith(owner) for name in GROUP_SLICES))
        self.assertFalse(any(row[0].startswith(owner) or
                             row[3] < 0x14b50 + 2241 and row[3] + row[4] > 0x14b50
                             for row in ROUTINES))


class ActorAngleNormalizationSlices(unittest.TestCase):
    def test_exact_c_spans_are_split_from_three_actor_profiles(self):
        from verify_assembly_suite import DATA_POINTER_SITES, GROUP_SLICES, ROUTINES
        profiles = (
            ('update_actor_profile_two_mode_three', 0x16aa8, 1651, 0x232, 106,
             'src/fate/actor_profile_two_mode_three.asm'),
            ('update_actor_profile_one_mode_three', 0x18a37, 1651, 0x232, 106,
             'src/fate/actor_profile_one_mode_three.asm'),
            ('update_actor_profile_one_mode_six', 0x190aa, 1544, 0x214, 93,
             'src/fate/actor_profile_one_mode_six.asm'),
        )
        for name, base, size, start, fixups, source_path in profiles:
            with self.subTest(name=name):
                rows = sorted((row for row in ROUTINES if row[1] == source_path[4:]),
                              key=lambda row: row[3])
                self.assertEqual(len(rows), 10)
                self.assertEqual(rows[0][0], name + '_before_angle_c')
                from actor_visibility import placements as visibility
                sight = [(at, n) for _, at, n, _, _ in visibility() if base <= at < base + start]
                self.assertEqual(len(sight), 2)
                self.assertEqual(sum(n for _, n in sight), 205)
                cursor = base
                from actor_goal import placements as goals
                movement = [(at, n) for _, at, n, _, _ in goals() if base <= at < base + start]
                self.assertEqual(len(movement), 1)
                self.assertEqual(movement[0][1], 170)
                for address, count in sorted(sight + movement + [row[3:5] for row in rows[:2]]):
                    self.assertEqual(address, cursor)
                    cursor += count
                self.assertEqual(cursor, base + start)
                self.assertEqual(rows[2][3], base + start + 38)
                self.assertEqual(sum(row[4] for row in rows), size - 38 - 205 - 170 - 664 - 80 - (132 if size == 1544 else 209))
                for row in rows:
                    self.assertEqual(GROUP_SLICES[row[0]], (row[3] - base, size))
                # Include the post-sound writes and toggle reads.
                moved = 41 + 24 + 16 + (3 if size == 1544 else 12)
                self.assertEqual(sum(len(row[5]) for row in rows), fixups - moved)
                self.assertEqual(sum(len(DATA_POINTER_SITES[row[0]]) for row in rows), fixups - moved)
                source = Path(source_path).read_text(encoding='ascii')
                self.assertEqual(source.count('times 38 db 0 ; C-owned angle normalization'), 1)


class Vlineasm4PatchSlices(unittest.TestCase):
    VLINE_SPANS = {
        'vlineasm4_vinc_pair_0_': (0x99b11, 22),
        'vlineasm4_vinc_pair_1_': (0x99b27, 22),
        'vlineasm4_bufplce_pair_0_': (0x99b3d, 22),
        'vlineasm4_bufplce_pair_1_': (0x99b53, 22),
        'vlineasm4_palookup_pair_0_': (0x99b69, 22),
        'vlineasm4_palookup_pair_1_': (0x99b7f, 22),
    }
    MVLINE_SPANS = {
        'mvlineasm4_bufplce_pair_0_': (0x99c61, 22),
        'mvlineasm4_bufplce_pair_1_': (0x99c77, 22),
        'mvlineasm4_palookup_pair_0_': (0x99c8d, 22),
        'mvlineasm4_palookup_pair_1_': (0x99ca3, 22),
    }

    def _check_leaf_set(self, spans):
        from verify_c_leaf import LEAF_CODE_SLICES, LEAF_CONTEXT_FIXUPS, LEAVES
        from verify_c_suite import OBJECT_NAMES
        self.assertEqual({name: (LEAVES[name][0], LEAVES[name][1]) for name in spans}, spans)
        self.assertEqual({OBJECT_NAMES[name] for name in spans}, {'raspatch'})
        self.assertEqual({LEAF_CODE_SLICES[name] for name in spans},
                         {(name, 0, 22, 23) for name in spans})
        self.assertTrue(all(set(LEAF_CONTEXT_FIXUPS[name]) == {1, 7, 12, 18}
                            for name in spans))

    def test_vlineasm4_c_slices_and_residual_assembly(self):
        from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS
        from verify_c_suite import (COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, RASTER_SETUP)
        self._check_leaf_set(self.VLINE_SPANS)
        self.assertEqual(GROUPS['raspatch'][0], 734)
        all_patches = tuple(self.VLINE_SPANS) + tuple(self.MVLINE_SPANS)
        self.assertEqual(RASTER_SETUP[-10:], all_patches)
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['raspatch'][-10:],
                         tuple((name, 504 + 23 * index)
                               for index, name in enumerate(all_patches)))
        self.assertEqual((DATA_OFFSETS['__vince'], DATA_OFFSETS['__bufplce'],
                          DATA_OFFSETS['__palookupoffse']), (0x199020, 0x199040, 0x199010))
        self.assertEqual((CODE_OFFSETS['_machvinc1_immediate'],
                          CODE_OFFSETS['_machvpal3_immediate']), (0x645da, 0x64620))
        retained = [row for row in suite.ROUTINES
                    if row[0].startswith('vlineasm4__retained_')]
        self.assertEqual(sorted((row[3], row[4]) for row in retained),
                         [(0x74510, 1), (0x74595, 198)])
        self.assertEqual(sum(len(row[5]) for row in retained), 10)
        self.assertEqual(sum(size for _, size in self.VLINE_SPANS.values()), 132)
        self.assertIn('times 132 db 0', Path('src/engine/vcol4.asm').read_text(encoding='ascii'))

    def test_mvlineasm4_c_slices_and_residual_assembly(self):
        from verify_c_leaf import CODE_OFFSETS
        self._check_leaf_set(self.MVLINE_SPANS)
        self.assertEqual((CODE_OFFSETS['_machmv1_immediate'],
                          CODE_OFFSETS['_machmv11_immediate']), (0x6478a, 0x6475b))
        retained = [row for row in suite.ROUTINES
                    if row[0].startswith('mvlineasm4__retained_') and '_cursor_steps_c_' not in row[0]]
        self.assertEqual(sorted((row[3], row[4]) for row in retained),
                         [(0x74660, 1), (0x746b9, 86), (0x746b9 + 92, 136),
                          (0x746b9 + 234, 308)])
        self.assertEqual(sum(len(row[5]) for row in retained), 19)
        self.assertEqual(sum(size for _, size in self.MVLINE_SPANS.values()), 88)
        self.assertIn('times 88 db 0', Path('src/engine/mvcol4.asm').read_text(encoding='ascii'))


class BoardLoaderOwnershipTests(unittest.TestCase):
    def test_loaders_have_no_standalone_assembly_or_manual_sites(self):
        for name, start, end in (('initialize_destination', 0x26a2a, 0x276e5),
                                 ('prepare_loaded_board', 0x27a8c, 0x28710)):
            self.assertFalse(any(row[3] < end and start < row[3] + row[4]
                                 for row in suite.ROUTINES))
            self.assertNotIn(name, suite.DATA_POINTER_SITES)
            self.assertNotIn(name, suite._native_c_store_c_fixups)


class ExtendedComparatorSplitTests(unittest.TestCase):
    def test_nan_predicates_transfer_native_slices_and_keep_assembly_gaps(self):
        rows = [row for row in suite.ROUTINES
                if row[0].startswith('compare_extended_retained_')]
        merged = []
        for start, size in sorted((row[3], row[4]) for row in rows):
            if merged and merged[-1][0] + merged[-1][1] == start:
                merged[-1] = (merged[-1][0], merged[-1][1] + size)
            else:
                merged.append((start, size))
        self.assertEqual(merged, [
            (0x6973a, 1), (0x69740, 5), (0x6974c, 6),
            (0x69756, 5), (0x69762, 2), (0x69768, 107),
        ])
        from verify_c_leaf import FP_IMMEDIATE_SITES
        for row in rows:
            if '_fp_immediate_c_' in row[0]:
                self.assertIn((row[3] + 0x25600, row[4]), FP_IMMEDIATE_SITES)
        self.assertEqual(sum(len(row[5]) for row in rows), 0)


class HorizontalLineSizeSplitTests(unittest.TestCase):
    def test_c_store_spans_transfer_every_code_fixup_and_keep_asm_gaps(self):
        expected = {
            0: {1: 475604, 6: 475630, 11: 475410},
            17: {18: 475484, 23: 475524, 28: 475557, 33: 475607,
                 39: 475488, 45: 475528, 51: 475561, 57: 475698,
                 63: 475729, 69: 475763, 75: 475800, 81: 475491,
                 87: 475531, 93: 475564, 99: 475721, 105: 475755,
                 111: 475792, 117: 475826},
            132: {134: 475700, 140: 475731, 146: 475771, 152: 475802},
        }
        self.assertEqual(suite._native_c_store_c_fixups['sethlinesizes_'], expected)
        retained = [row for row in suite.ROUTINES
                    if row[0].startswith('sethlinesizes__retained_')]
        self.assertEqual(sorted((row[3], row[4]) for row in retained),
                         [(0x73fff, 2), (0x74069, 11), (0x7408c, 1)])
        self.assertEqual(sum(len(row[5]) for row in retained), 0)


class HLineSetupStoreSplitTests(unittest.TestCase):
    def test_native_c_prefixes_transfer_fixups_and_retain_short_jumps(self):
        expected = {
            'mhline_': {
                0: {1: 0x74b4a, 6: 0x74b63, 11: 0x74aec, 16: 0x306aac,
                    21: 0x74b24, 26: 0x74b75, 31: 0x74b7d,
                    36: 0x74b9d, 41: 0x74b00, 46: 0x306aa4, 51: 0x74b37,
                    56: 0x74b50, 61: 0x306aa8, 66: 0x74b44, 71: 0x74b5d},
            },
            'thline_': {
                0: {1: 0x74cb0, 6: 0x74cc9, 11: 0x74c5e, 16: 0x306aac,
                    21: 0x74cdf, 26: 0x74cf6, 31: 0x74c72, 36: 0x306aa4,
                    41: 0x74c9d, 46: 0x74cb6, 51: 0x306aa8, 56: 0x74caa,
                    61: 0x74cc3},
            },
        }
        self.assertEqual({name: suite._native_c_store_c_fixups[name] for name in expected}, expected)
        self.assertEqual(suite._native_c_store_data_sites, {
            'mhline_': {0: {16, 46, 61}},
            'thline_': {0: {16, 36, 51}},
            'sethlinesizes_': {0: set(), 17: set(), 132: set()},
        })
        retained = [row for row in suite.ROUTINES
                    if row[0].startswith(('mhline__retained_', 'thline__retained_'))]
        self.assertEqual(sorted((row[3], row[4]) for row in retained), [
            (0x74acb, 5), (0x74c31, 15),
        ])
        self.assertEqual(sum(len(row[5]) for row in retained), 0)


class AddressEaxRestoration(unittest.TestCase):
    def test_address_eax_has_c_ownership_and_no_assembly_ownership(self):
        from verify_c_leaf import CODE_OFFSETS, FUNCTION_ADDRESSES, LEAVES, LEAF_CODE_SLICES
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES
        symbol = 'address_eax_'
        self.assertEqual(LEAVES.get(symbol), (0x8d6ae, 6))
        self.assertEqual(LEAF_CODE_SLICES.get(symbol), (symbol, 0, 6, 6))
        self.assertEqual((FUNCTION_ADDRESSES.get(symbol), CODE_OFFSETS.get(symbol)),
                         (0x680ae, 0x680ae))
        self.assertEqual(OBJECT_NAMES.get(symbol), 'fpuaddr')
        self.assertEqual(GROUPS['fpuaddr'], (166, tuple(
            name for name, _ in COMPILER_GROUP_PUBLIC_LAYOUTS['fpuaddr'])))
        self.assertNotIn('address_eax', {row[0] for row in suite.ROUTINES})

    def test_register_address_helpers_have_c_ownership(self):
        from verify_c_leaf import CODE_OFFSETS, LEAVES
        from verify_c_suite import GROUPS
        expected = {
            'address_ecx_': (0x8d6b4, 0x680b4),
            'address_edx_': (0x8d6ba, 0x680ba),
            'address_ebx_': (0x8d6c0, 0x680c0),
            'address_esi_': (0x8d6d4, 0x680d4),
            'address_edi_': (0x8d6da, 0x680da),
        }
        for symbol, (raw, loaded) in expected.items():
            with self.subTest(symbol=symbol):
                self.assertEqual(LEAVES.get(symbol), (raw, 6))
                self.assertEqual(CODE_OFFSETS.get(symbol), loaded)
                self.assertNotIn(symbol[:-1], {row[0] for row in suite.ROUTINES})
        self.assertEqual(GROUPS['fpuaddr'][0], 166)

    def test_stack_address_helper_has_c_ownership(self):
        from verify_c_leaf import CODE_OFFSETS, LEAVES, LEAF_CODE_SLICES
        from verify_c_suite import GROUPS, OBJECT_NAMES
        symbol = 'address_esp_'
        self.assertEqual(LEAVES.get(symbol), (0x8d6c6, 8))
        self.assertEqual(CODE_OFFSETS.get(symbol), 0x680c6)
        self.assertEqual(LEAF_CODE_SLICES.get(symbol), (symbol, 0, 8, 8))
        self.assertEqual(OBJECT_NAMES.get(symbol), 'fpuaddr')
        self.assertEqual(GROUPS['fpuaddr'][0], 166)
        self.assertNotIn('address_esp', {row[0] for row in suite.ROUTINES})

    def test_stack_displacement_helpers_have_c_ownership(self):
        from verify_c_leaf import CODE_OFFSETS, LEAVES
        from verify_c_suite import GROUPS
        expected = {
            'address_esp_disp8_': (0x8d700, 0x68100, 10),
            'address_ebp_disp8_': (0x8d70a, 0x6810a, 10),
        }
        for symbol, (raw, loaded, size) in expected.items():
            with self.subTest(symbol=symbol):
                self.assertEqual(LEAVES.get(symbol), (raw, size))
                self.assertEqual(CODE_OFFSETS.get(symbol), loaded)
                self.assertNotIn(symbol[:-1], {row[0] for row in suite.ROUTINES})
        self.assertEqual(GROUPS['fpuaddr'][0], 166)

    def test_esp_disp32_uses_an_isolated_c_unit(self):
        from verify_c_leaf import CODE_OFFSETS, LEAVES, LEAF_CODE_SLICES
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES
        symbol = 'address_esp_disp32_'
        self.assertEqual(LEAVES.get(symbol), (0x8d748, 11))
        self.assertEqual(CODE_OFFSETS.get(symbol), 0x68148)
        self.assertEqual(LEAF_CODE_SLICES.get(symbol), (symbol, 0, 11, 11))
        self.assertEqual(OBJECT_NAMES.get(symbol), 'fpu32esp')
        self.assertEqual(GROUPS['fpu32esp'], (11, (symbol,)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['fpu32esp'], ((symbol, 0),))
        self.assertNotIn('address_esp_disp32', {row[0] for row in suite.ROUTINES})

    def test_ebp_disp32_uses_an_isolated_c_unit(self):
        from verify_c_leaf import CODE_OFFSETS, LEAVES, LEAF_CODE_SLICES
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES
        symbol = 'address_ebp_disp32_'
        self.assertEqual(LEAVES.get(symbol), (0x8d753, 11))
        self.assertEqual(CODE_OFFSETS.get(symbol), 0x68153)
        self.assertEqual(LEAF_CODE_SLICES.get(symbol), (symbol, 0, 11, 11))
        self.assertEqual(OBJECT_NAMES.get(symbol), 'fpu32ebp')
        self.assertEqual(GROUPS['fpu32ebp'], (11, (symbol,)))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['fpu32ebp'], ((symbol, 0),))
        self.assertNotIn('address_ebp_disp32', {row[0] for row in suite.ROUTINES})

if __name__ == '__main__':
    unittest.main()
