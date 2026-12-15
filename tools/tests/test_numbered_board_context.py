"""Exercise the numbered loader and its independent checks without storing game bytes."""
from contextlib import contextmanager
from hashlib import sha256
import unittest
from unittest.mock import patch

from test_verify_c_leaf import fixture
import verify_c_leaf as leaf
from verify_c_suite import GROUPS, OBJECT_NAMES, COMPILER_GROUP_PUBLIC_LAYOUTS, verify_group_layout

PUBLIC = 'load_numbered_board_'
ORIGIN = 0x276e5
SLOT = '_frame_player_x'
HELPERS = {'numbered_slot_': ('numslot', 169), 'append_numbered_tag_': ('ntagadd', 25)}


def synthetic(public=PUBLIC, length=935, name=SLOT, sites=(5, 910), relative=False,
              frame=1, change=None):
    code = bytearray(length)
    records = bytearray()
    for site in sites:
        if relative:
            code[site - 1] = 0xe8
        else:
            code[site:site+4] = (-4).to_bytes(4, 'little', signed=True)
        records.extend(((0xa4 if relative else 0xe4) | (site >> 8), site & 255, 0x16, frame, 1))
    if change is not None:
        code[change] ^= 1
    return fixture(bytes(records), bytes(code), name=public.encode(), external=name.encode())


@contextmanager
def pin(blob, public=PUBLIC):
    segments, _, externals, groups, fixups = leaf.parsed_leaf_object(blob)
    digest = sha256(segments[1]['data']).hexdigest()
    records = leaf.context_record_digest(leaf.context_records(externals, groups, fixups))
    with patch.dict(leaf.LEAF_CONTEXT_SHA256, {public: digest}), \
            patch.dict(leaf.LEAF_CONTEXT_RECORD_SHA256, {public: records}):
        yield


def bind(blob, public=PUBLIC):
    return leaf.bind_leaf_details(blob, public, leaf.DATA_OFFSETS, address=ORIGIN,
                                  functions=leaf.FUNCTION_ADDRESSES)


class NumberedBoardContext(unittest.TestCase):
    def test_whole_public_is_the_only_placement(self):
        from verify_assembly_suite import ROUTINES
        from restoration_registry import fixtures, section_binders

        self.assertEqual(leaf.LEAVES[PUBLIC], (0x4cce5, 935))
        self.assertEqual(leaf.FUNCTION_ADDRESSES[PUBLIC], ORIGIN)
        self.assertEqual(GROUPS['numboard'], (935, (PUBLIC,)))
        self.assertEqual({k for k, v in OBJECT_NAMES.items() if v in ('numboard', 'numslot', 'ntagadd')},
                         {PUBLIC})
        self.assertFalse(any(start < ORIGIN+935 and ORIGIN < start+size
                             for _, _, _, start, size, _ in ROUTINES))
        self.assertEqual({k for k, (start, size) in leaf.LEAVES.items()
                          if start < 0x4cce5+935 and 0x4cce5 < start+size}, {PUBLIC})
        for name in (PUBLIC, *HELPERS):
            self.assertIn(name, leaf.LEAF_CONTEXT_SHA256)
            self.assertIn(name, leaf.LEAF_CONTEXT_RECORD_SHA256)
            self.assertNotIn(name, leaf.LEAF_CODE_SLICES)
            self.assertNotIn(name, leaf.LEAF_CONTEXT_FIXUPS)
            self.assertNotIn(name, section_binders())
        self.assertTrue({'check_numbered_board', 'check_board_slot'} <=
                        {f.script for f in fixtures({'numboard'})})

    def test_valid_data_uses_signed_array_bias_and_relocates_every_site(self):
        obj = synthetic()
        verify_group_layout(obj, 935, [(PUBLIC, 0)])
        with pin(obj):
            code, refs = bind(obj)
        self.assertEqual(len(code), 935)
        self.assertEqual(refs, {5: 0x5ad98, 910: 0x5ad98})
        for site, target in refs.items():
            self.assertEqual(int.from_bytes(code[site:site+4], 'little'), target)

    def test_callee_is_relative_to_the_instruction_end(self):
        obj = synthetic(name='load_map_', relative=True)
        with pin(obj):
            code, refs = bind(obj)
            self.assertFalse(refs)
            for site in (5, 910):
                relative = int.from_bytes(code[site:site+4], 'little', signed=True)
                self.assertEqual(ORIGIN + site + 4 + relative, 0x49f89)
                for at in (site-1, site):
                    with self.assertRaisesRegex(ValueError, 'context digest'):
                        bind(synthetic(name='load_map_', relative=True, change=at))

    def test_symbolic_records_reject_changed_names_frames_and_order(self):
        obj = synthetic()
        with pin(obj):
            for other in (synthetic(name='_frame_player_y'), synthetic(frame=2),
                          synthetic(sites=(910, 5)), synthetic(sites=(5, 5, 910))):
                with self.assertRaisesRegex(ValueError, 'fixup records'):
                    bind(other)

    def test_body_including_loop_branches_and_ret_remains_pinned(self):
        with pin(synthetic()):
            for at in (0, 431, 500, 550, 555, 723, 750, 881, 932, 933, 934):
                with self.subTest(at=at), self.assertRaisesRegex(ValueError, 'context digest'):
                    bind(synthetic(change=at))

    def test_wrong_extent_or_public_cannot_replace_loader(self):
        for obj in (synthetic(length=934), synthetic(length=936), synthetic(public='unrelated_')):
            with self.assertRaises(ValueError):
                verify_group_layout(obj, 935, [(PUBLIC, 0)])

    def test_standalone_helpers_keep_full_objects_with_private_returns(self):
        for public, (unit, size) in HELPERS.items():
            self.assertEqual(GROUPS[unit], (size, ()))
            self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS[unit], ((public, 0),))
            self.assertNotIn(public, leaf.LEAVES)
            obj = synthetic(public, size, sites=(5, 13))
            verify_group_layout(obj, size, [(public, 0)])
            with pin(obj, public):
                code, refs = bind(obj, public)
                self.assertEqual((len(code), len(refs)), (size, 2))
                for at in (0, 5, 13, size-1):
                    with self.assertRaisesRegex(ValueError, 'context digest'):
                        bind(synthetic(public, size, sites=(5, 13), change=at), public)
                with self.assertRaisesRegex(ValueError, 'fixup records'):
                    bind(synthetic(public, size, name='_frame_player_y', sites=(5, 13)), public)
