"""Synthetic renderer tests; real inventory/document drift is checked by CI."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from restoration_diagram import progress_table, scope_bytes, trial_details
import restoration_coverage

from compare_exe import TARGET_SHA256
from code_attribution import assembly_plan, library_code_bytes
from restoration_coverage import (START, END, ATTR_START, ATTR_END, attribution_text,
                                  coverage_text, update_document, update_attribution, text_sha_matches)


class CoverageRendering(unittest.TestCase):
    def test_new_inline_sites_only_replace_standalone_code(self):
        check = restoration_coverage.check_standalone_inline
        transfer = dict(previous_standalone_bytes=6, net_compiler_bytes=4)
        row = dict(bytes=16, previous_standalone_ranges=[[1, 5], [8, 10]],
                   previous_inline_ranges=[[12, 14]], standalone_to_inline_ranges=[[2, 4]],
                   inline_offsets=[[2, 4], [12, 14]], inline_bytes=4)
        check(transfer, [row])
        for change in (dict(standalone_to_inline_ranges=[[3, 5]]),
                       dict(previous_standalone_ranges=[[4, 8], [8, 10]]),
                       dict(previous_inline_ranges=[[11, 13]]),
                       dict(inline_offsets=[[2, 4], [13, 15]]),
                       dict(previous_standalone_ranges=[[1, 5], [4, 6]])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(transfer, [dict(row, **change)])
        with self.assertRaises(ValueError):
            check(dict(transfer, net_compiler_bytes=6), [row])

    def test_consolidation_tracks_recovered_inline_bytes_independently(self):
        check = restoration_coverage.check_standalone_inline
        totals = dict(previous_standalone_bytes=2, previous_inline_transferred=3, net_compiler_bytes=4)
        row = dict(bytes=16, previous_standalone_ranges=[[1, 3]], previous_inline_ranges=[[8, 14]],
                   transferred_ranges=[[8, 10], [12, 13]], standalone_to_inline_ranges=[[2, 3]],
                   inline_offsets=[[2, 3], [10, 12], [13, 14]], inline_bytes=4)
        check(totals, [row])
        for ranges in ([[1, 3], [12, 13]], [[7, 9], [12, 13]], [[8, 10], [13, 14]], []):
            with self.subTest(ranges=ranges), self.assertRaises(ValueError):
                check(totals, [dict(row, transferred_ranges=ranges)])
        with self.assertRaises(ValueError):
            check(dict(totals, previous_inline_transferred=2), [row])

    def test_retired_source_requires_all_slices_in_one_whole_measured_owner(self):
        verify = restoration_coverage.check_retired_transfer
        source = 'previous.c'
        transfer = dict(source_sha256='old', transfers=[dict(symbol='a'), dict(symbol='b')])
        owner = dict(retired_sources={source: 'old'}, compiler_slice=[0, 12],
                     compiler_public_bytes=12, bytes=12)
        verify(source, transfer, {'a': owner, 'b': owner})
        for owners in ({}, {'a': owner}, {'a': owner, 'b': owner.copy()}):
            with self.assertRaises(ValueError):
                verify(source, transfer, owners)
        for change in (dict(retired_sources={}), dict(retired_sources={source: 'wrong'}),
                       dict(compiler_slice=[2, 12]), dict(compiler_public_bytes=13)):
            with self.assertRaises(ValueError):
                verify(source, transfer, dict.fromkeys(('a', 'b'), dict(owner, **change)))

    def test_consolidation_preserves_one_whole_compiler_public(self):
        public = dict(symbol='a_', raw_offset=10, offset=0, bytes=18)
        prior = dict(target_sha256=TARGET_SHA256, object='old.obj', source_sha256='abc',
                     bytes=18, inline_bytes=0, publics=[public])
        row = dict(symbol='new_a_', raw_offset=10, bytes=18, inline_bytes=0,
                   consolidates=dict(source='old.c', object='old.obj', source_sha256='abc', symbol='a_'))
        check = restoration_coverage.check_consolidated_public
        check([prior, dict(kind='header_revision')], row)
        for change in (dict(raw_offset=11), dict(bytes=17), dict(inline_bytes=1)):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'Consolidated'):
                check([prior], {**row, **change})
        for change in (dict(object='other.obj'), dict(source_sha256='def'), dict(inline_bytes=1),
                       dict(publics=[public, public]), dict(publics=[dict(public, offset=1)])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'Consolidated'):
                check([{**prior, **change}], row)
        with self.assertRaisesRegex(ValueError, 'Consolidated'):
            check([], row)

    def test_consolidation_accounts_for_each_inline_site(self):
        inline = dict(inline_bytes=5, inline_offsets=[[0, 3], [9, 11]])
        public = dict(symbol='text_', raw_offset=200, offset=0, bytes=15, **inline)
        prior = dict(target_sha256=TARGET_SHA256, object='old.obj', source_sha256='abc',
                     bytes=15, publics=[public], **inline)
        row = dict(symbol='text_', raw_offset=200, bytes=15, inline_bytes=2,
                   inline_offsets=[[9, 11]], transferred_ranges=[[0, 3]],
                   consolidates=dict(source='old.c', object='old.obj', source_sha256='abc', symbol='text_'))
        check = restoration_coverage.check_consolidated_public
        check([prior], row)
        for change in (dict(inline_offsets=[[8, 10]]), dict(inline_offsets=[[14, 16]]),
                       dict(transferred_ranges=[[0, 2]]), dict(transferred_ranges=[[0, 3], [9, 10]]),
                       dict(transferred_ranges=[[0, 2], [1, 3]])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'Consolidated'):
                check([prior], {**row, **change})
        with self.assertRaisesRegex(ValueError, 'Consolidated'):
            check([dict(prior, inline_offsets=[[1, 4], [9, 11]])], row)

    def test_complete_audit_has_no_uncertainty_bound(self):
        complete = attribution_text(386046, 28593, 18503, 0)
        self.assertIn('accounts for every CODE byte', complete)
        self.assertNotIn('upper bound', complete)
        self.assertIn('upper bound', attribution_text(386046, 28593, 18503, 1))

    def test_readme_includes_library_code_only_once(self):
        with patch.dict(restoration_coverage.AUDIT, preserved_assembly=17000), \
             patch.object(restoration_coverage, 'INLINE_BYTES', 2000), \
             patch.object(restoration_coverage, 'UNATTRIBUTED_BYTES', 400), \
             patch.object(restoration_coverage, 'COMPILER_TABLE_BYTES', 1000):
            text = restoration_coverage.readme_attribution_text(
                20000, [('First', 200), ('Second', 800)], 500, 2200, (14000, 1300))
        self.assertIn('391,239 instruction bytes', text)
        self.assertIn(f'| Restored C | **{100*391239/414639:.3f}%** |', text)
        self.assertIn('excludes precompiled libraries', text)
        self.assertIn('19,000 standalone', text)
        self.assertIn('(21,000 bytes)', text)
        self.assertIn('| Precompiled libraries | **0.241%** |', text)
        self.assertIn('Precompiled libraries supply **1,000 CODE bytes**', text)
        self.assertIn('2,000 inline', text)
        self.assertIn('First (200), Second (800)', text)
        self.assertIn('500 bytes of font data outside CODE', text)
        self.assertIn('14,000 and 1,300 bytes', text)
        self.assertIn('match 2,200 CODE bytes', text)
        self.assertIn('source supplies the other 1,200 bytes', text)
        with self.assertRaisesRegex(ValueError, 'complete library'):
            restoration_coverage.readme_attribution_text(20000, [('First', 200)], 500, 199, (0, 0))

    def test_source_profiles_keep_all_matching_members_out_of_the_dependency_row(self):
        with patch.dict(restoration_coverage.AUDIT, preserved_assembly=17000):
            text = restoration_coverage.readme_attribution_text(20000, [], 123, 18000, (1, 2))
        self.assertIn('| Precompiled libraries | **0.000%** |', text)
        self.assertIn('Both profiles build every matched byte from source.', text)
        self.assertIn('match 18,000 CODE bytes', text)
        self.assertNotIn('0 library bytes', text)
        self.assertNotIn('selected members come from', text)

    def test_optional_profile_includes_fallbacks_and_measured_inline_change(self):
        class Module:
            regions = (0, 1, 2)

        with patch.dict(restoration_coverage.AUDIT, preserved_assembly=17000, watcom100a_inline_delta=150), \
             patch.object(restoration_coverage, 'WATCOM100A_MODULES', (Module(), Module())), \
             patch.object(restoration_coverage, 'INLINE_BYTES', 2000):
            text = restoration_coverage.readme_attribution_text(
                20000, [('Library', 400)], 0, 400, (0, 0))
        self.assertIn('Default (10.5)', text)
        self.assertIn('Mixed (10.5 + 10.0a)', text)
        self.assertIn('400 library bytes', text)
        self.assertIn('150 more inline assembly bytes', text)
        self.assertIn('6 functions in 2 complete units', text)
        self.assertIn('22,150 assembly bytes (5.342%)', text)
        self.assertIn('20,000 standalone', text)
        self.assertIn('2,150 inline', text)
        self.assertIn('0 CODE bytes (0%)', text)

    def test_checkpoint_rejects_stale_assembly_counts_for_either_build(self):
        import checkpoint_report

        with patch.dict(restoration_coverage.AUDIT, standalone_assembly=100,
                        inline_assembly=45, watcom100a_inline_delta=-2), \
             patch.object(checkpoint_report, 'default_library_counts', return_value=([('Library', 7)], 7)):
            for historical, counts in [(False, (93, 45, 138, 7)), (True, (100, 43, 143, 0))]:
                keys = ('standalone', 'inline', 'combined', 'precompiled', 'tables', 'compiler')
                tables = restoration_coverage.COMPILER_TABLE_BYTES
                compiler = 414639 - counts[2] - counts[3] - tables
                profile = {key: dict(bytes=n) for key, n in zip(keys, (*counts, tables, compiler))}
                checkpoint_report.check_profile(profile, historical)
                for key in keys:
                    with self.subTest(historical=historical, category=key), self.assertRaisesRegex(
                            ValueError, 'historical' if historical else 'bundled'):
                        checkpoint_report.check_profile(dict(profile, **{key: dict(bytes=99)}), historical)

    def test_initialized_counts_reject_nonpositive_or_fractional_spans(self):
        for size in (0, -1, 0.5, True):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, 'span size'):
                restoration_coverage.initialized_bytes(dict(
                    initialized_data_bytes=size, spans=[dict(object='a.obj', bytes=size)]))

    def test_markdown_progress_separates_kept_source_and_current_dependencies(self):
        audit = dict(code_bytes=500000, compiler_instructions=375000,
                     compiler_tables_and_alignment=10000, inline_assembly=87000,
                     standalone_assembly=28000, unattributed=0, preserved_assembly=79000)
        chart = progress_table(audit, [('A', 5000), ('B', 2000)])
        header, rule, *rows = chart.splitlines()
        self.assertEqual(header, '| Measure | Share of CODE | Progress |')
        self.assertEqual(rule, '| --- | ---: | --- |')
        labels = []
        for row in rows:
            name, pct, bar = row.strip('| ').split(' | ')
            labels.append((name, pct))
            self.assertRegex(bar, r'^`[█▏▎▍▌▋▊▉░]{24}`$')
        self.assertEqual(labels, [
            ('Restored C', '**75.000%**'), ('ASM to reconstruct', '**5.800%**'),
            ('ASM to keep', '**15.800%**'), ('WMAKE / WLINK', f'**{scope_bytes()[1] / 5000:.3f}%**'),
            ('Precompiled libraries', '**1.400%**')])
        self.assertIn('`' + '█' * 18 + '░' * 6 + '`', rows[0])
        for bad in (dict(unattributed=1), dict(preserved_assembly=-1),
                    dict(preserved_assembly=108001), dict(preserved_assembly=True)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                progress_table(dict(audit, **bad), [('A', 7000)])
        with self.assertRaises(ValueError):
            progress_table(audit, [('Oversized', 28001)])
        # Unmeasured code can never be credited to assembly.
        partial = dict(audit, compiler_instructions=374000, unattributed=1000)
        self.assertEqual(progress_table(partial, [('A', 7000)]).splitlines()[3:], rows[1:])

    def test_progress_fifth_row_tracks_selected_code_and_can_reach_zero(self):
        audit = dict(code_bytes=500000, compiler_instructions=460000,
                     compiler_tables_and_alignment=5000, inline_assembly=10000,
                     standalone_assembly=25000, unattributed=0, preserved_assembly=15000)
        with_library = progress_table(audit, [('Archive', 2500)]).splitlines()[2:]
        without = progress_table(audit, []).splitlines()[2:]
        self.assertEqual(with_library[-1].split('|')[2].strip(), '**0.500%**')
        self.assertEqual(without[-1], '| Precompiled libraries | **0.000%** | `' + chr(0x2591) * 24 + '` |')
        self.assertIn('**3.500%**', with_library[1])
        self.assertIn('**4.000%**', without[1])
        for i in (0, 2, 3):
            self.assertEqual(with_library[i], without[i])

    def test_assembly_plan_requires_original_evidence_and_excludes_default_libraries(self):
        kept = dict(region='CODE', implementation='inline assembly', bytes=7, historical_assembly=True)
        rows = [kept, dict(kept, implementation='standalone assembly', bytes=11),
                dict(kept, implementation='assembly table or alignment', bytes=2),
                dict(kept, library_role='default', implementation='standalone assembly'),
                dict(kept, region='DATA'), dict(kept, implementation='compiler instructions'),
                dict(kept, historical_assembly=False), dict(kept, implementation='compiler table or alignment'),
                dict(region='CODE', implementation='standalone assembly', bytes=23, library_role='alternative')]
        self.assertEqual(assembly_plan(rows), dict(keep=20, reconstruct=30))

    def test_standalone_baseline_survives_a_later_inline_reduction(self):
        previous = dict(source_sha256=sha256(b'original').hexdigest(),
                        target_sha256='target', marker_object_sha256='probe',
                        symbol='example_', raw_offset=300, bytes=5, inline_bytes=3,
                        inline_offsets=[[1, 4]])
        public = dict(symbol='example_', raw_offset=300, bytes=5, offset=14,
                      previous_inline=3, inline_offsets=[[1, 2]])
        first = dict(before_source_sha256=previous['source_sha256'], target_sha256='target',
                     baseline_marker_sha256='probe', transferred_ranges=[[16, 18]],
                     publics=[public])
        check = restoration_coverage.check_standalone_revision
        check(previous, b'original', [])
        check(previous, b'revised', [first])
        split = dict(target_sha256='target', source_sha256=previous['source_sha256'],
                     objects={'a.obj': dict(marker_object_sha256='probe'),
                              'b.obj': dict(marker_object_sha256='other')},
                     transfers=[dict(previous, object='a.obj')])
        check(split, b'revised', [dict(first, object='a.obj')])
        for name, marker in (('b.obj', 'probe'), ('b.obj', 'other'), ('unknown.obj', 'probe')):
            with self.subTest(name=name, marker=marker), self.assertRaises(ValueError):
                check(split, b'revised', [dict(first, object=name, baseline_marker_sha256=marker)])
        with self.assertRaises(ValueError):
            check(previous, b'revised', [])
        for bad in (dict(before_source_sha256='wrong'), dict(target_sha256='wrong'),
                    dict(baseline_marker_sha256='wrong'), dict(transferred_ranges=[[17, 19]]),
                    dict(publics=[dict(public, raw_offset=301)]),
                    dict(publics=[dict(public, inline_offsets=[[2, 3]])])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check(previous, b'revised', [dict(first, **bad)])

    def test_standalone_transfer_checks_shared_header(self):
        original = Path.read_bytes
        for name in ('src/fate/boardini.h', 'src/runtime/emuframe.h', 'src/runtime/emutbl.h',
                     'src/engine/vgaport.h', 'src/engine/wallfront.c'):
            header = restoration_coverage.ROOT / name

            def modified(path):
                return original(path) + (b' ' if path == header else b'')

            with self.subTest(header=name), patch.object(Path, 'read_bytes', modified):
                with self.assertRaisesRegex(ValueError, 'Invalid standalone transfer evidence'):
                    restoration_coverage.read_attribution_audit()

    def test_whole_replacement_protects_retired_slice(self):
        previous = {'part': dict(raw_offset=5, bytes=4, inline_offsets=[[0, 1]])}
        owner = dict(raw_offset=1, bytes=12, inline_offsets=[[2, 5], [8, 9]])
        check = restoration_coverage.check_absorbed_slices
        check(previous, {'part': owner})
        check(previous, {'part': dict(owner, inline_offsets=[])})
        for bad in ({}, {'other': owner}, {'part': dict(owner, bytes=7)},
                    {'part': dict(owner, raw_offset=6)}, {'part': dict(owner, inline_offsets=[[5, 6]])}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check(previous, bad)

    def test_shared_header_revision_preserves_previous_objects_and_source(self):
        prior = dict(source_headers={'a.h': 'old'}, source_sha256='source', object='unit.obj',
                     marker_object_sha256='m', ordinary_object_sha256='o')
        update = dict(before_source_headers={'a.h': 'old'}, source_headers={'a.h': 'new'},
                      source_sha256='source', before_source_sha256='source', object='unit.obj',
                      target_sha256=restoration_coverage.TARGET_SHA256, measured_publics=1,
                      measured_bytes=6, marker_comparison='identical', ordinary_comparison='dependency-times',
                      baseline_marker_sha256='m', baseline_ordinary_sha256='o')
        restoration_coverage.check_header_revision(prior, update)
        for change in (dict(source_headers={'other.h': 'new'}), dict(source_headers={'a.h': 'old'}),
                       dict(before_source_headers={}), dict(source_sha256='stale'), dict(object='other.obj'),
                       dict(baseline_marker_sha256='changed'), dict(baseline_ordinary_sha256='changed'),
                       dict(marker_comparison='different'), dict(measured_bytes=0), dict(transferred=[0, 4])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                restoration_coverage.check_header_revision(prior, {**update, **change})

    def test_renderer_revision_retains_header_chain_and_both_object_contents(self):
        read = lambda name: json.loads((restoration_coverage.ROOT / 'tools/data' / name).read_bytes())
        prior = read('watcom-page-ports-transfer.json')
        update = read('watcom-render-pgshow-revision.json')
        restoration_coverage.check_source_revision(prior, update)
        for change in (dict(before_source_sha256='x'), dict(source_headers={}),
                       dict(source_sha256=prior['source_sha256']), dict(transferred_ranges=[[0, 1]]),
                       dict(ordinary_content_sha256='x'), dict(baseline_marker_content_sha256='x'),
                       dict(prior_marker_sha256='x'), dict(measured_publics=0)):
            with self.assertRaisesRegex(ValueError, 'source revision'):
                restoration_coverage.check_source_revision(prior, {**update, **change})

    def test_standalone_revision_includes_all_passes_and_marker_content(self):
        root = restoration_coverage.ROOT / 'tools/data'
        prior = json.loads((root / 'watcom-world-sprite-transfer.json').read_bytes())
        update = json.loads((root / 'watcom-render-sprite-inputs.json').read_bytes())
        source = 'src/engine/world_sprite.c'
        result = restoration_coverage.revised_inputs(source, prior, update)
        self.assertEqual(result['transfers'], prior['transfers'])
        self.assertEqual(result['source_sha256'], update['inputs'][source])
        for change in (dict(objects=update['objects'][1:]), dict(inputs={}), dict(before_inputs={}),
                       dict(ordinary_content_sha256='x'), dict(marker_content_sha256='x'),
                       dict(measured_bytes=0), dict(inputs=update['before_inputs'])):
            with self.assertRaisesRegex(ValueError, 'standalone input revision'):
                restoration_coverage.revised_inputs(source, prior, {**update, **change})

    def test_inline_transfer_checks_shared_header(self):
        original = Path.read_bytes
        # The video unit now checks vgaport.h during standalone transfers.
        # viewfill.h still reaches the independent inline evidence check.
        header = restoration_coverage.ROOT / 'src/engine/viewfill.h'

        def modified(path):
            return original(path) + (b' ' if path == header else b'')

        with patch.object(Path, 'read_bytes', modified):
            with self.assertRaisesRegex(ValueError, 'Additional transfer header digest differs'):
                restoration_coverage.read_attribution_audit()

    def test_trial_coverage_counts_shared_modules_once(self):
        compiled, linked = scope_bytes()
        other_links = 1226 + 6596 + 1936 + 4303 + 10408 + 32303 + 18114 - 823
        other_links += 3270 + 387 + 109 + 243 + 148 + 181
        collision = 10309 + 520 + 167 + 189 + 823 + 6413 + 65 + 225 + 235 + 184 + 236
        geometry = 1192 + 170 + 425 + 3752
        renderer = 49719 + (0x44220 - 0x43a1d) + 32 - 225 - 1192 - 336 - 999 + 3463
        renderer += 281 + 1679 + 519 + 462 + 490 + 478 + 123 + 403 + 150
        renderer += 401 + 378 + 211 + 238 + 144 + 98 + 213 + 337 + 442 + 160 + 123
        renderer += 883 + 866 + 145 + 208 + 253 + 631 + (0x5d656 - 0x5c7a1)
        drawing = 8116 + 639 + 5380
        startup = 0x111a1 - 0x10010  # ksqrt follows these objects and is already in the baseline.
        frontend = 0x3803e - 0x344e4 - (200 + 129) - (191 + 1605) - 181
        menus = (0x38a16 - 0x3803e) + (0x3b609 - 0x390bc)  # Exclude the private renderer scope.
        multiplayer = (0x136af - 0x134c2) + (0x2e133 - 0x2d1bd) + (0x344e4 - 0x31ec4)
        network = 0x43a1d - 0x40bb4 + (0x44796 - 0x4478c)
        updates = (0x2b3ed - 0x2944b) + (0x2f46b - 0x2f035)
        slots = (0x31ec4 - 0x2f46b) + (0x2e350 - 0x2e133) + (0x4caaa - 0x4ca6e)
        hmi = 1858 + 195 + 2415 + 650 + 1646 + 1806 + 722 + 276 + 175 + 3193 + 84 + 1168
        playback = (0x2eeae - 0x2e350) + (0x60304 - 0x602ca)
        scripts = (0x1e91a - 0x1e41d) + 2 + (0x26a2a - 0x26749) + (0x27a8c - 0x276e5) + 308
        scripts += (0x134c2 - 0x13115) + (0x13860 - 0x136af) + (0x14897 - 0x13d9f)
        streams = (0x60b2b - 0x6040b) + (0x61768 - 0x6126d) + 5 + 465 + 14 + 52 + 29 + 61
        streams += (0x64cfb - 0x6467b) + (0x657ed - 0x656f3) + 9 + 12 + 17 + 29 + 124 + 31
        streams += (0x6316b - 0x63072) + 990 + 49 + 19 + (0x62e83 - 0x62de0)
        strings = 31 + 25 + (0x62dce - 0x62c68) + (0x63072 - 0x62efc)
        strings += 37 + (0x632e8 - 0x63272) + 62 + (0x67571 - 0x67491) + 26
        emulator = (0x6ad8d - 0x67a44) + (0x6032c - 0x60322)
        emulator += (0x60321 - 0x60304) + (0x645f7 - 0x6439c)
        runtime = (0x603dc - 0x603a8) + (0x60409 - 0x603de) + (0x63201 - 0x6316b)
        runtime += (0x67491 - 0x6747f) + (0x6e6b9 - 0x6e697)
        runtime += (0x635bb - 0x63415) + (0x6467b - 0x645f7) + (0x6e78d - 0x6e6b9)
        runtime += (0x67058 - 0x67010) + (0x6adb5 - 0x6ad8e)
        runtime += (0x656f0 - 0x65151) + (0x6b0ea - 0x6af69)
        self.assertEqual(linked, runtime + emulator + strings + streams + scripts + playback + other_links +
                         collision - 823 +
                         13259 + 1886 + geometry + renderer +
                         startup + frontend + menus + network + 5055 + drawing + updates + slots + hmi + multiplayer)
        self.assertEqual(compiled, linked)
        details = trial_details(414639)
        self.assertIn(f'{linked:,} of those bytes', details)
        self.assertIn(f'{compiled:,} distinct CODE bytes', details)
        self.assertIn('79.476%).\nWLINK placed', details)
        self.assertIn('79.476% of demo CODE', details)
        self.assertIn('| Map editor | WLINK | 6,596 | 124 |', details)
        self.assertIn('| Board actors, sequences and crushers | WLINK | 54,755 | 4,719 |', details)
        self.assertIn('| Movement and collision queries | WLINK | 18,543 | 324 |', details)
        self.assertIn('| Menus, configuration and game loop | WLINK | 12,069 | 734 |', details)
        self.assertIn('| Board paths and actor routing | WLINK | 15,145 | 1,015 |', details)
        self.assertIn('| Wall and slope geometry | WLINK | 5,539 | 242 |', details)
        self.assertIn('| Board updates, hit dispatch and input | WLINK | 9,176 | 633 |', details)
        self.assertIn('| Slot transfers and board entry | WLINK | 11,382 | 538 |', details)
        self.assertIn('| HMI drivers, timers and sampled audio | WLINK | 14,188 | 476 |', details)
        self.assertIn('| Playback, spawn, teleport, ripples and RNG | WLINK | 2,968 | 137 |', details)
        self.assertIn('| Level scripts and gameplay | WLINK | 7,441 | 532 |', details)
        self.assertIn('| Stream and DOS file services | WLINK | 7,331 | 54 |', details)
        self.assertIn('| String and memory functions | WLINK | 1,255 | 10 |', details)
        self.assertIn('| x87 emulator, startup and hooks | WLINK | 13,771 | 443 |', details)
        self.assertIn('| DOS vectors and stream formatting | WLINK | 297 | 4 |', details)
        self.assertIn('| Arguments, environment and x87 detection | WLINK | 766 | 32 |', details)
        self.assertIn('| Stack checks and x87 setup | WLINK | 111 | 4 |', details)
        self.assertIn('| Near-heap growth and program break | WLINK | 1,824 | 45 |', details)
        self.assertIn('| Multiplayer gameplay and input | WLINK | 14,211 | 836 |', details)
        self.assertIn('18,402 of 22,549 unique LE relocation', details)
        self.assertIn('sites in demo CODE (81.609%)', details)
        self.assertIn('| Cache, networking and DPMI | WLINK | 11,891 | 709 |', details)
        self.assertIn('| Presentation, sound and settings | WLINK | 12,888 | 576 |', details)
        self.assertIn('| Startup and gameplay | WLINK | 4,497 | 274 |', details)
        self.assertIn('| VESA, room and sprite renderer | WLINK | 66,654 | 3,894 |', details)
        self.assertIn('| Rotated sprites and overhead map | WLINK | 14,135 | 612 |', details)
        self.assertIn('| TASM rasterizer | WLINK | 5,055 | 367 |', details)
        self.assertNotIn('| Color lookup | WLIB |', details)

    def test_selected_library_bytes_never_count_as_restored_c(self):
        counts = dict(standalone=80, inline=20, combined=100, precompiled=35)
        with patch.object(restoration_coverage, 'COMPILER_TABLE_BYTES', 15):
            self.assertEqual(restoration_coverage.restored_c_bytes(1000, counts, 10), 840)
            with self.assertRaises(ValueError):
                restoration_coverage.restored_c_bytes(159, counts, 10)

    def test_library_selection_cannot_overlap_a_compiled_instruction_or_table(self):
        rows = [dict(address=0, size=20, slices=[[2, 5], [8, 4]])]
        assembly = [dict(raw_offset='0x25600', bytes=20)]

        def span(start, size):
            return dict(raw_offset=hex(0x25600 + start), bytes=size)

        # C can supply the rest of a matching library member, up to either boundary.
        neighbors = [span(0, 2), span(7, 1), span(12, 8)]
        self.assertEqual(library_code_bytes(rows, assembly, neighbors), 9)
        for start, size in [(0, 3), (2, 5), (6, 2), (7, 2), (11, 1), (0, 20)]:
            with self.subTest(start=start, size=size), self.assertRaisesRegex(ValueError, 'overlaps a C object'):
                library_code_bytes(rows, assembly, [span(start, size)])

    def test_library_selections_require_disjoint_assembly_ownership(self):
        assembly = [dict(raw_offset='0x25600', bytes=8), dict(raw_offset='0x25608', bytes=8)]
        rows = [dict(address=0, size=16, slices=[[2, 5], [8, 4]])]
        self.assertEqual(library_code_bytes(rows, assembly), 9)
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            library_code_bytes(rows + rows, assembly)
        with self.assertRaisesRegex(ValueError, 'lacks assembly'):
            library_code_bytes([dict(address=0, size=17)], assembly)
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        for name, values in (
                ('matching-routines', dict(routines=1234, unique_code_bytes=100000)),
                ('matching-assembly', dict(unique_code_bytes=314639)),
                ('matching-initialized', dict(initialized_data_bytes=2345, spans=[
                    dict(object='strings.obj', bytes=2000), dict(binary='startup.bin', bytes=345)])),
                ('matching-graphics-font-dependency', dict(dependency_data_bytes=6789))):
            self.write(name, **values)

    def write(self, name, **values):
        (self.directory / (name + '.json')).write_text(
            json.dumps(dict(target_sha256=TARGET_SHA256, **values)), encoding='utf-8')

    def test_text_evidence_survives_git_line_endings(self):
        lf = b'first\nsecond\n'
        crlf = lf.replace(b'\n', b'\r\n')
        for original in (lf, crlf):
            digest = sha256(original).hexdigest()
            self.assertTrue(text_sha_matches(lf, digest))
            self.assertTrue(text_sha_matches(crlf, digest))
            self.assertFalse(text_sha_matches(b'first\nchanged\n', digest))

    def test_real_audit_accepts_git_checkout_line_endings(self):
        read_bytes = Path.read_bytes
        for ending in (b'\n', b'\r\n'):
            def checkout_bytes(path):
                data = read_bytes(path).replace(b'\r\n', b'\n')
                return data.replace(b'\n', ending)
            with self.subTest(ending=ending), patch.object(Path, 'read_bytes', checkout_bytes):
                self.assertEqual(restoration_coverage.read_attribution_audit()['code_bytes'], 414639)

    def test_renders_independent_inventories_and_mixed_code_caveat(self):
        text = coverage_text(self.directory, libraries=[])
        for expected in ('1,234 routines', '100,000 bytes', '24.12%', '314,639 bytes',
                         '75.883%', '2,345 stored bytes', '6,789 stored bytes',
                         'C objects supply 2,000 bytes', 'assembled blocks supply 345 bytes',
                         'mixed C/inline-assembly'):
            self.assertIn(expected, text)
        self.assertTrue(text.startswith(START))
        self.assertTrue(text.endswith(END))
        split = coverage_text(self.directory, libraries=[('Runtime', 1000)])
        self.assertIn('313,639 bytes', split)
        self.assertEqual(text.splitlines()[1], split.splitlines()[1])
        self.assertIn('Restored C', split.splitlines()[1])
        self.assertIn('1,000 bytes (0.241% of CODE)', split)

    def test_source_data_has_one_owner_and_reconciles(self):
        for span in (dict(bytes=4), dict(binary='a.bin', object='b.obj', bytes=4),
                     dict(object='b.obj', bytes=3)):
            with self.subTest(span=span), self.assertRaisesRegex(ValueError, 'DATA'):
                self.write('matching-initialized', initialized_data_bytes=4, spans=[span])
                coverage_text(self.directory, libraries=[])

    def test_wrong_target_in_any_inventory_is_rejected(self):
        for path in sorted(self.directory.glob('*.json')):
            with self.subTest(inventory=path.stem):
                original = path.read_text()
                payload = json.loads(original)
                payload['target_sha256'] = 'unverified'
                path.write_text(json.dumps(payload))
                with self.assertRaisesRegex(ValueError, 'Coverage target differs'):
                    coverage_text(self.directory)
                path.write_text(original)

    def test_missing_code_bytes_cannot_disappear_from_the_denominator(self):
        self.write('matching-assembly', unique_code_bytes=314638)
        with self.assertRaisesRegex(ValueError, 'CODE coverage total differs'):
            coverage_text(self.directory)

    def test_replacement_preserves_handwritten_sections_and_is_idempotent(self):
        text = 'Introduction\n' + START + '\nold\n' + END + '\nNotes\n'
        generated = coverage_text(self.directory, libraries=[])
        result = update_document(text, generated)
        self.assertEqual(result, 'Introduction\n' + generated + '\nNotes\n')
        self.assertEqual(update_document(result, generated), result)

    def test_missing_duplicate_or_reversed_markers_are_rejected(self):
        for text in ('no block', START, END, START + START + END,
                     START + END + END, END + START):
            with self.subTest(text=text), self.assertRaises(ValueError):
                update_document(text, 'replacement')

    @patch.object(restoration_coverage, 'COMPILER_TABLE_BYTES', 2607)
    def test_attribution_balances_and_replaces_only_its_block(self):
        block = attribution_text(353234, 61405, inline=18907, unknown=1388, libraries=[])
        self.assertIn('| 330,332 | 79.667% |', block)
        self.assertIn('| Compiler tables and alignment | 2,607 | 0.629% |', block)
        self.assertIn('80,312 bytes (19.369% of CODE)', block)
        adjusted = attribution_text(353234, 61405, inline=18907, unknown=1388, libraries=[('Runtime', 1000)])
        self.assertIn('79,312 bytes (19.128% of CODE)', adjusted)
        self.assertIn('| Precompiled libraries | 1,000 | 0.241% |', adjusted)
        self.assertIn('19.463% of CODE.', adjusted)
        self.assertIn('19.704% of CODE.', block)
        original = 'before\n' + ATTR_START + '\nstale\n' + ATTR_END + '\nafter'
        self.assertEqual(update_attribution(original, block), 'before\n' + block + '\nafter')
        with self.assertRaisesRegex(ValueError, 'Invalid CODE attribution'):
            attribution_text(353193, 61445)
        with self.assertRaisesRegex(ValueError, 'Expected one attribution block'):
            update_attribution(original + ATTR_START, block)


if __name__ == '__main__':
    unittest.main()
