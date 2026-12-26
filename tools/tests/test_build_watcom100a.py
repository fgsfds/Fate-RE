"""Focused checks for optional 10.0a builds. No external kit is needed."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build_object_images as images
import build_watcom100a as alt
from component_inventory import historical_ranges, replace_owners


class HistoricalModules(unittest.TestCase):
    def test_old_code_files_are_not_opened(self):
        groups = {'matching-routines': [dict(object='old.obj', raw_offset='0x3748e')],
                  'matching-assembly': [dict(binary='old.bin', raw_offset='0x3745e')]}
        with TemporaryDirectory() as tmp, patch.object(images, 'read_inventory', groups.__getitem__), \
                patch.object(images, 'switch_groups', return_value={}):
            excluded = {0x3745e, 0x3748e}
            self.assertEqual(list(images.code_images(Path(tmp), Path(tmp), exclude_offsets=excluded)), [])
            with self.assertRaises(FileNotFoundError):
                list(images.code_images(Path(tmp), Path(tmp), exclude_offsets={0x3745e}))
        for start in (4, 6):
            with self.assertRaisesRegex(ValueError, 'Gap or overlap'):
                images.place([(0, b'first'), (start, b'other')], 0, 10)

        # The same object still has to supply another routine outside the replacement.
        groups['matching-routines'].append(dict(object='old.obj', raw_offset='0x40000'))
        with TemporaryDirectory() as tmp, patch.object(images, 'read_inventory', groups.__getitem__), \
                patch.object(images, 'switch_groups', return_value={}):
            with self.assertRaises(FileNotFoundError):
                list(images.code_images(Path(tmp), Path(tmp), exclude_offsets=excluded))

    def test_whole_routine_must_be_a_partition_of_previous_inputs(self):
        for ranges in ([(0x3745d, 311)], [(0x3745e, 311)], [(0x3745e, 309)],
                       [(0x3745e, 48), (0x3748d, 263)]):
            with patch.object(alt, 'bundled_owners', return_value=[(p, n, 'old.obj') for p, n in ranges]):
                with self.assertRaisesRegex(ValueError, 'Incomplete'):
                    replace(alt.MODULES[0]).prior

    def test_patrol_fixtures_watch_exactly_the_replaced_objects(self):
        from restoration_registry import fixtures
        watch = next(f.objects for f in fixtures() if f.script == 'check_actor_patrol')
        old = {Path(n).stem for m in alt.MODULES if m.fixture == 'check_actor_patrol'
               for n in m.replaces if n.endswith('.obj')}
        self.assertEqual(watch, old)
        self.assertEqual(len({m.name for m in alt.MODULES}), len(alt.MODULES))
        for module in alt.MODULES:
            if module.fixture == 'check_actor_patrol':
                self.assertTrue(all(name.endswith('.obj') for name in module.replaces))
                self.assertEqual(len(module.prior), {3: 27, 4: 38, 5: 37, 6: 27}[int(module.unit.name[-1])])

    def test_input_module_covers_all_eight_compiler_contexts(self):
        from restoration_registry import fixtures
        module = alt.input_collection()
        old = set(module.replaces)
        self.assertEqual(old, {'inpsel.obj', 'inpcurs.obj', 'inpacts.obj', 'inpfifo.obj',
                               'inpclamp.obj', 'inmap.obj', 'inlatch.obj', 'inmotion.obj'})
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in old if n.endswith('.obj')})
        self.assertEqual((module.raw - 0x25600, module.instructions, module.prefix), (0x2d51a, 3097, 0))
        self.assertEqual(len(set(module.data)), len(module.data))

    def test_ega_text_keeps_the_external_wall_return(self):
        from restoration_registry import fixtures
        module = alt.ega_text()
        self.assertIn(module, alt.MODULES)
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x7b42c, 690, 0))
        self.assertEqual(module.regions, ((0, 690, 'draw_ega_text_'),))
        self.assertEqual(module.replaces, ('walltext.obj',))
        self.assertEqual(module.data, ('_smalltextfont', '_textfont', '_pow2char'))
        self.assertEqual(module.calls, ('finish_ega_text_',))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertIn('egatext', watch)

    def test_whole_packet_reader(self):
        from restoration_registry import fixtures
        module = alt.packet_reader()
        self.assertIn(module, alt.MODULES)
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x57a07, 916, 0))
        self.assertEqual(module.regions, ((0, 916, 'receive_packets_'),))
        self.assertEqual(module.replaces, ('recvpkt.obj',))
        self.assertEqual(module.prior, {module.raw: 'recvpkt.obj'})
        self.assertEqual(module.headers, ('syncin.h',))
        self.assertEqual(module.unit, alt.Unit('fate/receive_packets', 'rx100'))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces})
        self.assertEqual((len(module.data), len(set(module.data))), (20, 20))
        self.assertEqual(module.calls, ('getpacket_', 'snapshot_input_', 'sendpacket_', 'rand_'))

    def test_page_presentation_tracks_switch_and_shared_compilations(self):
        from restoration_registry import fixtures
        module = alt.page_presentation()
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x70a7e, 1655, 24))
        old = set(module.replaces)
        self.assertFalse(any(n.endswith('.bin') for n in old))
        self.assertTrue({'pgshow.obj', 'pgcheck.obj', 'pgindex.obj'} <= old)
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in old if n.endswith('.obj')})
        self.assertIn('wat100a/pgmark.obj', alt.artifacts())
        self.assertEqual(len(alt.artifacts()), len(set(alt.artifacts())))

    def test_hitscan_covers_its_old_sources_and_measures_inline_helpers(self):
        from restoration_registry import fixtures
        module = alt.hitscan()
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x76515, 6413, 0))
        self.assertIn('wat100a/hitmark.obj', alt.artifacts())
        self.assertFalse(any(n.endswith('.bin') for n in module.replaces))
        self.assertTrue({'hittrace.obj', 'hitmasks.obj', 'hitedge.obj'} <= set(module.replaces))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})
        self.assertIn('ntagsprt', watch)
        self.assertIn(module.raw, module.prior)

    def test_queries_share_one_return_and_both_intersection_providers(self):
        from verify_c_leaf import FUNCTION_ADDRESSES
        module = alt.hitscan()
        self.assertIn(module, alt.MODULES)
        self.assertEqual(module.regions, ((0, 4268, 'hitscan_'), (4268, 5896, 'neartag_'),
                                          (5896, 6167, 'lintersect_'), (6167, 6413, 'rintersect_')))
        for start, _, symbol in module.regions:
            self.assertEqual(module.raw + start, FUNCTION_ADDRESSES[symbol] + 0x25600)
            self.assertEqual(module.prior[module.raw + start], 'hitmasks.obj')
        self.assertEqual(module.end, 0x77e22)
        self.assertEqual(module.calls, ('inside_', 'getzsofslope_'))
        self.assertEqual(module.headers, ('bgeom.h', 'bsprite.h'))
        self.assertNotIn('wat100a/ntagmark.obj', alt.artifacts())

    def test_wall_columns_replace_only_the_two_complete_ranges(self):
        from restoration_registry import fixtures
        from verify_c_leaf import FUNCTION_ADDRESSES
        module = alt.wall_columns()
        self.assertIn(module, alt.MODULES)
        self.assertEqual((module.raw, module.end, module.prefix), (0x6db86, 0x6f3d1, 0))
        self.assertEqual(module.regions, ((0, 3082, 'wallscan_'), (3082, 6219, 'maskwallscan_')))
        self.assertEqual(module.end, FUNCTION_ADDRESSES['transmaskwallscan_'] + 0x25600)
        self.assertEqual(module.prior, {module.raw: 'wallcols.obj', module.raw + 3082: 'wallcols.obj'})
        self.assertEqual((len(set(module.data)), len(set(module.calls))), (34, 10))
        self.assertIn('wat100a/wcolsmit.obj', alt.artifacts())
        from verify_c_suite import GROUPS, OBJECT_NAMES
        self.assertEqual(GROUPS['wallcols'], (6219, ('wallscan_', 'maskwallscan_')))
        self.assertEqual([k for k, v in OBJECT_NAMES.items() if v == 'owclip'], ['automap_wall_length_zero_'])
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})
        self.assertEqual(watch, {'wallcols'})

    def test_declared_geometry_header_must_be_present_once(self):
        headers = alt.wall_push().headers
        include = '#include "bgeom.h"\n'
        self.assertFalse(alt.needs_review(include + 'int x;', headers))
        self.assertTrue(alt.needs_review(include))
        for text in ('', '// ' + include, include * 2, '#include <bgeom.h>',
                     '#include "other.h"', include + '#include ALIAS',
                     include + '/* note */ __asm mov ax, 1', include + '#inclu\\\nde "extra.h"'):
            with self.subTest(text=text):
                self.assertTrue(alt.needs_review(text, headers))

    def test_staged_declarations_are_pinned_and_report_exact_input_bytes(self):
        from hashlib import sha256
        module = alt.wall_push()
        original = (alt.ROOT / 'src/engine/bgeom.h').read_bytes().replace(b'\r\n', b'\n')
        with TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / 'stage'
            stage.mkdir()
            source = root / 'wall_push.c'
            header = root / 'bgeom.h'
            header.write_bytes(original)
            result = alt.header_digests(module, source, stage)
            self.assertEqual(result, {'bgeom.h': sha256(original).hexdigest()})
            self.assertEqual((stage / header.name).read_bytes(), original)
            self.assertEqual(alt.header_digests(module, source, stage), result)
            dos = original.replace(b'\n', b'\r\n')
            header.write_bytes(dos)
            self.assertEqual(alt.header_digests(module, source), {'bgeom.h': sha256(dos).hexdigest()})
            with self.assertRaisesRegex(ValueError, 'Conflicting'):
                alt.header_digests(module, source, stage)
            header.write_bytes(original + b'#pragma aux unmeasured = "nop"\n')
            with self.assertRaisesRegex(ValueError, 'Unexpected declaration'):
                alt.header_digests(module, source)
            header.write_bytes(original)
            for names in (('missing.h',), ('../bgeom.h',), module.headers * 2):
                with self.assertRaisesRegex(ValueError, 'Unreviewed or duplicate'):
                    alt.header_digests(replace(module, headers=names), source)
            self.assertEqual((stage / header.name).read_bytes(), original)

    def test_wall_push_replaces_the_complete_scan(self):
        module = alt.wall_push()
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x794dd, 999, 0))
        self.assertEqual(module.regions, ((0, 999, 'pushmove_'),))
        self.assertEqual(module.replaces, ('movegeo.obj',))
        self.assertEqual(module.headers, ('bgeom.h',))
        self.assertEqual(len(module.prior), 1)
        self.assertIn('finish_wall_push_', module.calls)
        self.assertIn('wat100a/pushmark.obj', alt.artifacts())
        self.assertIn(module, alt.MODULES)

    def test_clip_lines_include_shared_sprite_spans_and_exit(self):
        import verify_historical_cliplines as historical
        from verify_c_leaf import DATA_OFFSETS
        module = alt.clip_lines()
        self.assertEqual((module.raw, module.instructions, module.prefix),
                         (historical.RAW - 873, historical.SIZE + 873, 0))
        self.assertEqual(module.regions, ((0, 873, 'clipmove_'), (873, 4814, 'getcliplines_')))
        self.assertEqual(set(module.data), set(historical.DATA) | {
            '_clipx1', '_clipx2', '_clipy1', '_clipy2', '_hitwalls', '_clipobjectval', '_numsectors'})
        self.assertEqual(DATA_OFFSETS['_hitwalls'], DATA_OFFSETS['_clip_trace_hits'])
        self.assertEqual(set(module.calls), set(historical.CALLS) | {'raytrace_', 'keepaway_', 'inside_'})
        self.assertEqual(module.prior, {module.raw: 'movegeo.obj', module.raw + 873: 'movegeo.obj'})
        self.assertEqual(module.headers, ('bgeom.h', 'bsprite.h'))
        from verify_c_suite import GROUPS, OBJECT_NAMES
        self.assertEqual(GROUPS['cliplins'], (4814, ('clipmove_', 'getcliplines_')))
        self.assertEqual([k for k, v in OBJECT_NAMES.items() if v == 'gclport'],
                         ['automap_sprite_material_shared_5ae47_'])
        self.assertNotIn('zrangefs', OBJECT_NAMES.values())
        self.assertIn('wat100a/linemark.obj', alt.artifacts())
        self.assertIn(module, alt.MODULES)

    def test_vertical_range_owns_the_entire_query_and_its_shared_exit(self):
        import verify_historical_zrange as historical
        from verify_c_leaf import FUNCTION_ADDRESSES
        module = alt.vertical_range()
        self.assertEqual((module.raw - 0x25600, module.instructions, module.prefix),
                         (historical.ENTRY, historical.SIZE, 0))
        self.assertEqual(set(module.data), set(historical.DATA))
        self.assertEqual(set(module.calls), set(historical.CALLS) | {'clipmove_return_'})
        self.assertEqual(FUNCTION_ADDRESSES['clipmove_return_'], 0x52c82)
        self.assertEqual(module.prior, {module.raw: 'movegeo.obj'})
        self.assertEqual(module.headers, ('bgeom.h', 'bsprite.h'))
        self.assertIn('wat100a/zrngmark.obj', alt.artifacts())
        self.assertIn(module, alt.MODULES)

    def test_map_renderer_tracks_every_source_and_marker_object(self):
        from restoration_registry import fixtures
        module = alt.drawmapview()
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x7f32c, 5380, 0))
        self.assertIn('wat100a/mapmark.obj', alt.artifacts())
        self.assertEqual(len(module.data), len(set(module.data)))
        self.assertFalse(any(n.endswith('.bin') for n in module.replaces))
        self.assertTrue({'mapview.obj', 'mapmask.obj', 'mapsort.obj', 'mapowner.obj'} <= set(module.replaces))
        self.assertTrue({'mapentry.obj', 'mapspr.obj', 'mapproj.obj'} <= set(module.replaces))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})

    def test_overhead_map_replaces_only_its_own_spans(self):
        from restoration_registry import fixtures
        module = alt.draw_map_overlays()
        self.assertEqual((module.raw, module.instructions, module.prefix), (0x57d9b, 4638, 0))
        self.assertEqual(module.end, 0x58fb9)
        self.assertIn('wat100a/ovmark.obj', alt.artifacts())
        self.assertEqual(len(module.data), len(set(module.data)))
        self.assertFalse(any(n.endswith('.bin') for n in module.replaces))
        self.assertTrue({'ovratio.obj', 'ovmode.obj', 'ovrate.obj', 'ovtype.obj', 'ovangle.obj'} <= set(module.replaces))
        self.assertTrue({'ovbas.obj', 'ovfacing.obj', 'ovwalls.obj', 'ovtrav.obj'} <= set(module.replaces))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})

    def test_adjacent_rotation_functions_have_separate_entries_and_one_extent(self):
        from restoration_registry import fixtures
        module = alt.rotated_sprite()
        self.assertEqual((module.raw, module.end), (0x7c781, 0x7e735))
        self.assertEqual(module.regions, ((0, 555, 'rotatesprite_'), (555, 8116, 'dorotatesprite_')))
        self.assertEqual(len(module.data), len(set(module.data)))
        self.assertIn('wat100a/rotmark.obj', alt.artifacts())
        self.assertFalse(any(n.endswith('.bin') for n in module.replaces))
        self.assertIn('rotpair.obj', module.replaces)
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})
        with patch('bind_melee_group.bind_switch_groups', return_value=(bytes(8116), {}, {}, {})) as bind:
            module.bind(b'object', base=0x330000, loaded=True)
            self.assertEqual(bind.call_args.kwargs['tables'],
                             [(0, 0, 555, 'rotatesprite_'), (555, 0, 8116, 'dorotatesprite_')])
            for offset in (0, 554, 8116, 8200):
                with self.assertRaises(ValueError):
                    replace(module, following=((offset, 'dorotatesprite_'),)).bind(b'object')
            with self.assertRaisesRegex(ValueError, 'Duplicate public'):
                replace(module, following=((555, module.symbol),)).bind(b'object')
            bind.assert_called_once()

    def test_scan_and_wall_bunch_cover_exactly_the_prior_units(self):
        from restoration_registry import fixtures
        from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
        for module, start, end, refs, calls, count in (
                (alt.sector_scan(), 0x6a1d6, 0x6a913, 35, 1, 1),
                (alt.wall_bunch(), 0x6ac10, 0x6cb1e, 66, 9, 1)):
            with self.subTest(module=module.name):
                self.assertEqual((module.raw, module.end), (start, end))
                self.assertEqual(module.regions, ((0, end - start, module.symbol),))
                self.assertEqual(len(module.prior), count)
                self.assertEqual(len(set(module.data)), refs)
                self.assertEqual(len(set(module.calls)), calls)
                self.assertLessEqual(set(module.data), DATA_OFFSETS.keys())
                self.assertLessEqual(set(module.calls), FUNCTION_ADDRESSES.keys())
                self.assertIn(f'wat100a/{module.marker_name}.obj', alt.artifacts())
                if module.symbol == 'scansector_':
                    self.assertEqual(module.replaces, ('scanfull.obj',))
                    self.assertEqual(module.headers, ('bgeom.h', 'bsprite.h'))
                else:
                    self.assertEqual(module.replaces, ('wallbnch.obj',))
                watch = next(f.objects for f in fixtures() if f.script == module.fixture)
                self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})
        self.assertEqual(FUNCTION_ADDRESSES['finish_scansector_'], 0x44764)
        self.assertEqual(FUNCTION_ADDRESSES['finish_page_'], 0x4abbe)

    def test_world_sprite_covers_all_three_projections_and_the_shared_return(self):
        from restoration_registry import fixtures
        from verify_c_leaf import FUNCTION_ADDRESSES
        module = alt.world_sprite()
        self.assertEqual((module.raw, module.end), (0x72cca, 0x75871))
        self.assertEqual(module.regions, ((0, 11175, 'drawsprite_'),))
        self.assertEqual(len(module.data), 86)
        self.assertEqual(len(set(module.data)), 86)
        self.assertEqual(len(set(module.calls)), 12)
        self.assertIn('finish_drawsprite_', module.calls)
        self.assertEqual(FUNCTION_ADDRESSES['finish_drawsprite_'], 0x4abbe)
        self.assertIn('wat100a/sprmark.obj', alt.artifacts())
        self.assertTrue({'spentry.obj', 'spwband.obj', 'spfmat.obj'} <= set(module.replaces))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})

    def test_world_sprite_passes_cover_all_gaps_between_the_earlier_c_objects(self):
        import world_sprite_layout as layout
        from verify_c_leaf import LEAVES, LEAF_CODE_SLICES
        module = alt.world_sprite()
        self.assertEqual(set(layout.PUBLICS), set(layout.COVERAGE))
        self.assertEqual(set(layout.PUBLICS), set(layout.REFERENCES))
        self.assertTrue({unit + '.obj' for unit in layout.PUBLICS} <= set(module.replaces))
        runs = layout.placements()
        self.assertEqual((len(runs), sum(row[-1] for row in runs)), (390, 1719))
        occupied = set()
        for symbol, unit, start, offset, n in runs:
            public, size, _ = layout.PUBLICS[unit]
            self.assertEqual(LEAF_CODE_SLICES[symbol], (public, offset, offset + n, size))
            self.assertEqual(LEAVES[symbol], (module.raw + start, n))
            self.assertEqual(module.prior[module.raw + start], unit + '.obj')
            occupied.update(range(start, start + n))
        self.assertEqual(len(occupied), 1719)
        prior = {i for name, (raw, size) in LEAVES.items() if name.startswith('drawsprite_')
                 for i in range(raw - module.raw, raw - module.raw + size)}
        self.assertEqual(len(prior), 9456)
        self.assertEqual(occupied, set(range(module.instructions)) - prior)
        self.assertEqual({r[1] for r in runs}, set(layout.PUBLICS))
        self.assertTrue(all(p.endswith('.obj') for p in module.replaces))

    def test_gameplay_views_have_two_adjacent_dense_tables(self):
        from restoration_registry import fixtures
        module = alt.gameplay_frame()
        self.assertEqual((module.raw, module.end), (0x51a3d, 0x527bd))
        self.assertEqual(module.switch_tables, ((1, 0, 16), (1, 16, 64)))
        self.assertEqual(len(module.data), len(set(module.data)))
        watch = next(f.objects for f in fixtures() if f.script == module.fixture)
        self.assertEqual(watch, {Path(n).stem for n in module.replaces if n.endswith('.obj')})
        with patch('bind_melee_group.bind_switch_groups', return_value=(bytes(3456), {}, {}, {})) as bind:
            module.bind(b'object', base=0x330000)
            self.assertEqual(bind.call_args.kwargs['tables'], [(0, 80, 3456, module.symbol)])
            self.assertEqual(bind.call_args.kwargs['dense_counts'], {0: (4, 16)})
            for counts in ((0, 20), (True, 19), (4, 15), (5, 16)):
                with self.assertRaisesRegex(ValueError, '[Dd]ense switch'):
                    replace(module, dense_counts=counts).bind(b'object')
            bind.assert_called_once()

    def test_bundled_frame_passes_preserve_every_prior_input(self):
        import frame_layout as layout
        rows = layout.placements()
        self.assertEqual((len(rows), sum(n for *_, n in rows)), (119, 757))
        self.assertEqual({u: sum(n for _, owner, _, _, n in rows if owner == u)
                          for u in layout.PUBLICS}, {'frcamera': 55, 'frselect': 231, 'frover': 361,
                                                    'frviews': 104, 'frcheck': 6})
        self.assertEqual({s for _, _, s, _, _ in rows if 0x343 <= s < 0x34c}, {0x343, 0x347})
        self.assertTrue(all(unit in layout.PUBLICS for unit, _, _, _ in layout.ranges()))
        covered = [(s, n) for _, _, s, _, n in rows if layout.VIEW_START <= s < layout.VIEW_END]
        self.assertEqual((len(covered), sum(n for _, n in covered)), (25, 110))
        self.assertEqual(alt.gameplay_frame().switch_tables, layout.TABLES)
        for previous in ([(0, 2), (1, 3)], [(-1, 4)], [(10, 0)], [(layout.LENGTH, 2)]):
            with self.assertRaisesRegex(ValueError, 'Invalid gameplay placement'):
                list(layout.partition(previous))
        for passes in ((), ((1, layout.CAMERA, 0),), ((0, layout.OVERLAY, 1),),
                       ((0, None, 0),), ((0, layout.CAMERA, -1),), ((0, 'bad', 0),)):
            with self.assertRaises(ValueError):
                list(layout.partition([], passes))

    def test_cs_dispatch_recognizes_scaled_and_prescaled_offsets_only(self):
        from compare_watcom_markers import switch_prefix_size
        for hx, size in (('2effa7', 3), ('2effa0', 3), ('2eff2485', 4), ('2eff24bd', 4),
                         ('36ffa7', 0), ('2eff97', 0), ('2effa4', 0), ('2eff24a5', 0),
                         ('2eff2445', 0), ('2effa5ff', 0), ('ffa7', 0)):
            prefix = bytes.fromhex(hx)
            self.assertEqual(switch_prefix_size(prefix + bytes(4), len(prefix)), size, hx)
            self.assertEqual(switch_prefix_size(prefix + bytes(3), len(prefix)), 0, hx)

    def test_single_pass_can_use_a_private_symbol_at_an_explicit_address(self):
        module = replace(alt.page_presentation(), symbol='nextpage_guard_')
        size = module.prefix + module.instructions
        with patch('bind_melee_group.bind_switch_groups', return_value=(bytes(size), {}, {}, {})) as bind:
            module.bind(b'object', base=0x330000)
            self.assertEqual(bind.call_args.kwargs['tables'], [(0, 24, size, 'nextpage_guard_')])
            self.assertEqual(bind.call_args.kwargs['base'], 0x330000)

    def test_rotation_object_fills_the_complement_of_earlier_c(self):
        import rotation_layout as layout
        self.assertEqual(list(layout.gaps([(6, 2), (2, 3)], 9)), [(0, 2), (5, 1), (8, 1)])
        self.assertEqual(list(layout.gaps([(0, 3), (3, 6)], 9)), [])
        for ranges in ([(-1, 1)], [(2, 0)], [(1, 3), (3, 2)], [(8, 2)]):
            with self.assertRaisesRegex(ValueError, 'rotation placement'):
                list(layout.gaps(ranges, 9))
        spans = layout.placements()
        self.assertEqual((len(spans), sum(n for _, _, _, _, n in spans)), (251, 1288))
        self.assertTrue(all(a == b and unit == layout.OWNER for _, unit, a, b, _ in spans))
        self.assertEqual(layout.PUBLIC_OFFSETS[layout.OWNER], 555)

    def test_rotation_marker_offsets_are_relative_to_their_own_public(self):
        module = alt.rotated_sprite()
        with TemporaryDirectory() as tmp:
            stage = Path(tmp)
            (stage / module.name).write_bytes(b'ordinary')
            (stage / (module.marker_name + '.obj')).write_bytes(b'marked')
            wrapper = (555, 0, [], [], 0)
            renderer = (7561, 2, [(1, 3)], [], 1)
            with patch('compare_watcom_markers.compare', side_effect=[wrapper, renderer]) as compare:
                row = alt.measure_inline(module, stage)
                self.assertEqual([a.args[2] for a in compare.call_args_list], ['rotatesprite_', 'dorotatesprite_'])
                self.assertEqual(row['inline_offsets'], [[556, 558]])
                self.assertEqual((row['inline_bytes'], row['inline_invocations']), (2, 1))
            for bad in ((7560, 1, [(4, 5)], [], 1), (7561, 2, [(7560, 7562)], [], 1),
                        (7561, 4, [(4, 6), (5, 7)], [], 2), (7561, 2, [(-1, 1)], [], 1)):
                with patch('compare_watcom_markers.compare', side_effect=[wrapper, bad]):
                    with self.assertRaises(ValueError):
                        alt.measure_inline(module, stage)

    def test_historical_inline_measurement_is_required_and_partitioned(self):
        page = alt.page_presentation()
        start = page.raw
        sample = replace(page, instructions=13, inline_ranges=((0, 2), (8, 10), (12, 13)))
        self.assertEqual(list(historical_ranges(sample)), [
            (start, 24, 'compiler table or alignment'), (start + 24, 2, 'inline assembly'),
            (start + 26, 6, 'compiler instructions'), (start + 32, 2, 'inline assembly'),
            (start + 34, 2, 'compiler instructions'), (start + 36, 1, 'inline assembly')])
        for ranges in ((), ((-1, 1),), ((1, 2), (1, 3)), ((2, 2),), ((8, 14),)):
            with self.assertRaisesRegex(ValueError, 'inline'):
                list(historical_ranges(replace(sample, inline_ranges=ranges)))
        with self.assertRaisesRegex(ValueError, 'inline'):
            list(historical_ranges(replace(sample, marker_name='')))

    def test_review_separates_assembly_from_comment_text(self):
        self.assertFalse(alt.needs_review('/* emit no instructions */\n// __asm\nint ok;'))
        for source in ('#include "file.h"', '#/**/include "x.h"', '_asm { nop }',
                       '__emit 1', 'int x; /* comment */ __asm nop',
                       'char *url = "http://example"; asm nop', '__as\\\nm nop'):
            self.assertTrue(alt.needs_review(source), source)

    def test_wrong_kit_rejected_before_launch(self):
        with TemporaryDirectory() as tmp:
            kit = Path(tmp)
            (kit / 'bin').mkdir()
            (kit / 'bin/w32run.exe').write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'dependency'):
                alt.stage_compiler(kit, kit)

    def test_requires_a_valid_full_build(self):
        with TemporaryDirectory() as tmp:
            build = Path(tmp)
            receipt = build / 'validation.json'
            for status in ('{}', '{"status":"passed","mode":"full","artifact_hashes":{}}'):
                receipt.write_text(status)
                with self.assertRaisesRegex(ValueError, 'full --watcom100a'):
                    alt.inventory_modules(build)
        with self.assertRaisesRegex(ValueError, 'pinned executable'):
            alt.verify(b'not exact', {}, {})

    def test_coverage_replaces_complete_owners_once(self):
        module = next(m for m in alt.MODULES if m.name == 'pan100.obj')
        start = module.raw
        import sector_panning_layout as layout
        rows = [dict(region='CODE', raw_offset=start, bytes=48, object='sectpan.obj')]
        rows.extend(dict(region='CODE', raw_offset=start + 48 + dest, bytes=size,
                         object=unit + '.obj')
                    for _, unit, dest, _, size in layout.placements())
        self.assertEqual(set(module.replaces), {'sectpan.obj', 'panset.obj', 'panidx.obj', 'panguard.obj'})
        extra = dict(region='DATA', raw_offset=start + 310, bytes=10, object='sectpan.obj')
        result = replace_owners([*rows, extra], (module,))
        self.assertEqual([(r['implementation'], r['bytes']) for r in result[:-1]],
                         [('compiler table or alignment', 48), ('compiler instructions', 262)])
        self.assertEqual(result[-1], extra)
        self.assertEqual(result[1]['source'], 'src/fate/sector_panning.c')
        missing_guard = [dict(r, object='sectpan.obj') if r['object'] == 'panguard.obj' else r
                         for r in rows]
        for invalid in (rows[:-1], rows[1:], [*rows, rows[-1]], missing_guard):
            with self.assertRaises(ValueError):
                replace_owners(invalid, (module,))
        with self.assertRaises(ValueError):
            replace_owners(rows, (module, module))
