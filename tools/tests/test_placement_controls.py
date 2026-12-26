"""Check separation of compiler comparison inputs and final CODE placements."""
import unittest

import board_update_layout as board
import clip_polygon_layout as polygon
import player_move_layout as movement
from placement_gaps import comparison_slices, gaps
from verify_c_leaf import CONTROL_LEAVES, LEAVES, SAVE_CONTROLS
from verify_c_suite import OBJECT_NAMES


class PlacementControls(unittest.TestCase):
    def test_slot_routines_replace_every_split_transfer_once(self):
        self.assertEqual(len(set(SAVE_CONTROLS)), 55)
        phases = sorted(CONTROL_LEAVES[name] for name in SAVE_CONTROLS)
        self.assertEqual(len({OBJECT_NAMES[name] for name in SAVE_CONTROLS}), 10)
        cursor = 0x54a6b
        for symbol, unit, size in (('read_game_data_', 'loadslot', 5432),
                                  ('write_game_data_', 'saveslot', 5409)):
            self.assertEqual(OBJECT_NAMES[symbol], unit)
            self.assertEqual(LEAVES[symbol], (cursor, size))
            end = cursor + size
            while cursor < end:
                offset, count = phases.pop(0)
                self.assertEqual(offset, cursor)
                self.assertGreater(count, 0)
                cursor += count
            self.assertEqual(cursor, end)
        self.assertFalse(phases)

    def test_comparison_inputs_are_verified_but_never_placed(self):
        from video_unit import CONTROLS
        self.assertEqual(len(CONTROLS), 31)
        self.assertEqual(len(CONTROL_LEAVES), 710)
        self.assertEqual(CONTROL_LEAVES['sprite_route_setup_control_'], (0x429ee, 1032))
        self.assertEqual(OBJECT_NAMES['sprite_route_setup_control_'], 'routedsp')
        self.assertLessEqual(set(CONTROLS.values()), CONTROL_LEAVES.keys())
        self.assertFalse(CONTROL_LEAVES.keys() & LEAVES.keys())
        self.assertFalse(CONTROL_LEAVES.keys() - OBJECT_NAMES.keys())
        for module, count, placed, kept in ((board, 257, 2, 2), (polygon, 214, 42, 340)):
            start = module.ENTRY + 0x25600
            self.assertEqual(sum(start <= offset < start + module.LENGTH
                                 for offset, _ in CONTROL_LEAVES.values()), count)
            parts = module.placements()
            self.assertEqual(len(parts), placed)
            self.assertEqual(sum(n for _, n in module.RETAIN.values()), kept)
            spans = list(module.RETAIN.values())
            for name, (offset, size) in module.RETAIN.items():
                self.assertEqual(LEAVES[name], (start + offset, size))
            for name, owner, dest, source, size in parts:
                self.assertEqual(OBJECT_NAMES[name], owner)
                self.assertEqual(LEAVES[name], (start + dest, size))
                self.assertEqual(dest, source)
                spans.append((dest, size))
            self.assertEqual(list(gaps(spans, module.LENGTH, module.OWNER)), [])

    def test_player_prefix_covers_the_frame_and_both_movement_paths(self):
        from verify_c_leaf import LEAF_CODE_SLICES
        base = movement.ENTRY + 0x25600
        controls = [(raw, n) for raw, n in CONTROL_LEAVES.values()
                    if base <= raw < base + movement.LENGTH]
        self.assertEqual((len(controls), sum(n for _, n in controls)), (128, 852))
        placed = list(movement.RETAIN.values())
        self.assertEqual(sum(n for _, n in placed), 257)
        for name, (pos, n) in movement.RETAIN.items():
            self.assertEqual(LEAVES[name], (base + pos, n))
        public_starts = dict(zip(movement.PUBLICS, (6, 0xb2, 0x273, 0x3db)))
        for name, public, pos, src, n in movement.RUNS:
            self.assertEqual(OBJECT_NAMES[name], movement.OWNER)
            self.assertEqual(LEAVES[name], (base + pos, n))
            self.assertEqual(LEAF_CODE_SLICES[name], (public, src, src + n, movement.PUBLICS[public][1]))
            self.assertEqual(pos - src, public_starts[public])
            placed.append((pos, n))
        self.assertEqual(len(placed), 18)
        self.assertEqual(list(gaps(placed, 1152, movement.OWNER)), [])

    def test_marker_rows_for_retained_geometry_exclude_comparison_sections(self):
        from hashlib import sha256
        from unittest.mock import patch
        import bind_player_geometry_sections as geometry
        from test_player_geometry_sections import fixture
        from report_watcom_markers import verified_switch_tables
        blob, model = fixture(geometry)
        geometry.verify_context.cache_clear()
        self.addCleanup(geometry.verify_context.cache_clear)
        with patch.dict(geometry.MODEL, model):
            rows = []
            for symbol, a, b, address in geometry.SECTIONS:
                body, refs = geometry.bind_section(blob, symbol, address, {})
                rows.append(dict(object='pgeom.obj', symbol=symbol, bytes=b-a,
                                 raw_offset=hex(address+0x25600),
                                 sha256=sha256(body).hexdigest(), le_pointers=len(refs)))

            def verify(spans):
                inventory = dict(spans=spans, non_routine_code_spans=[])
                return verified_switch_tables(inventory, 'pgeom.obj', blob)

            placed = [row for row in rows if row['symbol'] in LEAVES]
            self.assertEqual(len(placed), 2)
            self.assertEqual(verify(placed), ())
            for bad in (rows, placed[:-1], placed[:1] * 2, placed + placed[:1]):
                with self.assertRaisesRegex(ValueError, 'ownership'):
                    verify(bad)
            with self.assertRaisesRegex(ValueError, 'extent'):
                verify([dict(placed[0], bytes=1), placed[1]])

    def test_retained_instructions_cannot_move_or_change_size(self):
        base = board.ENTRY + 0x25600
        for addr, size in ((base + 0xd17, 2), (base + 0xd18, 3)):
            leaves = {'board_late_d18_': (addr, size)}
            with self.assertRaisesRegex(ValueError, 'retained C span'):
                comparison_slices(leaves, board, 'board_', (1, size))
        with self.assertRaisesRegex(ValueError, 'split control inventory'):
            comparison_slices({}, board, 'board_', (1, 2))

    def test_reject_duplicate_empty_and_out_of_bounds_ranges(self):
        for spans in ([(1, 1), (1, 1)], [(1, 0)], [(-1, 1)], [(7, 2)]):
            with self.assertRaisesRegex(ValueError, 'Invalid test placement'):
                list(gaps(spans, 8, 'test'))
