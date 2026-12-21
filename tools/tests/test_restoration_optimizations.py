"""Focused checks must remain provisional. Tests use no guest tools or local kit."""
from contextlib import ExitStack, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import build_watcom100a as alt
from compare_exe import TARGET_SHA256
from restoration_build import Unit, digest, write_json
import restoration_batch as batch
import restore
import watcom_sweep as sweep


class CompilerStage(unittest.TestCase):
    def test_relative_paths_survive_changing_the_guest_working_directory(self):
        import restoration_build as rb

        def launch(command, **kwargs):
            stage = Path(tmp).resolve()
            config = stage / 'engine.conf'
            self.assertEqual(command, [stage / 'dosbox.exe', '-conf', config, '-noconsole'])
            self.assertEqual(kwargs['cwd'], stage)
            self.assertEqual(kwargs['env']['SDL_VIDEODRIVER'], 'dummy')
            self.assertIn(f'mount c "{stage}"', config.read_text(encoding='ascii'))
            (stage / 'matrix.txt').write_text('PASS', encoding='ascii')
            return SimpleNamespace(returncode=0)

        with TemporaryDirectory(dir='.') as tmp, patch.object(rb.subprocess, 'run', launch):
            relative = Path(tmp).resolve().relative_to(Path.cwd().resolve())
            rb.run_compiler_batch(relative, [Unit('engine/wall_bunch', 'wall100')], relative / 'dosbox.exe')


class Batches(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(TemporaryDirectory())).resolve()
        self.args = SimpleNamespace(build=root, reference=root / 'reference.exe', watcom100a=None,
                                    finish=False, routines=['first'])
        self.receipt = root / 'batch-validation.json'
        self.resolve = lambda selector: [Unit('fate/' + selector, selector[:1])]
        self.focus = Mock(return_value={'unit_keys': {'x': 'identity'}, 'fixtures': ['check_x']})
        self.full = Mock(return_value=0)
        self.inputs = stack.enter_context(patch.object(batch, 'validation_inputs', return_value={'file': 'pinned'}))
        stack.enter_context(patch.object(batch, 'digest', return_value=TARGET_SHA256))
        stack.enter_context(redirect_stdout(StringIO()))

    def execute(self):
        return batch.batch(self.args, self.resolve, self.focus, self.full)

    def test_overlapping_requests_recheck_union_then_close_once(self):
        self.assertEqual(self.execute(), 0)
        self.args.routines = ['second', 'first', 'first']
        self.assertEqual(self.execute(), 0)
        self.assertEqual([call.args[1] for call in self.focus.call_args_list], [['f'], ['f', 's']])
        self.full.assert_not_called()
        interim = json.loads(self.receipt.read_bytes())
        self.assertEqual(interim['selectors'], ['first', 'second'])
        self.assertFalse(interim['whole_image_verified'])
        self.args.routines = []
        self.args.finish = True
        report = dict(status='passed', mode='full', whole_image_verified=True, reference_compared=True,
                      executable_sha256=TARGET_SHA256, validation_inputs={'file': 'pinned'})
        write_json(self.args.build / 'validation.json', report)
        self.assertEqual(self.execute(), 0)
        self.full.assert_called_once()
        self.assertEqual(json.loads(self.receipt.read_bytes())['status'], 'closed')
        with self.assertRaisesRegex(ValueError, 'No open batch'):
            self.execute()

    def test_unavailable_or_stale_full_gate_cannot_close(self):
        self.execute()
        self.args.routines, self.args.finish = [], True
        self.full.return_value = 7
        self.assertEqual(self.execute(), 7)
        self.full.return_value = 0
        report = dict(status='passed', mode='full', whole_image_verified=True, reference_compared=True,
                      executable_sha256=TARGET_SHA256, validation_inputs={'file': 'pinned'})
        for invalid in (dict(mode='exact'), dict(status='pending'), dict(reference_compared=False),
                        dict(validation_inputs={}), dict(executable_sha256='bad')):
            write_json(self.args.build / 'validation.json', {**report, **invalid})
            with self.assertRaisesRegex(ValueError, 'stale full'):
                self.execute()
            self.assertFalse(json.loads(self.receipt.read_bytes())['whole_image_verified'])

    def test_failed_probe_cannot_leave_previous_pass(self):
        self.execute()
        self.args.routines = ['second']
        self.focus.side_effect = ValueError('wrong byte')
        with self.assertRaisesRegex(ValueError, 'wrong byte'):
            self.execute()
        state = json.loads(self.receipt.read_bytes())
        self.assertEqual(state['status'], 'pending')
        self.assertEqual(state['selectors'], ['first', 'second'])

    def test_frozen_inputs_and_selection(self):
        self.inputs.side_effect = [{'file': 'before'}, {'file': 'after'}]
        with self.assertRaisesRegex(ValueError, 'Inputs changed'):
            self.execute()
        self.args.finish = True
        with self.assertRaisesRegex(ValueError, '--finish alone'):
            self.execute()
        self.full.assert_not_called()

    def test_alternatives_are_explicit_deduplicated_and_cannot_disappear(self):
        self.args.routines = ['inp100', 'inp100.obj']
        with self.assertRaisesRegex(ValueError, '--watcom100a'):
            self.execute()
        self.args.watcom100a = self.args.build / 'kit'
        with patch.object(alt, 'probe_modules', return_value={'inp100.obj': {}}) as checks:
            self.execute()
            self.assertEqual([m.name for m in checks.call_args.args[2]], ['inp100.obj'])
        self.focus.assert_not_called()
        self.args.finish, self.args.routines, self.args.watcom100a = True, [], None
        with self.assertRaisesRegex(ValueError, '--watcom100a'):
            self.execute()
        self.full.assert_not_called()

    def test_planning_context_finds_related_source_and_prior_attempts(self):
        inventory = json.loads((restore.TOOLS / 'data/matching-assembly.json').read_bytes())
        paths = {r['source'] for r in inventory['spans']}
        unit = next((u for u in restore.load_units() if 'src/' + u.source + '.asm' in paths
                     and '_' in Path(u.source).name), None)
        if unit is None:
            self.skipTest('No remaining assembly has a registered C sibling')
        note = Path(unit.source).name.replace('_', '-') + ' trial'
        original = Path.read_text

        def read(path, *args, **kwargs):
            if path.name == 'C-RESTORATION-ATTEMPTS.md':
                return note
            return original(path, *args, **kwargs)

        with patch.object(Path, 'read_text', read):
            row = restore.routine_context('src/' + unit.source + '.asm')
        self.assertIn('src/' + unit.source + '.c', [u['source'] for u in row['units']])
        self.assertEqual(row['attempts']['lines'], [{'line': 1, 'text': note}])
        if 'src/fate/collect_input.asm' in paths:
            row = restore.routine_context('src/fate/collect_input.asm')
            self.assertEqual([m['object'] for m in row['optional_watcom100a']], ['inp100.obj'])
            self.assertEqual(row['enclosing_routine']['symbol'], 'collect_input')

    def test_planning_context_uses_placed_spans(self):
        # Use the current physical spans. C can displace part of an old ASM registration.
        inventory = json.loads((restore.TOOLS / 'data/matching-assembly.json').read_bytes())
        for prefix in ('src/fate/', 'src/engine/'):
            sources = {}
            for row in inventory['spans']:
                if row['source'].startswith(prefix):
                    sources.setdefault(row['source'], []).append(row)
            if sources:
                source = max(sources, key=lambda path: len(sources[path]))
                rows = sources[source]
                scope = restore.routine_context(source)['assembly_source']
                self.assertEqual((scope['spans'], scope['bytes']), (len(rows), sum(r['bytes'] for r in rows)))
        collection = restore.routine_context('collect_input')
        self.assertEqual([row['object'] for row in collection['optional_watcom100a']], ['inp100.obj'])
        names, modules = batch.select(['collect_input', 'inp100'], restore.resolve_units, True)
        self.assertEqual(len(names), len(collection['units']) + collection['omitted_units'])
        self.assertTrue({'inpsel', 'inpcurs', 'inpacts', 'inpfifo', 'inpclamp'} <= set(names))
        self.assertEqual([m.name for m in modules], ['inp100.obj'])


class InterleavedObjects(unittest.TestCase):
    def test_only_complete_gaps_between_fragments_of_one_binary(self):
        def asm(i, name='first'):
            return dict(raw_offset=hex(i), bytes=1, binary=name)
        def span(i, size=1, obj='other.obj'):
            return dict(symbol='at_' + str(i), raw_offset=hex(i), bytes=size, object=obj)
        inventory = [span(0), span(2), span(3, 2), span(6), span(9, 3), span(11), span(13)]
        # Ignore an unfilled gap, a crossing span, and a change of binary.
        retained = [asm(8), asm(5), asm(1), asm(10), asm(12, 'second')]
        units = [SimpleNamespace(name='other', source='engine/sort')]
        result = restore.interleaved_objects(retained, inventory, units)
        self.assertEqual((result['gaps'], result['spans'], result['bytes']), (1, 2, 3))
        self.assertEqual(result['objects'], [
            dict(object='other.obj', source='src/engine/sort.c', first_symbol='at_2',
                 first_raw_offset='0x2', bytes=3, spans=2)])

    def test_bounded_report_keeps_totals_and_orders_by_bytes(self):
        retained = [dict(raw_offset=hex(i), bytes=1, binary='group') for i in (0, 12)]
        compiled = [dict(symbol=str(i), raw_offset=hex(i), object=str(i) + '.obj',
                         bytes=2 if i == 10 else 1) for i in range(1, 11)]
        result = restore.interleaved_objects(retained, compiled, [])
        self.assertEqual((result['bytes'], len(result['objects']), result['omitted_objects']), (11, 8, 2))
        self.assertEqual(result['objects'][0]['object'], '10.obj')
        self.assertIsNone(result['objects'][0]['source'])


class Sweeps(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.args = SimpleNamespace(build=self.root, chunk=2, patience=2, flags='/4r /s /or /bt=dos')
        self.sources = {}
        self.executed = []

    def populate(self, payloads):
        for i, text in enumerate(payloads):
            path = self.root / f'in{i}.c'
            path.write_bytes(text)
            self.sources[sha256(text).hexdigest()] = [str(path)]

    def test_select_profiles_for_a_historical_follow_up(self):
        import argparse
        parser = argparse.ArgumentParser(exit_on_error=False)
        sweep.configure(parser)
        base = ['input.c', '--rekit', 'rekit.py']
        kit = Path('pinned')
        self.assertFalse(parser.parse_args(base).all_code)
        self.assertTrue(parser.parse_args(base + ['--all-code']).all_code)
        self.assertFalse(parser.parse_args(base).include_bss)
        self.assertTrue(parser.parse_args(base + ['--include-bss']).include_bss)
        for flags, expected in (([], (None,)), (['--watcom100a', str(kit)], (kit, None)),
                                (['--watcom100a-only', str(kit)], (kit,))):
            self.assertEqual(sweep.compiler_kits(parser.parse_args(base + flags)), expected)
        with self.assertRaises(argparse.ArgumentError):
            parser.parse_args(base + ['--watcom100a', 'old', '--watcom100a-only', 'other'])

    def test_multiple_code_segments_require_compatible_evidence(self):
        def sign(blob, *, include_bss=False, all_code=False):
            return blob, all_code, include_bss

        self.assertEqual(sweep.group_signature(sign, True, True)(b'AB'), (b'AB', True, True))
        with self.assertRaisesRegex(ValueError, '2.5.197'):
            sweep.group_signature(lambda blob: blob, False, True)
        args = SimpleNamespace(all_code=True, reference='test.exe', symbol='probe_',
                               raw_offset=0x35600, size=32, control=None)
        with self.assertRaisesRegex(ValueError, 'object control'):
            sweep.comparison(args, sign)

    def test_control_uses_the_selected_scope_for_both_objects(self):
        def sign(blob, *, include_bss=False):
            return blob if include_bss else blob[:1]

        control = self.root / 'control.obj'
        control.write_bytes(b'AB')
        args = SimpleNamespace(control=control, reference=None, symbol=None, raw_offset=None, size=None)
        for include_bss, field in ((False, 'same_code_scope'), (True, 'same_code_and_bss')):
            args.include_bss = include_bss
            signature = sweep.group_signature(sign, include_bss)
            target, check = sweep.comparison(args, signature)
            self.assertEqual(target, dict(control_sha256=digest(control)))
            self.assertEqual(check(b'AB', signature(b'AB')), {field: True})
            self.assertEqual(check(b'AC', signature(b'AC')), {field: not include_bss})
            self.assertEqual(check(b'DB', signature(b'DB')), {field: False})

    def test_legacy_plugin_supports_only_the_default_scope(self):
        def legacy(blob):
            return blob.hex()

        self.assertIs(sweep.group_signature(legacy, False), legacy)
        with self.assertRaisesRegex(ValueError, '2.5.161'):
            sweep.group_signature(legacy, True)

    def test_debug_only_omf_segments_do_not_count_as_payload(self):
        segments = [None, {'cls': 'CODE', 'data': b'code'},
                    {'cls': 'DATA', 'data': b''}, {'cls': 'DEBSYM', 'data': b'symbols'},
                    {'cls': 'DEBTYP', 'data': b'types'}]
        self.assertFalse(sweep.has_non_code_payload(segments))
        segments[2] = {'cls': 'CONST', 'data': b'initialized'}
        self.assertTrue(sweep.has_non_code_payload(segments))

    def test_source_keys_and_flat_directories(self):
        self.populate([b'a', b'b', b'a'])
        data = sweep.candidates([self.root])
        self.assertEqual(len(data), 2)
        self.assertEqual(len(data[sha256(b'a').hexdigest()]), 2)
        for text in (b'#include "x"', b'#inc\\\nlude "x"', b'const char *t = __TIME__;'):
            (self.root / 'input.c').write_bytes(text)
            with self.assertRaisesRegex(ValueError, 'self-contained'):
                sweep.candidates([self.root])

    def test_user_arguments_are_validated_before_launch(self):
        for key, value in (('chunk', 0), ('chunk', 126), ('patience', -1), ('flags', '/s & echo x')):
            args = SimpleNamespace(**{**vars(self.args), key: value})
            with patch.object(sweep.rb, 'run_compiler_batch') as launch, self.assertRaises(ValueError):
                sweep.run(args)
            launch.assert_not_called()
        target = SimpleNamespace(control=None, reference=None, symbol='leaf_', raw_offset=0x35600, size=1)
        with self.assertRaisesRegex(ValueError, 'whole CODE'):
            sweep.comparison(target, None)

    def fake_compiler(self, build, jobs, kit):
        self.executed.append([path.name for _, path, _, _ in jobs])
        for unit, path, folder, state in jobs:
            folder.mkdir(exist_ok=True)
            (folder / 'source.c').write_bytes(path.read_bytes())
            (folder / 'code.obj').write_bytes(path.read_bytes()[:1])
            (folder / 'compile.log').write_bytes(b'0 errors')
            write_json(folder / 'record.json', dict(identity=state, object=digest(folder / 'code.obj'),
                                                     log=digest(folder / 'compile.log')))

    def test_trial_completion_does_not_pass_production_checks(self):
        units = [Unit('probe', name) for name in ('first', 'last')]
        strict = sweep.rb.batch_commands(units)
        self.assertEqual(strict.count('if errorlevel 1 goto failed'), 2)
        self.assertNotIn('trials.txt', strict)
        research = sweep.rb.batch_commands(units, trials=True)
        self.assertNotIn('echo PASS', research)
        self.assertIn('echo DONE > matrix.txt', research)
        self.assertIn('echo BEGIN > trials.txt', research)
        self.assertIn('echo END >> trials.txt', research)
        for unit in units:
            self.assertIn(unit.command + f'\r\nif errorlevel 1 echo {unit.name} >> trials.txt', research)

    def test_rejected_units_do_not_enter_groups_or_cache_or_hide_unvisited_inputs(self):
        self.populate([b'a1', b'b', b'a2', b'a3', b'd'])
        self.args.trial_checker = sweep.candidates  # Only identity is used by the fake compiler.
        self.args.patience = 2
        failed_key = sha256(b'b').hexdigest()

        def compile_batch(build, jobs, kit, *, trials):
            self.assertIs(trials, self.args.trial_checker)
            ok = [j for j in jobs if j[3]['source'] != failed_key]
            self.fake_compiler(build, ok, kit)
            return {unit.name: dict(code='E1119', diagnostic='rejected')
                    for unit, _, _, state in jobs if state['source'] == failed_key}

        class Groups:
            total = repeats = 0

            def add(self, key):
                self.total += 1
                self.repeats += int(self.total > 1)
                return self.total == 1

            def summary(self):
                return dict(inputs=self.total)

        def attempt():
            with patch.object(sweep, 'compile_chunk', side_effect=compile_batch), \
                    patch.object(sweep, 'compiler_pins', return_value={'compiler': 'test'}):
                return sweep.profile(self.args, self.sources, None, lambda b: b.hex(), Groups, None)

        result = attempt()
        self.assertEqual((result['compiled'], result['cache_hits'], result['launches']), (3, 0, 2))
        self.assertEqual(result['unvisited'], [sha256(b'd').hexdigest()])
        self.assertEqual(result['rejected'][0]['source_sha256'], failed_key)
        self.assertEqual(result['rejected'][0]['paths'], self.sources[failed_key])
        self.assertEqual(len(result['outputs'][0]['inputs']), 3)
        second = attempt()
        self.assertEqual((second['compiled'], second['cache_hits'], second['launches']), (0, 3, 1))
        self.assertEqual(second['rejected'], result['rejected'])

    def test_cache_scope_and_plateau(self):
        class Seen:
            def __init__(self):
                self.outputs = set()
                self.total = self.repeats = 0

            def add(self, item):
                self.total += 1
                if item in self.outputs:
                    self.repeats += 1
                    return False
                self.outputs.add(item)
                self.repeats = 0
                return True

            def summary(self):
                return {'inputs': self.total}

        self.populate([b'a1', b'a2', b'a3', b'a4', b'b1', b'c1'])
        check = Mock(return_value={'bytes_equal': False})

        def attempt(kit=None):
            with patch.object(sweep, 'compile_chunk', side_effect=self.fake_compiler), \
                    patch.object(sweep, 'compiler_pins', return_value={'compiler': 'pinned'}):
                return sweep.profile(self.args, self.sources, kit, lambda b: b.hex(), Seen, check)

        result = attempt()
        self.assertEqual(len(result['unvisited']), 2)
        self.assertEqual((result['launches'], result['compiled']), (2, 4))
        self.assertEqual(check.call_count, 1)
        self.assertEqual(len(result['outputs'][0]['inputs']), 4)
        self.args.patience = 0
        result = attempt()
        self.assertEqual((result['cache_hits'], result['compiled'], len(result['outputs'])), (4, 2, 3))
        self.assertEqual(attempt()['launches'], 0)
        Path(result['outputs'][0]['representative']).write_bytes(b'tampered')
        self.assertEqual(attempt()['compiled'], 1)
        self.assertEqual(attempt(self.root / 'kit')['compiled'], 6)
        self.args.flags = '/4r /s'
        self.assertEqual(attempt()['compiled'], 6)
