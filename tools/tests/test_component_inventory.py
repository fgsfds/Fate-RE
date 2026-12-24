"""Ownership, evidence and virtual size are independent dimensions."""
import unittest

import component_inventory as audit


class ComponentTests(unittest.TestCase):
    def test_default_libraries_preserve_the_assembly_fallback(self):
        start = audit.CODE
        image = bytes(start) + b'abcdef'
        first = dict(raw_offset=start, region='CODE', bytes=2, component='graphics',
                     implementation='standalone assembly', source='blit.asm')
        second = dict(first, raw_offset=start+2, implementation='assembly table or alignment')
        selection = (start, b'abcd', 'vendor', 'blit')
        for historical, step in ((False, 'retain verified dependency'), (True, 'qualify historical library')):
            rows = [first.copy(), second.copy(), dict(first, raw_offset=start+4)]
            counts = audit.mark_library_code(rows, image, [selection], watcom100a=historical)
            self.assertEqual(counts, {'vendor': 4})
            self.assertEqual([audit.next_step(r) for r in rows], [step, step, 'identify provider'])
            self.assertEqual(rows[0]['library_member'], 'blit')
            self.assertEqual(rows[0]['source'], 'blit.asm')
            self.assertEqual(rows[1]['implementation'], 'assembly table or alignment')
            with self.assertRaisesRegex(ValueError, 'overlapping'):
                audit.mark_library_code(rows, image, [selection])
        for addr, data in ((start, b'abce'), (start+1, b'bcd'), (start, b'abc'), (start, b'')):
            with self.assertRaises(ValueError):
                audit.mark_library_code([first.copy(), second.copy()], image, [(addr, data, 'vendor', 'blit')])
        for kind in ('compiler instructions', 'inline assembly', 'compiler table or alignment'):
            with self.assertRaises(ValueError):
                audit.mark_library_code([dict(first, implementation=kind), second.copy()], image, [selection])

    def test_partition_refuses_same_size_different_coverage(self):
        audit.check_cover([dict(raw_offset=0, bytes=2), dict(raw_offset='0x2', bytes=1)], 0, 3)
        for bad in (1, 3):
            with self.assertRaises(ValueError):
                audit.check_cover([dict(raw_offset=0, bytes=2), dict(raw_offset=bad, bytes=1)], 0, 3)

    def test_split_overlapping_candidates_count_once(self):
        rows = [dict(raw_offset=0, bytes=20, implementation='inline assembly', region='CODE')]
        result = list(audit.split_regions(rows, {(2, 7): [('A', 'math', 'a'), ('B', 'crt', 'b')],
                                                  (7, 17): [('C', 'Build raster assembly', 'a.obj')]}))
        audit.check_cover(result, 0, 20)
        self.assertEqual([x['bytes'] for x in result], [2, 5, 10, 3])
        self.assertEqual(result[1]['alternatives'], ['A', 'B'])
        self.assertEqual(result[1]['component'], 'shared Watcom helpers')
        self.assertEqual(result[2]['implementation'], 'inline assembly')
        self.assertEqual(audit.next_step(result[2]), 'preserve original assembly')

    def test_unmeasured_is_never_assumed_C(self):
        r = dict(raw_offset='0x23', symbol='test_', bytes=4, object='test.obj')
        self.assertEqual(list(audit.instructions(r, None)), [(0, 4, 'C object unmeasured')])
        pending = {35: dict(r, status='unknown')}
        self.assertEqual(list(audit.instructions(r, pending)), [(0, 4, 'unmeasured instructions')])
        self.assertFalse(pending)
        marker = dict(r, status='measured', inline_offsets=[[1, 3]], inline_bytes=2, native_generated_bytes=2)
        self.assertEqual([kind for a, b, kind in audit.instructions(r, {35: marker})],
                         ['compiler instructions', 'inline assembly', 'compiler instructions'])
        for invalid in (dict(inline_offsets=[[1, 3], [2, 4]]), dict(object='stale.obj'), dict(inline_bytes=0)):
            with self.assertRaises(ValueError):
                list(audit.instructions(r, {35: dict(marker, **invalid)}))

    def test_widening_mask_is_compiler_generated(self):
        row = dict(raw_offset='0x99584', symbol='float_to_double_', bytes=86)
        ranges = list(audit.instructions(row, None))
        self.assertEqual(ranges[0], (0, 8, 'compiler instructions'))
        self.assertEqual(sum(hi - lo for lo, hi, kind in ranges if kind == 'inline assembly'), 19)

    def test_thunks_are_instructions(self):
        def block(**row):
            return list(audit.implementation(dict(bytes=3, **row), 'a', 'non_routine_code_spans', b'', None))
        self.assertEqual(block(content='instructions')[0][2], 'standalone assembly')
        self.assertEqual(block()[0][2], 'assembly table or alignment')

    def test_ledger_rejects_conflicts_and_counts_virtual_bytes_separately(self):
        claims, virtual, rejected = audit.candidate_ranges(audit.read(audit.HISTORY))
        self.assertNotIn('crt/201', [key for group in claims.values() for key, _, _ in group])
        self.assertIn('crt/201', rejected)
        self.assertTrue(all(hi <= audit.END for _, hi in claims))
        self.assertTrue(all(audit.number(r['ds_offset']) + audit.DATA >= audit.END for r in virtual))
        self.assertEqual(sum(hi - lo for (lo, hi), rows in claims.items()
                             if lo < audit.DATA and rows[0][1].startswith('Build ')), 132731)
        self.assertEqual(sum(hi - lo for (lo, hi), rows in claims.items()
                             if lo >= audit.DATA and rows[0][1].startswith('Build ')), 2688)
