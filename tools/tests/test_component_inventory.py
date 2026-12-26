"""Ownership, evidence and virtual size are independent dimensions."""
import unittest

import component_inventory as audit


class ComponentTests(unittest.TestCase):
    def test_optional_libraries_preserve_source_ownership(self):
        start = audit.CODE
        image = bytes(start) + b'abcdef'
        first = dict(raw_offset=start, region='CODE', bytes=2, component='graphics',
                     implementation='standalone assembly', source='blit.asm')
        second = dict(first, raw_offset=start+2, implementation='assembly table or alignment')
        selection = (start, b'abcd', 'vendor', 'blit')
        for historical, step in ((False, 'retain verified dependency'), (True, 'qualify historical library')):
            rows = [first.copy(), second.copy(), dict(first, raw_offset=start+4)]
            counts = audit.mark_library_code(rows, image, [selection], active=not historical)
            self.assertEqual(counts, {'vendor': 4})
            self.assertEqual(audit.selected_libraries(rows), {} if historical else {'vendor': 4})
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

    def test_complete_member_checks_source_ranges_without_taking_ownership(self):
        from historical_vendor import comparison_code
        raw, address = audit.CODE, 0x10000
        code = b'\x20\0\0\0\x44\0\0\0\xc3'
        image = bytes(raw) + code
        pointers = {address: 0x10020, address + 4: 0x80044}
        fixups = [dict(site=0, object=1, offset=0x20, relative=False),
                  dict(site=4, object=2, offset=0x44, relative=False)]
        member = dict(name='test', address=address, size=len(code), slices=[[0, 4]], fixups=fixups)
        members = [('lib', member, code)]
        first = dict(raw_offset=hex(raw), region='CODE', bytes=4, component='unidentified',
                     implementation='standalone assembly', source='fallback.asm')
        rows = [first, dict(first, raw_offset=hex(raw+4), implementation='compiler instructions',
                            source='src.c'),
                dict(first, raw_offset=hex(raw+8), bytes=1, implementation='inline assembly',
                     source='src.c')]
        self.assertEqual(audit.mark_library_code(rows, image, comparison_code(members), active=True), {'lib': 4})
        before = [r.copy() for r in rows]
        counts = audit.match_library_members(rows, image, pointers, members)['lib']
        self.assertEqual((counts['members'], counts['code_bytes'], counts['fields'], counts['le_sites']),
                         (1, 9, 2, 2))
        self.assertEqual(counts['implementations']['compiler instructions'], 4)
        self.assertEqual(rows, [dict(r, library_match=dict(package='lib', member='test')) for r in before])
        self.assertEqual(audit.next_step(rows[0]), 'retain verified dependency')
        self.assertEqual(audit.next_step(rows[2]), 'qualify historical library')
        for invalid in ({address: 0x10020}, {**pointers, address: 0x80020},
                        {**pointers, address+4: 0x10044}, {**pointers, address+4: 0x80045},
                        {**pointers, address+8: 0x80044}, {**pointers, address-1: 0x10020}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                audit.match_library_members([r.copy() for r in before], image, invalid, members)
        with self.assertRaisesRegex(ValueError, 'CODE differs'):
            audit.match_library_members(before, image[:-1] + b'X', pointers, members)
        for bad in (rows, before[:-1], [*before[:-1], dict(before[-1], bytes=2)],
                    [dict(before[0], library_member='other'), *before[1:]]):
            with self.assertRaises(ValueError):
                audit.match_library_members([r.copy() for r in bad], image, pointers, members)

    def test_math_evidence_is_separate_from_bundled_code_and_requires_full_images(self):
        from watcom_assembly import assembly_source, math_evidence
        from historical_vendor import bundled_members
        self.assertNotIn('math', {kind for kind, _, _ in bundled_members()})
        items = list(math_evidence())
        self.assertEqual([(m['name'], len(m['fixups'])) for _, m, _ in items], [('dosinite', 40), ('fchop', 0)])
        for kind, row, code in items:
            self.assertIsNone(code)
            self.assertTrue(assembly_source(kind, row).endswith('.asm'))
            with self.assertRaisesRegex(ValueError, 'Stale Watcom assembly'):
                assembly_source(kind, dict(row, sha256='changed'))
        with self.assertRaisesRegex(ValueError, 'Historical math CODE differs'):
            list(math_evidence(bytes(audit.END)))

    def test_crt_assembly_covers_both_startup_segments_and_unselected_x87_helper(self):
        from historical_crt import inventory
        from watcom_assembly import assembly_source, crt_evidence
        items = list(crt_evidence())
        self.assertEqual(len(items), 6)
        names = [row['name'] for _, row, _ in items]
        self.assertEqual(set(names), {'__stos', 'cstrt386', 'ini87386', 'spawn386', 'stk386'})
        self.assertEqual(names.count('cstrt386'), 2)
        self.assertEqual(sum(m['size'] for _, m, _ in items), 1223)
        self.assertEqual(sum(len(m['fixups']) for _, m, _ in items), 59)
        self.assertNotIn('ini87386', {r['name'] for r in inventory()})
        for kind, row, code in items:
            self.assertIsNone(code)
            self.assertTrue(assembly_source(kind, row).endswith('/' + row['name'] + '.asm'))
            with self.assertRaisesRegex(ValueError, 'Stale Watcom assembly'):
                assembly_source(kind, dict(row, sha256='changed'))
        with self.assertRaisesRegex(ValueError, 'Historical crt CODE differs'):
            list(crt_evidence(bytes(audit.END)))

    def test_distinct_segments_count_one_archive_member(self):
        rows = [dict(raw_offset=audit.CODE + i, bytes=1, region='CODE',
                     implementation='standalone assembly') for i in range(2)]
        members = [('lib', dict(name='startup', member_offset=512, address=0x10000 + i,
                                size=1, fixups=[]), bytes([i])) for i in range(2)]
        counts = audit.match_library_members(rows, bytes(audit.CODE) + bytes([0, 1]), {}, members)
        self.assertEqual((counts['lib']['members'], counts['lib']['code_bytes']), (1, 2))

    def test_watcom_source_evidence_only_keeps_measured_source_assembly(self):
        from historical_vendor import inventory
        from watcom_assembly import assembly_source, declarations
        io = next(m for m in inventory('clib105') if m['name'] == 'io386')
        self.assertIsNone(assembly_source('clib105', dict(name='memalloc')))
        self.assertIsNone(assembly_source('unverified', io))
        with self.assertRaisesRegex(ValueError, 'Stale Watcom assembly'):
            assembly_source('clib105', dict(io, sha256='changed'))
        self.assertEqual(declarations('xdefp "C",_dos_read\npublic A,B ; public C\n; public D'),
                         {'_dos_read_', 'A', 'B'})

        code = b'abcdefg'
        kinds = ['compiler instructions', 'compiler table or alignment', 'C object unmeasured',
                 'inline assembly', 'standalone assembly', 'assembly table or alignment',
                 'standalone assembly']
        rows = [dict(raw_offset=audit.CODE + i, region='CODE', bytes=1, implementation=kind)
                for i, kind in enumerate(kinds)]
        rows[-1].update(library_role='default', library_provider='clib105', library_member='io386')
        member = dict(io, address=0x10000, size=len(code), fixups=[])
        audit.match_library_members(rows, bytes(audit.CODE) + code, {}, [('clib105', member, code)])
        self.assertEqual([row.get('historical_assembly', False) for row in rows],
                         [False, False, False, True, True, True, False])
        self.assertEqual(rows[3]['watcom_assembly_source'], 'bld/clib/_dos/a/io386.asm')
        self.assertEqual([r['implementation'] for r in rows], kinds)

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

    def test_far_move_keeps_only_the_measured_forward_helper(self):
        claims = {(0, 98): [('crt/246', 'Watcom runtime and C library', 'fmemmove')]}
        def part(offset, n, kind):
            return dict(raw_offset=offset, bytes=n, implementation=kind,
                        region='CODE', object='rtfmove.obj')
        spans = [part(0, 66, 'compiler instructions'), part(66, 4, 'inline assembly'),
                 part(70, 2, 'compiler instructions'), part(72, 8, 'inline assembly'),
                 part(80, 18, 'compiler instructions')]
        result = list(audit.split_regions(spans, claims))
        self.assertEqual([r.get('historical_helper') for r in result],
                         [None, 'copy_forward', None, 'copy_forward', None])
        self.assertEqual(audit.next_step(result[1]), 'preserve original assembly')
        for altered in [part(65, 4, 'inline assembly'), part(66, 4, 'compiler instructions'),
                        part(66, 14, 'inline assembly'),
                        dict(spans[1], object='other.obj')]:
            row, = audit.split_regions([altered], claims)
            self.assertNotIn('historical_assembly', row)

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

    def test_interrupt_candidates_keep_source_ownership_and_distinct_serial_callers(self):
        evidence = audit.read(audit.HISTORY)
        claims, _, _ = audit.candidate_ranges(evidence)
        for ordinal, address, sites, neighbors, other in (
                (270, 0x603dc, ('0x628', '0x7dc'), [59, 61], 1),
                (271, 0x60409, ('0x7a1', '0x822'), [61, 148], 3)):
            member, = [m for m in evidence['members'] if m['package'] == 'crt' and m['ordinal'] == ordinal]
            self.assertEqual(member['caller_package'], 'multi')
            self.assertEqual(member['callers'], dict(zip(('comon_', 'comoff_'), sites)))
            self.assertEqual(member['neighbors'], neighbors)
            self.assertEqual(len(set(member['rejected_addresses'])), other)
            self.assertNotIn(hex(address), member['rejected_addresses'])
            raw = audit.CODE + address - 0x10000
            entry = dict(raw_offset=raw, bytes=2, region='CODE', object='rtirq.obj',
                         source='src/runtime/dos_interrupt_helpers.c', implementation='inline assembly')
            row, = audit.split_regions([entry], claims)
            self.assertEqual(row['alternatives'], ['crt/' + str(ordinal)])
            self.assertEqual(row['source'], entry['source'])
            self.assertEqual(audit.next_step(row), 'qualify historical library')

    def test_mixer_candidates_cover_whole_members_once(self):
        evidence = audit.read(audit.HISTORY)
        claims, _, _ = audit.candidate_ranges(evidence)
        for address, size, count, fields in ((0x6bdb8, 8002, 128, 608), (0x6dcfc, 2410, 32, 32)):
            raw = address + audit.CODE - 0x10000
            owners = claims[raw, raw + size]
            self.assertEqual({key.split('/')[0] for key, _, _ in owners}, {'sos40', 'sosrr'})
            matches = [m for m in evidence['members'] if audit.number(m['address']) == address]
            self.assertEqual(len(matches), 2)
            for m in matches:
                table = m['dispatch_table']
                self.assertEqual((table['offset'], table['size'], table['entries']), (1, 1024, count))
                self.assertEqual((m['size'], m['references']), (size, fields))
                self.assertEqual(table.get('overlay', False), count == 128 or m['package'] == 'sos40')
        self.assertEqual(sum(hi - lo for (lo, hi), owners in claims.items()
                             if lo < audit.DATA and owners[0][1] == 'HMI audio'), 27296)
