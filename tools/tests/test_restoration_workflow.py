from contextlib import ExitStack, redirect_stdout, redirect_stderr
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import restoration_build as build
from restoration_build import Unit
from restoration_registry import fixtures, switch_groups
from restore import registrations, routine_context, resolve_units
from restoration_context import reference_span
from le_fixups import RelocationIndex, pointer_range
from validation_workflow import StageRunner, run_fixtures
import validation_workflow as workflow
from build_assembly import source_dependencies
from verification_diagnostics import code_mismatch, relocation_mismatch
from verify_c_leaf import parsed_leaf_object, bind_leaf_details
from test_verify_c_leaf import fixture
from cache_contract import CompilerCacheContract


class Registrations(unittest.TestCase):
    def test_square_root_uses_the_linked_return_owner_without_a_full_build(self):
        from verify_c_suite import OBJECT_NAMES
        owners = {OBJECT_NAMES[name] for name in ('initksqrt_', 'transmaskvline_')}
        for unit in owners:
            case, = [c for c in fixtures({unit}) if c.script == 'check_initksqrt']
            self.assertEqual(case.objects, owners)
            self.assertEqual(case.arguments, ('{exe}', '{build}/videoun.obj', '--initializer',
                                              '{build}/sqrtinit.obj'))

    def test_square_root_rejects_an_unknown_image_and_partial_integration_inputs(self):
        from check_initksqrt import verified_tail
        with self.assertRaisesRegex(ValueError, 'comparison image'):
            verified_tail(b'bad', None, None, b'')
        for directory, inventory in ((Path('asm'), None), (None, {})):
            with self.assertRaisesRegex(ValueError, 'together'):
                verified_tail(b'bad', directory, inventory, b'')

    def test_all_registered_code_objects_have_build_units(self):
        units = build.load_units()
        names = {unit.name for unit in units}
        self.assertEqual(len(names), len(units))
        self.assertFalse({row['object'] for row in registrations().values()} - names)
        for unit in units:
            self.assertTrue((build.ROOT / 'src' / (unit.source + '.c')).is_file())
        # Includes in inactive long-name branches must also resolve safely.
        staged = build.staged_sources(units)
        for unit in units:
            self.assertTrue(build.dependencies(build.ROOT / 'src' / (unit.source + '.c'), staged))

    def test_focused_mixed_units_keep_their_code_checks(self):
        from restore import focused_code
        names = {'hook387', 'rtdefs', 'x87state', 'ini387', 'frameprf', 'hmiimage', 'rttok'}
        data = names - {'ini387'}
        self.assertEqual(focused_code(names, data), names - {'rtdefs', 'x87state'})
        self.assertEqual(focused_code({'rtdefs'}, {'rtdefs'}), set())
        self.assertEqual(focused_code({'unregistered'}, data), {'unregistered'})

    def test_special_flags_and_generated_board_variants(self):
        units = {unit.name: unit for unit in build.load_units()}
        self.assertEqual(units['timercb'].flags, '/3r /s /od /bt=dos')
        self.assertEqual(units['peffspn'].flags, '/3r /s /or /oa /bt=dos')
        # /ot changes the alignment of these members even when their CODE agrees.
        for name, module in (('rtmemcpy', 'memcpy'), ('rtfmemcp', 'fmemcpy')):
            self.assertEqual(units[name].flags, f'/4r /ms /r /s /or /fpc /zl /zld /nm={module} /bt=dos')
        self.assertEqual(units['rtmemst'].flags, '/4r /s /or /ot /ms /r /bt=dos')
        self.assertIn('/dFATE_DOS_SHORT_NAMES', units['cacheunt'].flags)
        self.assertEqual(units['path01'].filename, 'brdpath.c')
        self.assertIn('/dBOARD_INDEX=24', units['path25'].flags)
        self.assertNotIn('/or', units['path25'].flags)
        self.assertIn('/or', units['path24'].flags)

    def test_unknown_object_selection_fails(self):
        with self.assertRaisesRegex(ValueError, 'Unknown objects'):
            build.select_units(build.load_units(), ['typo.obj'])

    def test_fixture_dependencies_are_explicit_and_complete(self):
        names = {unit.name for unit in build.load_units()}
        entries = fixtures()
        self.assertTrue(entries)
        self.assertEqual(len({entry.script for entry in entries}), len(entries))
        for entry in entries:
            self.assertTrue(entry.objects)
            self.assertFalse(entry.objects - names)
            for argument in entry.arguments:
                if argument.endswith('.obj'):
                    self.assertIn(Path(argument).stem, entry.objects)
        menus = [row.script for row in fixtures({'menuunit'})]
        self.assertEqual(len(menus), 10)
        self.assertIn('check_run_menu_loop', menus)
        self.assertIn('check_save_slot_preview', menus)
        self.assertEqual(fixtures({'krand'}), [])

    def test_switch_group_spans_partition_binder_extents(self):
        for filename, (_, _, size, parts, _) in switch_groups().items():
            with self.subTest(filename=filename):
                self.assertEqual(parts[0][0], 0)
                self.assertEqual(parts[-1][1], size)
                self.assertTrue(all(left[1] == right[0] for left, right in zip(parts, parts[1:])))

    def test_context_is_bounded_and_finds_attempts(self):
        context = routine_context('run_menu_loop')
        self.assertEqual(context['units'][0]['object'], 'menuunit.obj')
        self.assertEqual(context['fixtures'], [row.script for row in fixtures({'menuunit'})])
        self.assertTrue(context['attempts']['lines'])
        self.assertLess(len(json.dumps(context)), 10000)

    def test_unlinked_candidate_resolves_by_source_stem_and_path(self):
        units=[Unit('fate/start_sequence','startseq')]
        with patch('restore.registrations',return_value={}), patch('restore.mixed_routine',return_value=None), patch('restore.load_units',return_value=units):
            for selector in ('start_sequence','start_sequence_','fate/start_sequence','startseq'):
                self.assertEqual(resolve_units(selector),units)

    def test_ambiguous_unlinked_source_stem_requires_explicit_path(self):
        units=[Unit('fate/shared','one'),Unit('engine/shared','two')]
        with patch('restore.registrations',return_value={}), patch('restore.mixed_routine',return_value=None), patch('restore.load_units',return_value=units):
            with self.assertRaisesRegex(ValueError,'Ambiguous build source'):
                resolve_units('shared')
            self.assertEqual(resolve_units('fate/shared'),units[:1])

    def test_context_supports_unconverted_assembly(self):
        from verify_assembly_suite import ROUTINES
        symbols = registrations()
        routine = next(row[0] for row in ROUTINES if row[0] not in symbols)
        context = routine_context(routine)
        self.assertTrue(context['assembly'])
        self.assertLess(len(json.dumps(context)), 10000)


    def test_reference_context_maps_c_and_assembly_symbols_to_loaded_spans(self):
        self.assertEqual(reference_span(routine_context('write_stream_descriptor'),
                                        'write_stream_descriptor'), (0x6aebe, 124))
        context = routine_context('initialize_board_actors')
        self.assertEqual(reference_span(context, 'initialize_board_actors'), (0x1e91a, 32303))
        self.assertIsNone(context['enclosing_routine'])
        self.assertFalse(context['assembly'])
        self.assertEqual([r['object'] for r in context['routines']], ['actinit'])
        self.assertIn('check_initialize_board_actors', context['fixtures'])

    def test_whole_animation_preserves_reference_span(self):
        symbol = 'update_weapon_animation'
        context = routine_context(symbol)
        self.assertEqual(reference_span(context, symbol), (0x29cd4, 1307))
        self.assertIsNone(context['enclosing_routine'])
        self.assertFalse(context['assembly'])
        self.assertEqual([r['object'] for r in context['routines']], ['wanim'])
        self.assertEqual(context['fixtures'], ['check_weapon_animation'])

    def test_text_renderer_include_reaches_all_dependent_passes(self):
        # Dependency discovery follows both preprocessor branches. The
        # menu unit and the shared-return control emit the text functions.
        for selector in ('src/fate/draw_small_tile_text.c', 'drawsml'):
            self.assertEqual([u.name for u in resolve_units(selector)],
                             ['menuunit', 'mnreturn', 'mnfocus', 'mnswitch', 'mnbar', 'mnlabel', 'mnloop'])

    def test_text_renderers_keep_distinct_sources_and_one_owner(self):
        self.assertEqual([u.name for u in resolve_units('draw_small_tile_text_')], ['menuunit'])
        context = routine_context('draw_small_tile_text')
        self.assertEqual(reference_span(context, 'draw_small_tile_text'), (0x385f4, 223))
        self.assertEqual(context['routines'][0]['raw_offset'], 0x5dbf4)
        names = {r['symbol'] for r in context['routines']}
        self.assertTrue({'draw_small_tile_text_', 'draw_menu_text_'}.issubset(names))
        self.assertEqual(context['source_hints'][0]['path'], 'src/fate/draw_small_tile_text.c')
        self.assertIn('check_menu_text', context['fixtures'])

    def test_reference_context_requires_routine_symbol(self):
        with self.assertRaisesRegex(ValueError, 'unambiguous routine symbol'):
            reference_span(routine_context('dwrite'), 'dwrite')

    def test_mixed_context_tracks_later_c_placements(self):
        symbol, span = 'collect_input', (0x2d51a, 3097)
        context = routine_context(symbol)
        self.assertEqual(reference_span(context,symbol),span)
        self.assertTrue(context['routines'])
        enclosing = context['enclosing_routine']
        rows = [row for row in registrations().values()
                if span[0] <= row['raw_offset'] - 0x25600 < sum(span)]
        self.assertEqual(enclosing['compiler_bytes'], sum(row['bytes'] for row in rows))
        self.assertEqual(enclosing['assembly_bytes'], span[1] - enclosing['compiler_bytes'])
        self.assertEqual(bool(context['assembly']), bool(enclosing['assembly_bytes']))
        self.assertEqual(len(context['units']) + context['omitted_units'],
                         len({row['object'] for row in rows}))
        self.assertNotIn(symbol.rstrip('_')+'_',registrations())

    def test_editor_map_and_primitives_are_verified_together(self):
        from restore import mixed_routine
        for selector in ('draw2dscreen_', 'src/engine/draw_2d_screen.c', 'draw_2d_map'):
            row = mixed_routine(selector)
            self.assertEqual((row['loaded_address'], row['bytes'], row['assembly_bytes']),
                             ('0x55227', 3077, 0))
            self.assertEqual({u.name for u in resolve_units(selector)}, {'editor16', 'edpixels'})

    def test_editor_rejects_duplicate_primitive_offsets(self):
        import editor_map
        with patch.object(editor_map, 'SPRITE', editor_map.WALL):
            with self.assertRaisesRegex(ValueError, 'Invalid editor primitive'):
                list(editor_map.placements())

    def test_context_uses_complete_historical_public_boundaries(self):
        from build_watcom100a import MODULES
        from restore import mixed_routine
        from verify_c_leaf import FUNCTION_ADDRESSES
        for module in MODULES:
            for lo, hi, symbol in module.regions:
                with self.subTest(symbol=symbol):
                    row = mixed_routine(symbol)
                    self.assertEqual(int(row['loaded_address'], 16), FUNCTION_ADDRESSES[symbol])
                    self.assertEqual(row['compiler_bytes'] + row['assembly_bytes'], hi - lo)
        for selector, units, retained, obj in (('neartag_', 1, 0, 'hit100.obj'),
                                               ('maskwallscan', 1, 0, 'wcols100.obj')):
            context = routine_context(selector)
            self.assertEqual(len(resolve_units(selector)), units)
            self.assertEqual(context['enclosing_routine']['assembly_bytes'], retained)
            self.assertEqual([m['object'] for m in context['optional_watcom100a']], [obj])
            self.assertEqual(reference_span(context, selector)[0], FUNCTION_ADDRESSES[selector.rstrip('_') + '_'])

    def test_patrol_context_does_not_expand_to_related_profiles(self):
        for symbol in ('profile_one_mode_four_', 'update_actor_profile_one_mode_four'):
            context = routine_context(symbol)
            self.assertEqual(reference_span(context, symbol), (0x183ce, 1641))
            self.assertEqual(context['enclosing_routine']['compiler_bytes'], 1641)
            self.assertFalse(context['assembly'])
            self.assertEqual(len(context['units']) + context['omitted_units'], 13)
            self.assertEqual(len(context['routines']) + context['omitted_routines'], 38)
            self.assertEqual([m['object'] for m in context['optional_watcom100a']], ['patrol14.obj'])
            self.assertTrue(all(0x3d9ce <= row['raw_offset'] < 0x3e037 for row in context['routines']))

    def test_completed_panel_context_keeps_every_compiler_unit(self):
        for symbol in ('inventory_panel', 'draw_inventory_panel_'):
            context = routine_context(symbol)
            self.assertEqual(reference_span(context, symbol), (0x11628, 2102))
            self.assertEqual(context['enclosing_routine']['compiler_bytes'], 2102)
            self.assertEqual(context['enclosing_routine']['assembly_bytes'], 0)
            self.assertFalse(context['assembly'])
            self.assertEqual(len(context['units']) + context['omitted_units'], 13)


class IncrementalCompiler(CompilerCacheContract, unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.scratch = self.root / 'work/test'
        self.source = self.root / 'src/engine/sample.c'
        self.source.parent.mkdir(parents=True)
        self.source.write_text('#include "sample.h"\nint sample;\n')
        (self.source.parent / 'sample.h').write_text('#include "nested.h"\n')
        (self.source.parent / 'nested.h').write_text('/* include cycle */\n#include "sample.h"\n')
        self.manifest = self.root / 'manifest.txt'
        self.manifest.write_text('engine/sample sample')
        self.units = [Unit('engine/sample', 'sample')]
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for attribute, value in (
                ('ROOT', self.root), ('MANIFEST', self.manifest), ('HEADERS', []),
                ('INCLUDES', {}), ('SOURCE_TIMES', {})):
            self.stack.enter_context(patch.object(build, attribute, value))
        self.stack.enter_context(patch.object(build, 'load_units', return_value=self.units))
        self.stack.enter_context(patch.object(build, 'tool_identity', return_value={'wcc386.exe': 'pinned'}))
        self.process = self.stack.enter_context(patch.object(build.subprocess, 'run', side_effect=self.compile))
        self.stack.enter_context(redirect_stdout(StringIO()))

    def compile(self, *args, **kwargs):
        self.scratch.joinpath('sample.obj').write_bytes(b'compiled object')
        self.scratch.joinpath('sample.log').write_text('3 lines, 0 warnings, 0 errors\n')
        self.scratch.joinpath('matrix.txt').write_text('PASS')
        return SimpleNamespace(returncode=0)

    def run_build(self, incremental=True):
        return build.compile_units(self.scratch, incremental=incremental, cache=self.root / 'cache')

    def cache_build(self, *, clean):
        return len(self.run_build(incremental=not clean)['compiled'])

    def cache_fail(self):
        self.process.side_effect = None
        self.process.return_value = SimpleNamespace(returncode=1)

    def cache_assert_invalid(self):
        with self.assertRaisesRegex(ValueError, 'Stale/missing'):
            build.assert_fresh(self.scratch)

    def test_batch_failure_stops_next_launch_and_preserves_full_marker_plan(self):
        self.units[:] = [Unit('engine/sample', f's{i}', staged='sample') for i in range(385)]
        sentinel = self.scratch / 'matrix.txt'
        commands = []

        def interrupted(*args, **kwargs):
            self.assertEqual(sentinel.read_text(), 'PENDING')
            self.assertEqual(kwargs['env']['SDL_VIDEODRIVER'], 'dummy')
            self.assertIn('-noconsole', args[0])
            commands.append([line for line in (self.scratch / 'compile.bat').read_text().splitlines()
                             if line.startswith('wcc386 ')])
            if len(commands) == 1:
                sentinel.write_text('PASS')
            # Second process exits without reporting completion.
            return SimpleNamespace(returncode=0)

        self.process.side_effect = interrupted
        with self.assertRaisesRegex(ValueError, 'marker PENDING'):
            self.run_build(incremental=False)
        self.assertEqual(commands, [[unit.command for unit in self.units[a:a + 192]]
                                    for a in (0, 192)])
        self.assertEqual(build.read_provenance(self.scratch)['units'], {})
        self.assertIn(self.units[-1].command, (self.scratch / 'engine.bat').read_text())

    def test_noop_skips_compiler_and_retains_complete_marker_plan(self):
        self.assertEqual(self.run_build()['compiled'], ['sample'])
        self.process.reset_mock()
        self.assertEqual(self.run_build()['compiled'], [])
        self.process.assert_not_called()
        self.assertIn('wcc386 sample.c', (self.scratch / 'engine.bat').read_text())
        build.assert_fresh(self.scratch)

    def test_nested_include_change_invalidates_cache(self):
        self.run_build()
        (self.source.parent / 'nested.h').write_text('/* changed */')
        with self.assertRaisesRegex(ValueError, 'Stale/missing'):
            build.assert_fresh(self.scratch)
        self.assertEqual(self.run_build()['compiled'], ['sample'])

    def test_nested_c_include_and_retargeted_alias_change_only_consumers(self):
        self.source.write_text('#include "one.c"\n#include "two.c"\n')
        left, right = 'engine/included_left', 'engine/included_right'
        for name in (left, right, 'engine/unrelated'):
            (self.root / 'src' / (name + '.c')).write_text('/* ' + name + ' */')
        build.INCLUDES.update(one=left, two=right)
        self.assertEqual(self.run_build()['compiled'], ['sample'])
        build.INCLUDES['extra'] = 'engine/unrelated'
        build.assert_fresh(self.scratch)
        self.assertEqual(self.run_build()['compiled'], [])
        (self.source.parent / 'included_left.c').write_text('/* changed */')
        self.cache_assert_invalid()
        self.assertEqual(self.run_build()['compiled'], ['sample'])
        # The transitive paths and contents are identical, but their order has changed.
        build.INCLUDES.update(one=right, two=left)
        self.cache_assert_invalid()
        self.assertEqual(self.run_build()['compiled'], ['sample'])

    def test_unsafe_or_ambiguous_c_include_aliases_are_rejected(self):
        for line in ('../file short', 'engine/file longalias', 'engine/file', 'engine/file short extra',
                     'engine/file short\nfate/other short'):
            self.manifest.write_text(line)
            with self.assertRaisesRegex(ValueError, 'staged C include'):
                build.load_includes(self.manifest)

    def test_adding_unrelated_staged_header_keeps_existing_unit_cached(self):
        self.run_build()
        (self.source.parent / 'extra.h').write_text('/* independent */')
        build.HEADERS.append('engine/extra.h')
        build.assert_fresh(self.scratch)
        self.assertEqual(self.run_build()['compiled'], [])
        self.source.write_text('#include "extra.h"\nint sample;\n')
        self.assertEqual(self.run_build()['compiled'], ['sample'])

    def test_invalid_header_names_and_collisions_fail(self):
        for name in ('../extra.h', 'engine/too_long_name.h', 'engine/name.c', 'fate/sample.h'):
            build.HEADERS[:] = ['engine/sample.h', name]
            with self.assertRaisesRegex(ValueError, 'staged header'):
                build.staged_sources(self.units)

    def test_pinned_source_and_nested_header_times_have_local_effects(self):
        (self.source.parent / 'other.h').write_text('/* unrelated */')
        build.HEADERS.extend(['engine/nested.h', 'engine/other.h'])
        self.run_build()
        build.SOURCE_TIMES['other.h'] = '2026-11-12T12:34:00'
        build.assert_fresh(self.scratch)
        self.assertEqual(self.run_build()['compiled'], [])
        for name in ('sample.c', 'nested.h'):
            build.SOURCE_TIMES[name] = '2026-11-12T12:34:02'
            self.cache_assert_invalid()
            self.assertEqual(self.run_build()['compiled'], ['sample'])
            self.assertEqual(self.run_build()['compiled'], [])
        state = build.assert_fresh(self.scratch)['sample']
        self.assertEqual(set(state['source_times']), {'sample.c', 'nested.h'})
        build.SOURCE_TIMES['nested.h'] = '2026-11-12T12:34:04'
        self.cache_assert_invalid()
        self.assertEqual(self.run_build()['compiled'], ['sample'])
        del build.SOURCE_TIMES['nested.h']
        self.cache_assert_invalid()
        self.assertEqual(self.run_build()['cache_hits'], ['sample'])

    def test_pin_must_name_a_staged_file(self):
        build.SOURCE_TIMES['../other.c'] = '2026-11-12T12:34:00'
        with self.assertRaisesRegex(ValueError, 'Unknown staged timestamp input'):
            self.run_build()
        self.process.assert_not_called()

    def test_timestamp_only_change_does_not_recompile(self):
        self.run_build()
        os.utime(self.source, (1234567890, 1234567890))
        self.assertEqual(self.run_build()['compiled'], [])

    def test_output_corruption_is_restored_only_from_verified_cache(self):
        self.run_build()
        (self.scratch / 'sample.obj').write_bytes(b'corrupt')
        result = self.run_build()
        self.assertEqual(result['compiled'], [])
        self.assertEqual(result['cache_hits'], ['sample'])
        self.assertEqual((self.scratch / 'sample.obj').read_bytes(), b'compiled object')

    def test_corrupt_cache_forces_recompile(self):
        self.run_build()
        state = build.read_provenance(self.scratch)['units']['sample']
        (self.root / 'cache' / state['key'] / 'code.obj').write_bytes(b'corrupt')
        (self.scratch / 'sample.obj').write_bytes(b'corrupt')
        self.assertEqual(self.run_build()['compiled'], ['sample'])

    def test_flags_change_invalidates_cache(self):
        self.run_build()
        self.units[:] = [Unit('engine/sample', 'sample', '/3r /s /bt=dos')]
        self.assertEqual(self.run_build()['compiled'], ['sample'])

    def test_unrelated_manifest_entry_does_not_recompile_existing_unit(self):
        self.run_build()
        self.manifest.write_text('engine/sample sample\nengine/other other\n')
        self.assertEqual(self.run_build()['compiled'], [])

    def test_failed_compile_cannot_inherit_successful_provenance(self):
        self.run_build()
        self.source.write_text('broken code')
        self.process.side_effect = None
        self.process.return_value = SimpleNamespace(returncode=1)
        with self.assertRaisesRegex(ValueError, 'Compiler failed'):
            self.run_build()
        with self.assertRaisesRegex(ValueError, 'Stale/missing'):
            build.assert_fresh(self.scratch)

    def test_no_freshness_claim_without_provenance_or_for_unknown_units(self):
        with self.assertRaisesRegex(ValueError, 'No build provenance'):
            build.assert_fresh(self.scratch)
        self.run_build()
        with self.assertRaisesRegex(ValueError, 'Unknown objects'):
            build.assert_fresh(self.scratch, {'typo'})

    def test_unresolved_include_fails_closed(self):
        self.source.write_text('#include HEADER_MACRO')
        with self.assertRaisesRegex(ValueError, 'computed include'):
            self.run_build()

    def test_scratch_must_be_under_ignored_work(self):
        with self.assertRaisesRegex(ValueError, 'directly under work'):
            build.compile_units(self.root / 'elsewhere')


class IndexedVerification(unittest.TestCase):
    def test_index_matches_dict_at_boundaries(self):
        pointers = {100: 200, 104: 201, 109: 202, 110: 203}
        index = RelocationIndex(pointers)
        self.assertEqual(index, pointers)
        self.assertEqual(index[104], 201)
        for start, size in ((100, 10), (101, 9), (110, 1), (0, 100), (100, 0)):
            self.assertEqual(pointer_range(index, start, size), pointer_range(pointers, start, size))
        with self.assertRaises(KeyError):
            _ = index[101]

    def test_cached_omf_is_immutable_and_placement_independent(self):
        blob = fixture(bytes.fromhex('e4 00 16 01 01'))
        parsed = parsed_leaf_object(blob)
        with self.assertRaises(TypeError):
            parsed[0][1]['data'][0] = 0
        first, _ = bind_leaf_details(blob, 'leaf', {'global': 100})
        second, _ = bind_leaf_details(blob, 'leaf', {'global': 200})
        self.assertEqual(first, (104).to_bytes(4, 'little'))
        self.assertEqual(second, (204).to_bytes(4, 'little'))
        self.assertIs(parsed_leaf_object(blob), parsed)

    def test_size_only_mismatch_identifies_first_missing_byte(self):
        report = code_mismatch('test', b'\x90', b'\x90\xc3', 0x10000)
        self.assertIn('+0x1', report)
        self.assertIn('1 generated vs 2 expected', report)

    def test_relocation_difference_is_bounded(self):
        report = relocation_mismatch({i: 10 for i in range(100)}, {}, limit=3)
        self.assertEqual(report.count('expected'), 3)
        self.assertIn('absent', report)


class DependencyPathNormalization(unittest.TestCase):
    def test_root_and_source_use_the_same_canonical_path(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source = root / 'sample.c'
            source.write_text('#include "nested.h"\n')
            (root / 'nested.h').write_text('int sample;\n')
            alias = root / 'unused' / '..'
            with patch.object(build, 'ROOT', alias):
                result = build.dependencies(source, {})
            self.assertEqual(set(result), {'sample.c', 'nested.h'})

    @unittest.skipUnless(os.name == 'nt', 'Windows 8.3 path regression')
    def test_windows_short_root_and_long_source(self):
        import ctypes
        from ctypes import wintypes
        with TemporaryDirectory(prefix='fate restoration long path ') as temporary:
            root = Path(temporary).resolve()
            source = root / 'sample.c'
            source.write_text('int sample;\n')
            get_short_path = ctypes.WinDLL('kernel32', use_last_error=True).GetShortPathNameW
            get_short_path.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD)
            get_short_path.restype = wintypes.DWORD
            buffer = ctypes.create_unicode_buffer(32768)
            length = get_short_path(str(root), buffer, len(buffer))
            if not length or length >= len(buffer) or Path(buffer.value) == root:
                self.skipTest('8.3 aliases are not available on this volume')
            with patch.object(build, 'ROOT', Path(buffer.value)):
                self.assertEqual(set(build.dependencies(source, {})), {'sample.c'})

    def test_canonicalization_still_rejects_sources_outside_root(self):
        with TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            root = parent / 'repo'
            root.mkdir()
            outside = parent / 'outside.c'
            outside.write_text('int outside;\n')
            with patch.object(build, 'ROOT', root):
                with self.assertRaises(ValueError):
                    build.dependencies(outside, {})


class StageLogging(unittest.TestCase):
    def test_unit_suite_and_whole_compile_have_extended_wall_timeouts(self):
        with TemporaryDirectory() as temporary:
            runner = StageRunner(Path(temporary), {})
            with patch.object(runner, 'call') as call:
                runner.python('unit-tests', '-m', 'unittest')
                runner.python('compile', 'build.py')
                runner.python('assemble', 'build_assembly.py')
                runner.python('link', 'link.py')
            self.assertEqual([c.kwargs['timeout'] for c in call.call_args_list], [600, 600, 180, 180])

    def test_failure_saves_full_log_but_bounds_diagnostics(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            runner = StageRunner(root, {})

            def failed(command, **kwargs):
                kwargs['stdout'].write('\n'.join(f'line {i}' for i in range(100)))
                return SimpleNamespace(returncode=1)

            with patch('validation_workflow.subprocess.run', side_effect=failed):
                with self.assertRaisesRegex(ValueError, 'full log') as caught:
                    runner.call('failing-check', ['fake-command'])
            self.assertNotIn('line 0\n', str(caught.exception))
            self.assertIn('line 99', str(caught.exception))
            self.assertIn('line 0\n', (root / 'logs/failing-check.log').read_text())
            self.assertEqual(json.loads((root / 'stages.json').read_text())[0]['status'], 'failed')

    def test_bounded_workers_and_targeted_fixture_selection(self):
        with TemporaryDirectory() as temporary, redirect_stdout(StringIO()):
            runner = StageRunner(Path(temporary), {})
            with patch.object(runner, 'call') as call:
                self.assertEqual(run_fixtures(runner, Path('reference.exe'), {'menuunit'}, jobs=2),
                                 [row.script for row in fixtures({'menuunit'})])
                self.assertEqual(call.call_count, len(fixtures({'menuunit'})))
            with self.assertRaisesRegex(ValueError, 'between 1 and 8'):
                run_fixtures(runner, Path('reference.exe'), jobs=0)

    def test_wall_timeout_fixture_runs_after_parallel_workers(self):
        def fixture(name):
            return SimpleNamespace(script=name, command=lambda *_: [name])

        with TemporaryDirectory() as temporary, redirect_stdout(StringIO()):
            runner = StageRunner(Path(temporary), {})
            selected = [fixture('check_sendpacket'), fixture('check_first'), fixture('check_second')]
            with patch('validation_workflow.fixtures', return_value=selected), \
                 patch.object(runner, 'call') as call:
                run_fixtures(runner, Path('reference.exe'), jobs=2)
            self.assertEqual(call.call_count, 3)
            self.assertEqual(call.call_args_list[-1].args[0], 'check_sendpacket')


class DependencyReuse(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.wheels = self.root / 'inputs/wheels'
        self.wheels.mkdir(parents=True)
        self.wheel = self.wheels / 'test.whl'
        self.wheel.write_bytes(b'pinned wheel')
        (self.root / 'inputs.sha256').write_text(
            sha256(self.wheel.read_bytes()).hexdigest() + '  wheels/test.whl\n')
        self.directory = self.root / 'deps'

    def install(self, command, **kwargs):
        (self.directory / 'module.py').write_text('pinned installed module')
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    def test_reuses_only_matching_installed_file_hashes(self):
        with patch.object(workflow, 'TOOLS', self.root), patch.object(
                workflow, 'subprocess') as dependency_process:
            # Keep the installer mock local so platform detection can use subprocess.
            dependency_process.run.side_effect = self.install
            workflow.ensure_dependencies(self.directory)
            workflow.ensure_dependencies(self.directory)
            dependency_process.run.assert_called_once()
            (self.directory / 'module.py').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Dependency cache changed'):
                workflow.ensure_dependencies(self.directory)

    def test_changed_wheel_rejected_before_using_cache(self):
        self.wheel.write_bytes(b'tampered')
        with patch.object(workflow, 'TOOLS', self.root):
            with self.assertRaisesRegex(ValueError, 'Pinned dependency wheel changed'):
                workflow.ensure_dependencies(self.directory)

    def test_unmanaged_existing_directory_is_not_overwritten(self):
        self.directory.mkdir()
        with patch.object(workflow, 'TOOLS', self.root):
            with self.assertRaisesRegex(ValueError, 'Incomplete/unmanaged'):
                workflow.ensure_dependencies(self.directory)

    def test_exact_cache_installs_capstone_only_and_cannot_certify_full_dependencies(self):
        with patch.object(workflow, 'TOOLS', self.root), patch.object(
                workflow, 'subprocess') as dependency_process:
            dependency_process.run.side_effect = self.install
            workflow.ensure_dependencies(self.directory, capstone_only=True)
            command=dependency_process.run.call_args.args[0]
            self.assertIn('capstone==5.0.9', command)
            self.assertNotIn('unicorn==2.1.4', command)
            workflow.ensure_dependencies(self.directory, capstone_only=True)
            dependency_process.run.assert_called_once()
            with self.assertRaisesRegex(ValueError, 'Dependency cache changed'):
                workflow.ensure_dependencies(self.directory)

    def test_exact_mode_can_reuse_a_verified_full_cache(self):
        with patch.object(workflow, 'TOOLS', self.root), patch.object(
                workflow, 'subprocess') as dependency_process:
            dependency_process.run.side_effect = self.install
            workflow.ensure_dependencies(self.directory)
            workflow.ensure_dependencies(self.directory, capstone_only=True)
            dependency_process.run.assert_called_once()
            (self.directory / 'module.py').write_text('tampered')
            with self.assertRaisesRegex(ValueError, 'Dependency cache changed'):
                workflow.ensure_dependencies(self.directory, capstone_only=True)

    def test_python_optimization_environment_is_removed(self):
        with patch.dict(os.environ, {'PYTHONOPTIMIZE': '2'}):
            self.assertNotIn('PYTHONOPTIMIZE', workflow.python_environment(Path('deps')))


class AssemblyDependencies(unittest.TestCase):
    def test_shared_mixer_instructions_are_frozen_with_the_build(self):
        root = workflow.ROOT
        source = root / 'src/runtime/audio_service.asm'
        inputs = source_dependencies(source, root)
        self.assertIn('src/runtime/mixbody.inc', inputs)
        snapshot = workflow.validation_inputs()
        self.assertEqual({name: snapshot[name] for name in inputs}, inputs)

    def test_nested_include_is_part_of_cache_key(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'entry.asm'
            included = root / 'nested.asm'
            source.write_text('%include "nested.asm"\nret\n')
            included.write_text('nop\n')
            before = source_dependencies(source, root)
            self.assertEqual(set(before), {'entry.asm', 'nested.asm'})
            included.write_text('int3\n')
            self.assertNotEqual(before, source_dependencies(source, root))

    def test_computed_include_is_not_silently_omitted(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'entry.asm'
            source.write_text('%include SOME_MACRO\n')
            with self.assertRaisesRegex(ValueError, 'computed assembly dependency'):
                source_dependencies(source, root)


class TargetedSafety(unittest.TestCase):
    def test_group_validation_can_be_restricted_without_reading_other_objects(self):
        from verify_c_suite import verify_compiler_groups
        verify_compiler_groups(b'', Path('nonexistent'), names=set())

    def test_incomplete_research_arguments_are_rejected(self):
        from restore import main
        arguments = ['restore.py', 'probe', 'krand', '--reference', 'unused.exe',
                     '--raw-offset', '0x35600']
        with patch('sys.argv', arguments), redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main()
        self.assertEqual(caught.exception.code, 1)


if __name__ == '__main__':
    unittest.main()
