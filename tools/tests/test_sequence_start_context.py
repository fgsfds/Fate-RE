"""Sequence placement and OMF regressions with no stored game object or CODE dump."""
from contextlib import contextmanager
from hashlib import sha256
from struct import unpack_from
import unittest
from unittest.mock import patch

import check_start_sequence as seq
from test_verify_c_leaf import fixture
import verify_c_leaf as leaf

PUBLIC = 'start_sequence_'
FIRST = 'sequence_start_before_move'
LAST = 'sequence_start_move_and_finish'
SLOT = '_start_sequence_count'


def synthetic(sites, name=SLOT, relative=False, size=1017):
    data = bytearray(size)
    fixups = bytearray()
    for site in sites:
        if relative:
            data[site - 1] = 0xe8
        fixups += bytes([(0xa4 if relative else 0xe4) | (site >> 8), site & 255, 0x16, 1, 1])
    return fixture(bytes(fixups), bytes(data), name=PUBLIC.encode(), external=name.encode())


@contextmanager
def pin(blob):
    segments, _, externals, groups, fixups = leaf.parsed_leaf_object(blob)
    code = sha256(segments[1]['data']).hexdigest()
    records = leaf.context_record_digest(leaf.context_records(externals, groups, fixups))
    with patch.dict(leaf.LEAF_CONTEXT_SHA256, {PUBLIC: code}), \
            patch.dict(leaf.LEAF_CONTEXT_RECORD_SHA256, {PUBLIC: records}):
        yield


class SequenceStartContext(unittest.TestCase):
    def test_public_and_placements_share_one_verified_context(self):
        from verify_assembly_suite import ROUTINES
        from verify_c_suite import COMPILER_GROUP_PUBLIC_LAYOUTS, GROUPS, OBJECT_NAMES

        self.assertEqual(leaf.FUNCTION_ADDRESSES[PUBLIC], seq.ADDRESS)
        self.assertEqual(GROUPS['startseq'], (1017, ()))
        self.assertEqual(COMPILER_GROUP_PUBLIC_LAYOUTS['startseq'], ((PUBLIC, 0),))
        self.assertEqual({k for k, v in OBJECT_NAMES.items() if v == 'startseq'}, {FIRST, LAST})
        self.assertEqual(leaf.LEAF_CONTEXT_LITERALS[PUBLIC], (0, sha256(b'').hexdigest(), {}))
        self.assertIn(PUBLIC, leaf.LEAF_CONTEXT_RECORD_SHA256)
        self.assertIn(PUBLIC, leaf.LEAF_CONTEXT_SHA256)
        for symbol, left, right in ((FIRST, 0, 853), (LAST, 859, 1017)):
            self.assertEqual(leaf.LEAF_CODE_SLICES[symbol], (PUBLIC, left, right, 1017))
            self.assertEqual(leaf.LEAVES[symbol], (0x375dd + left, right - left))
        self.assertEqual([r[3:] for r in ROUTINES if r[2] == 'startseq.bin'], [(0x12332, 6, {})])
        self.assertFalse({'seqtile', 'seqarg'} & set(OBJECT_NAMES.values()))
        for expected, actual in ((seq.DATA, leaf.DATA_OFFSETS), (seq.FUNCTIONS, leaf.FUNCTION_ADDRESSES)):
            self.assertEqual({k: actual[k] for k in expected}, expected)

    def test_focused_probe_requests_assembly_and_reports_the_handoff(self):
        from restoration_registry import fixtures
        from restore import routine_context

        check, = [f for f in fixtures({'startseq'}) if f.script == 'check_sequence_start_phase']
        self.assertIn('{asm}/startseq.bin', check.arguments)
        self.assertEqual(check.objects, {'startseq', 'advance', 'add', 'initseq'})
        ctx = routine_context('start_sequence')
        self.assertEqual(ctx['enclosing_routine'], dict(
            symbol='start_sequence', loaded_address='0x11fdd', bytes=1017,
            compiler_bytes=1011, assembly_bytes=6))
        self.assertEqual([row['binary'] for row in ctx['assembly']], ['startseq.bin'])
        self.assertTrue(ctx['attempts']['lines'])

    def test_two_data_sites_rebase_without_moving_the_assembly(self):
        obj = synthetic((17, 900))
        with pin(obj):
            for loaded in (True, False):
                code, sites = seq.placed(obj, b'ABCDEF', loaded)
                expected = seq.DATA[SLOT] + (0x80000 if loaded else 0)
                self.assertEqual(code[853:859], b'ABCDEF')
                self.assertEqual(sites, {17: expected, 900: expected})
                for site in sites:
                    self.assertEqual(unpack_from('<I', code, site)[0], expected)

    def test_relative_calls_on_both_sides_share_the_public_base(self):
        obj = synthetic((91, 924), 'sequence_move_', True)
        with pin(obj):
            for entry in (seq.ADDRESS, 0x380000):
                code, sites = seq.placed(obj, b'ABCDEF', address=entry)
                self.assertFalse(sites)
                for site in (91, 924):
                    self.assertEqual(entry + site + 4 + unpack_from('<i', code, site)[0],
                                     seq.FUNCTIONS['sequence_move_'])

    def test_both_intersections_and_bad_sizes_are_rejected(self):
        for site in (850, 851, 852, 856, 857, 858):
            obj = synthetic((site,))
            with self.subTest(site=site), pin(obj), self.assertRaisesRegex(ValueError, 'crosses'):
                seq.placed(obj, b'ABCDEF')
        for size in (1016, 1018):
            obj = synthetic((17,), size=size)
            with self.subTest(size=size), pin(obj), self.assertRaisesRegex(ValueError, 'extent'):
                seq.placed(obj, b'ABCDEF')
        for length in (0, 5, 7):
            with self.assertRaisesRegex(ValueError, 'fragment length'):
                seq.placed(b'', bytes(length))

    def test_compiler_record_or_excluded_byte_drift_is_rejected(self):
        from check_ripple_stack import mutate_public_byte

        obj = synthetic((17, 900))
        with pin(obj):
            for other in (synthetic((17,)), synthetic((17, 901)), synthetic((17, 900), 'unknown'),
                          synthetic((17, 853, 900))):
                with self.assertRaisesRegex(ValueError, 'fixup records'):
                    seq.placed(other, b'ABCDEF')
            for site in (0, 852, *range(853, 859), 859, 1016):
                with self.subTest(site=site), self.assertRaisesRegex(ValueError, 'context digest'):
                    seq.placed(mutate_public_byte(obj, PUBLIC, site), b'ABCDEF')
