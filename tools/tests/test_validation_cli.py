"""Lean/full CLI routing must never silently add regressions or game smoke."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import json

import restore


class ValidationCLI(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        # Windows CI may spell TEMP with an 8.3 alias; match the CLI's resolved root.
        self.root = Path(self.temporary.name).resolve()
        self.build = self.root / 'work' / 'cli-test'

    def dispatch(self, *options):
        with patch.object(restore, 'ROOT', self.root), patch(
                'sys.argv', ['restore.py', 'validate', '--build', str(self.build), *options]), patch.object(
                restore.subprocess, 'call', return_value=0) as process:
            with self.assertRaises(SystemExit) as caught:
                restore.main()
            self.assertEqual(caught.exception.code, 0)
            return process.call_args.args[0]

    def test_default_routes_to_exact(self):
        command = self.dispatch()
        self.assertIn('--exact', command)
        self.assertNotIn('--full', command)
        self.assertNotIn('--smoke', command)
        self.assertNotIn('--resume', command)

    def test_existing_build_is_resumed(self):
        self.build.mkdir(parents=True)
        self.assertIn('--resume', self.dispatch('--exact'))

    def test_clean_does_not_resume_existing_build(self):
        self.build.mkdir(parents=True)
        self.assertNotIn('--resume', self.dispatch('--clean'))

    def test_full_forwards_reference_and_explicit_smoke(self):
        reference = self.root / 'original.exe'
        command = self.dispatch('--full', '--reference', str(reference), '--smoke')
        self.assertIn('--full', command)
        self.assertIn('--smoke', command)
        self.assertEqual(command[command.index('--reference') + 1], str(reference.resolve()))

    def test_reference_is_forwarded_in_default_exact_mode_too(self):
        reference = self.root / 'original.exe'
        command = self.dispatch('--reference', str(reference))
        self.assertEqual(command[command.index('--reference') + 1], str(reference.resolve()))

    def test_invalid_combinations_fail_without_launching_build(self):
        for options in (['--smoke'], ['--fixtures'], ['--changed', '--clean',
                                                   '--reference', 'unused.exe']):
            with self.subTest(options=options), patch.object(restore, 'ROOT', self.root), patch(
                    'sys.argv', ['restore.py', 'validate', '--build', str(self.build), *options]), patch.object(
                    restore.subprocess, 'call') as process, redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    restore.main()
                self.assertEqual(caught.exception.code, 1)
                process.assert_not_called()

    def test_probe_fixtures_are_opt_in(self):
        for options, expected in (([], False), (['--fixtures'], True)):
            with self.subTest(options=options), patch.object(restore, 'ROOT', self.root), patch(
                    'sys.argv', ['restore.py', 'probe', 'leaf', '--build', str(self.build),
                                 '--reference', 'original.exe', *options]), patch.object(
                    restore, 'resolve_units', return_value=[SimpleNamespace(name='leaf')]), patch.object(
                    restore, 'targeted') as targeted:
                restore.main()
                self.assertEqual(targeted.call_args.args[0].fixtures, expected)


class TargetedFixtureModes(unittest.TestCase):
    def test_scalar_objects_use_the_full_verifier_and_never_count_as_code(self):
        from verify_animation_defaults import SCALAR_OBJECTS
        self.assertEqual(set(SCALAR_OBJECTS), {
            'navdata', 'animdefs', 'arcdefs', 'menudefs', 'lvldefs', 'framedat', 'svtext', 'sprdefs',
            'seqtexts', 'termdata', 'actstate', 'cfgdata',
        })
        with TemporaryDirectory() as directory, ExitStack() as stack, redirect_stdout(StringIO()):
            build = Path(directory)
            args = SimpleNamespace(build=build, reference=Path('original.exe'), command='batch',
                                   fixtures=False, jobs=1)
            (build / 'navdata.obj').write_bytes(b'new object')
            stack.enter_context(patch.object(restore, 'verified_reference', return_value=b'original'))
            stack.enter_context(patch.object(restore, 'compile_units', return_value={}))
            stack.enter_context(patch.object(restore, 'assert_fresh', side_effect=lambda p, names:
                                           {name: {'key': 'fresh'} for name in names}))
            stack.enter_context(patch('validation_workflow.validation_inputs', return_value={}))
            code = stack.enter_context(patch.object(restore, 'verify_objects', return_value=[{'symbol': 'leaf_'}]))
            verified = Mock(return_value={'bytes': 56008})
            stack.enter_context(patch.dict(SCALAR_OBJECTS, navdata=verified))
            report = restore.targeted(args, ['navdata', 'leaf'])
            verified.assert_called_once_with(b'original', b'new object')
            code.assert_called_once_with(args.reference, build, {'leaf'})
            self.assertEqual(report['initialized_data'], {'navdata': {'bytes': 56008}})
            self.assertEqual(report['routines'], [{'symbol': 'leaf_'}])
            code.reset_mock()
            self.assertEqual(restore.targeted(args, ['navdata'])['routines'], [])
            code.assert_not_called()
            verified.side_effect = ValueError('Unexpected relocation')
            with self.assertRaisesRegex(ValueError, 'Unexpected relocation'):
                restore.targeted(args, ['navdata'])
            self.assertEqual(json.loads((build / 'targeted-validation.json').read_bytes())['status'], 'pending')

    def test_shared_scalar_tables_use_their_consumer_aware_verifiers(self):
        from verify_animation_defaults import SCALAR_OBJECTS
        for name, module in (('cfgdata', 'verify_interaction_configuration'),
                             ('termdata', 'verify_terminal_defaults'),
                             ('actstate', 'verify_actor_initial_state'),
                             ('seqtexts', 'verify_sequence_messages')):
            with self.subTest(name=name), patch(module + '.verify') as check:
                result = SCALAR_OBJECTS[name](b'target', b'object')
                check.assert_called_once_with(b'target', b'object')
                self.assertIs(result, check.return_value)
                check.side_effect = ValueError('Wrong consumer')
                with self.assertRaisesRegex(ValueError, 'Wrong consumer'):
                    SCALAR_OBJECTS[name](b'target', b'object')

    def test_data_tables_share_the_suite_verifiers_and_skip_code(self):
        with TemporaryDirectory() as directory, ExitStack() as stack, redirect_stdout(StringIO()):
            build = Path(directory)
            args = SimpleNamespace(build=build, reference=Path('original.exe'), command='batch',
                                   fixtures=False, jobs=1)
            (build / 'vidmsgs.obj').write_bytes(b'strings')
            (build / 'dosdesc.obj').write_bytes(b'with-pointer')
            (build / 'crtinitr.obj').write_bytes(b'callbacks')
            stack.enter_context(patch.object(restore, 'verified_reference', return_value=b'original'))
            stack.enter_context(patch.object(restore, 'compile_units', return_value={}))
            keys = {name: {'key': 'fresh'} for name in ('vidmsgs', 'dosdesc', 'crtinitr')}
            stack.enter_context(patch.object(restore, 'assert_fresh', return_value=keys))
            stack.enter_context(patch('validation_workflow.validation_inputs', return_value={}))
            code = stack.enter_context(patch.object(restore, 'verify_objects'))
            data = stack.enter_context(patch('verify_plain_data.verify', return_value=[{'bytes': 696}]))
            table = dict(bytes=88, le_targets=1)
            descriptors = stack.enter_context(patch('verify_initialized_suite.verify_descriptors',
                                                    return_value=table))
            records = dict(bytes=47, loaded_bytes=48, le_targets=8)
            startup = stack.enter_context(patch('verify_initialized_suite.verify_crt_records',
                                                return_value=records))
            report = restore.targeted(args, ['vidmsgs', 'dosdesc', 'crtinitr'])
            startup.assert_called_once_with(b'original', b'callbacks')
            self.assertEqual(report['initialized_data']['crtinitr'], dict(bytes=47, spans=[records]))
            descriptors.assert_called_once_with(b'original', b'with-pointer')
            self.assertEqual(report['initialized_data']['dosdesc'], dict(bytes=88, spans=[table]))
            data.assert_called_once_with('vidmsgs', b'original', b'strings')
            self.assertEqual(report['initialized_data']['vidmsgs']['bytes'], 696)
            self.assertEqual(report['routines'], [])
            code.assert_not_called()

    def test_keyboard_checks_code_and_both_data_segments_without_fixtures(self):
        with TemporaryDirectory() as directory, ExitStack() as stack, redirect_stdout(StringIO()):
            build = Path(directory)
            args = SimpleNamespace(build=build, reference=Path('original.exe'), command='batch',
                                   fixtures=False, jobs=1)
            (build / 'keyunit.obj').write_bytes(b'keyboard')
            stack.enter_context(patch.object(restore, 'verified_reference', return_value=b'original'))
            stack.enter_context(patch.object(restore, 'compile_units', return_value={}))
            stack.enter_context(patch.object(restore, 'assert_fresh', return_value={'keyunit': {'key': 'fresh'}}))
            stack.enter_context(patch('validation_workflow.validation_inputs', return_value={}))
            code = stack.enter_context(patch.object(restore, 'verify_objects', return_value=[{'bytes': 889}]))
            data = stack.enter_context(patch('verify_key_bindings.verify', return_value=[{'bytes': 719}, {'bytes': 1807}]))
            report = restore.targeted(args, ['keyunit'])
            code.assert_called_once_with(args.reference, build, {'keyunit'})
            data.assert_called_once_with(b'original', b'keyboard')
            self.assertEqual(report['initialized_data']['keyunit']['bytes'], 2526)
            self.assertEqual(report['routines'], [{'bytes': 889}])

    def test_targeted_dependencies_and_fixtures_are_only_loaded_on_request(self):
        for requested in (False, True):
            with self.subTest(fixtures=requested), TemporaryDirectory() as directory, \
                    ExitStack() as stack, redirect_stdout(StringIO()):
                args = SimpleNamespace(build=Path(directory) / 'probe', reference=Path('original.exe'),
                                       command='probe', symbol=None, fixtures=requested,
                                       dependencies=None, jobs=1)
                mocks = {}
                for name, value in (
                        ('verified_reference', b'original'), ('compile_units', {}),
                        ('verify_objects', [{'symbol': 'leaf_'}]),
                        ('assert_fresh', {'leaf': {'key': 'fresh'}})):
                    mocks[name] = stack.enter_context(patch.object(restore, name, return_value=value))
                mocks['assert_fresh'].side_effect = lambda build, names: {
                    name: {'key': 'fresh-' + name} for name in names}
                fixtures = stack.enter_context(patch.object(
                    restore, 'fixtures', return_value=[SimpleNamespace(
                        arguments=('--asm', '{asm}'), objects=frozenset(('leaf', 'peer')))]))
                stack.enter_context(patch('validation_workflow.validation_inputs',
                                          return_value={'source.c': 'current'}))
                dependencies = stack.enter_context(patch(
                    'validation_workflow.ensure_dependencies', return_value=Path(directory) / 'deps'))
                runner = Mock()
                stack.enter_context(patch('validation_workflow.StageRunner', return_value=runner))
                run = stack.enter_context(patch('validation_workflow.run_fixtures',
                                                return_value=['check_leaf']))
                restore.targeted(args, ['leaf'])
                self.assertEqual(fixtures.call_count, int(requested))
                self.assertEqual(dependencies.call_count, int(requested))
                self.assertEqual(run.call_count, int(requested))
                required = {'leaf', 'peer'} if requested else {'leaf'}
                self.assertEqual(set(mocks['compile_units'].call_args.args[1]), required)
                self.assertEqual(mocks['verify_objects'].call_args.args[2], {'leaf'})
                self.assertTrue(all(call.args[1] == required for call in mocks['assert_fresh'].call_args_list))
                self.assertEqual(runner.python.call_count, int(requested))
                if requested:
                    fixtures.assert_called_once_with({'leaf'})
                    self.assertEqual(run.call_args.args[2], {'leaf'})
                report = json.loads((args.build / 'targeted-validation.json').read_text())
                self.assertEqual(report['fixtures_requested'], requested)
                self.assertFalse(report['whole_image_verified'])
                self.assertEqual(report['fixtures'], ['check_leaf'] if requested else [])
                self.assertEqual(set(report['unit_keys']), required)


if __name__ == '__main__':
    unittest.main()
