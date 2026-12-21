"""Whole vertical movement and pose body, live stack and transition to use."""
from hashlib import sha256
from struct import unpack_from
import unittest
from unittest.mock import patch

import bind_player_activation_sections as action
import bind_player_vertical_pose as motion
from test_player_activation_sections import fixture as phase_fixture


def fixture(**kwargs):
    return phase_fixture(motion, frame_size=20, **kwargs)


class PlayerVerticalPose(unittest.TestCase):
    def setUp(self):
        motion.verify_context.cache_clear()

    tearDown = setUp

    def test_one_phase_through_pose_with_no_previous_owners(self):
        from restoration_registry import section_binders
        from verify_c_leaf import LEAVES, LEAF_CODE_SLICES
        from verify_c_suite import OBJECT_NAMES
        from verify_assembly_suite import ROUTINES
        import bind_player_vertical_sections as vertical
        import bind_player_vertical_input_fields as inputs
        import bind_player_vertical_target_fields as target
        import bind_player_vertical_water_fields as water
        import bind_player_z_sections as z
        import bind_player_pose_sections as pose
        import bind_player_pose_fields as fields
        symbol = 'player_vertical_pose_phase'
        self.assertEqual(motion.SECTIONS, ((symbol, 3, 1390, 0x2b86d),))
        self.assertEqual(motion.OWNER_BOUNDS[1], action.OWNER_BOUNDS[0])
        self.assertEqual(LEAVES[symbol], (0x50e6d, 1387))
        self.assertEqual(LEAF_CODE_SLICES[symbol], ('update_vertical_pose_', 3, 1390, 1394))
        self.assertEqual({n for n, obj in OBJECT_NAMES.items() if obj == 'pvpose'}, {symbol})
        controls = {'pvert', 'pvinput', 'pvtarg', 'pvwater', 'pzmove', 'ppose', 'pposfld'}
        self.assertFalse(set(OBJECT_NAMES.values()) & controls)
        binders = section_binders()
        for old in (vertical, inputs, target, water, z, pose, fields):
            self.assertFalse(set(binders) & set(old.PUBLICS))
        self.assertFalse([n for n, _, _, at, size, _ in ROUTINES
                          if at < 0x2bdd8 and at + size > 0x2b86d])

    def test_all_absolute_and_relative_fields_are_typed(self):
        blob, model = fixture()
        (symbol, start, end, base), = motion.SECTIONS
        with patch.dict(motion.MODEL, model):
            code, refs = motion.bind_section(blob, symbol, base, {})
            self.assertEqual((len(code), len(refs)), (1387, 101))
            calls = []
            for site, name, relative, addend in motion.MODEL['fixups']:
                at = site - start
                if relative:
                    self.assertNotIn(at, refs)
                    self.assertEqual(base + at + 4 + unpack_from('<i', code, at)[0], motion.FUNCTIONS[name])
                    calls.append(name)
                else:
                    self.assertEqual(refs[at], motion.DATA[name] + addend)
            self.assertEqual(len(calls), 12)
            self.assertEqual(calls.count('absolute_long_'), 3)
            row = dict(symbol=symbol, bytes=end-start, raw_offset=hex(base+0x25600),
                       sha256=sha256(code).hexdigest(), le_pointers=len(refs))
            self.assertEqual(motion.verified_context_tables(blob, [row]), ())
            with self.assertRaises(ValueError):
                motion.verified_context_tables(blob, [])

    def test_omf_operands_and_frame_are_frozen(self):
        for relative in (True, False):
            for site, _, kind, _ in motion.MODEL['fixups']:
                if kind != relative:
                    continue
                for bad in ('missing', 'wrong_frame', 'wrong_target'):
                    blob, model = fixture(**{bad: site})
                    with patch.dict(motion.MODEL, model), self.assertRaises(ValueError):
                        motion.verify_context(blob)
        for at in (2, motion.SIZE - 2):
            blob, model = fixture(mutate=lambda raw: raw.__setitem__(at, 8))
            with patch.dict(motion.MODEL, model), self.assertRaisesRegex(ValueError, 'phase frame'):
                motion.verify_context(blob)

    def test_only_two_pose_exits_can_continue_to_use(self):
        blob, model = fixture()
        edges = motion.MODEL['branches']
        self.assertEqual(len(edges), 43)
        self.assertEqual([s for s, t, addr in edges if (t, addr) == (1390, 0x2bdd8)], [1220, 1328])
        self.assertEqual([s for s, t, addr in edges if (t, addr) == (668, 0x2bb06)], [607, 629])
        self.assertEqual([s for s, t, addr in edges if (t, addr) == (900, 0x2bbee)], [866, 881])
        for changed in (dict(branches=edges[:-1]), dict(continuations={}),
                        dict(continuations={'1390': 0x2bdd9}), dict(owner_bounds=[0x2b86d, 0x2bdd9])):
            with patch.dict(motion.MODEL, dict(model, **changed)), self.assertRaises(ValueError):
                motion.verify_context(blob)
        symbol, a, b, base = motion.SECTIONS[0]
        for sections in (((symbol, 0, b, base),), ((symbol, a, b-5, base),),
                         ((symbol, a, 668, base), ('other', 668, b, 0x2bb06))):
            with patch.dict(motion.MODEL, model), patch.object(motion, 'SECTIONS', sections):
                with self.assertRaises(ValueError):
                    motion.verify_context(blob)

    def test_stack_fields_land_on_instruction_boundaries(self):
        bounds = motion.MODEL['owner_boundaries']
        for offset in (156, 170, 344, 360, 465, 478, 1043, 1088, 1140, 1378):
            at = 0x2b86d + offset
            self.assertEqual(bounds[bounds.index(at)+1], at+4)
