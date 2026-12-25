"""Development reuse never upgrades diagnostic results to acceptance."""
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from development_cache import FixtureCache, matches_link, save_link
from restoration_build import Unit, digest
from restoration_registry import Fixture


class CheckpointTests(unittest.TestCase):
    def test_cached_marker_invocations_keep_mode_x_pairs(self):
        from report_watcom_markers import ComparisonCache

        def compare(*args, invocation_ranges):
            invocation_ranges.append((1, 2))
            return 3, 1, [(1, 2)], [], 1

        args = b'original', b'marked', 'setxmode_', [], {}
        with TemporaryDirectory() as tmp, patch('report_watcom_markers.compare', side_effect=compare) as mock:
            cache = ComparisonCache(Path(tmp))
            _, before = cache.measure(*args)
            cache.save()
            _, after = ComparisonCache(Path(tmp)).measure(*args)
            mock.assert_called_once()
            self.assertEqual(after, before)

    def test_exact_push(self):
        from watch_push import select_run
        run = dict(id=1, head_sha='a', event='push', head_branch='main',
                   name='Build and verify Fate')
        others = [dict(run, id=3, **changes) for changes in
                  [dict(head_sha='b'), dict(event='pull_request'),
                   dict(head_branch='test'), dict(name='other')]]
        self.assertIsNone(select_run(others, 'a'))
        newest = dict(run, id=2)
        self.assertEqual(select_run([newest, run, *others], 'a'), newest)

    def test_assembly_total(self):
        from checkpoint_report import CODE, CODE_END, breakdown
        counts = {'compiler instructions': CODE_END - CODE - 10,
                  'compiler table or alignment': 1, 'assembly table or alignment': 2,
                  'standalone assembly': 3, 'inline assembly': 4}
        self.assertEqual(breakdown(counts)['combined']['bytes'], 9)
        selected = breakdown(counts, 3)
        self.assertEqual(selected['standalone']['bytes'], 2)
        self.assertEqual(selected['inline']['bytes'], 4)
        self.assertEqual(selected['combined']['bytes'], 6)
        self.assertEqual(selected['precompiled']['bytes'], 3)
        self.assertEqual(sum(row['bytes'] for name, row in selected.items() if name != 'combined'),
                         CODE_END - CODE)
        for bad in (-1, 6, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                breakdown(counts, bad)
        counts['inline assembly'] = 0
        with self.assertRaises(ValueError):
            breakdown(counts)


class ReuseTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / 'logs').mkdir()
        self.image = self.root / 'FATE.EXE'
        self.image.write_bytes(b'image')
        self.obj = self.root / 'one.obj'
        self.obj.write_bytes(b'obj')
        self.fixture = Fixture('check_one', ('{exe}', '{build}/one.obj', '--output', '{build}/one.json'),
                               frozenset({'one'}))
        self.out = self.root / 'one.json'
        self.log = self.root / 'logs/check_one.log'
        self.calls = 0

    def execute(self):
        self.calls += 1
        self.log.write_text('passed')
        self.out.write_text('{}')

    def run_fixture(self, snapshot='inputs', deps='pinned'):
        cache = FixtureCache(self.root, self.image, snapshot, deps)
        cache.run(self.fixture, self.execute)
        cache.commit()
        return bool(cache.hits)

    def test_unchanged_and_mutations(self):
        self.assertFalse(self.run_fixture())
        self.assertTrue(self.run_fixture())
        self.assertEqual(self.calls, 1)
        for path in (self.image, self.obj, self.log, self.out):
            path.write_bytes(b'changed')
            self.assertFalse(self.run_fixture())
            self.assertTrue(self.run_fixture())
        self.out.unlink()
        self.assertFalse(self.run_fixture())
        self.assertFalse(self.run_fixture('tool changed'))
        self.assertFalse(self.run_fixture('tool changed', 'other wheels'))
        self.fixture = Fixture('check_one', ('{exe}', '--extra'), frozenset({'one'}))
        self.assertFalse(self.run_fixture('tool changed', 'other wheels'))

    def test_failure_no_reuse_and_directory_fallback(self):
        cache = FixtureCache(self.root, self.image, 'inputs', 'pinned')
        cache.run(self.fixture, self.execute)
        self.assertFalse(self.run_fixture())  # no commit
        self.obj.write_bytes(b'other')
        with self.assertRaises(RuntimeError):
            cache.run(self.fixture, self.fail_run)
        self.obj.write_bytes(b'obj')
        self.assertFalse(self.run_fixture())
        self.fixture = Fixture('check_one', ('{build}',), frozenset({'one'}))
        self.assertFalse(self.run_fixture())
        self.assertFalse(self.run_fixture())

    def fail_run(self):
        raise RuntimeError('failed')

    def test_link_requires_image_inputs_objects_and_assembly(self):
        asm = self.root / 'asm'
        asm.mkdir()
        (asm / 'assembly-build.json').write_text('{}')
        binary = asm / 'x.bin'
        binary.write_bytes(b'asm')
        prov = self.root / 'build-provenance.json'
        prov.write_text('{"units": {}, "last_run": 1}')
        with patch('compare_exe.TARGET_SHA256', digest(self.image)):
            save_link(self.root, {'a': 'one'})
            prov.write_text('{"units": {}, "last_run": 2}')
            self.assertTrue(matches_link(self.root, {'a': 'one'}))
            self.assertFalse(matches_link(self.root, {'a': 'two'}))
            for path in (self.obj, binary, self.image, prov):
                before = path.read_bytes()
                path.write_bytes(b'changed')
                self.assertFalse(matches_link(self.root, {'a': 'one'}))
                path.write_bytes(before)

    def test_historical_compiler_reuses_only_matching_outputs(self):
        from build_watcom100a import compile_historical, save_historical
        stage = self.root
        unit = Unit('test', 'one')
        (stage / 'one.c').write_text('#include "test.h"\n')
        header = stage / 'test.h'
        header.write_text('first')
        (stage / 'one.log').write_text('ok')
        cache = self.root / 'cache'

        def compile_once():
            return compile_historical(stage, [unit], {'tool': 'pinned'}, self.image, cache)

        with patch('build_watcom100a.run_compiler_batch') as run:
            entries = compile_once()
            save_historical(stage, cache, entries)
            self.obj.unlink()
            self.assertFalse(compile_once())
            self.assertEqual(self.obj.read_bytes(), b'obj')
            self.assertEqual(run.call_count, 1)
            header.write_text('second')
            self.assertTrue(compile_once())
            header.write_text('first')
            (cache / next(iter(entries)) / 'one.obj').write_bytes(b'corrupt')
            self.assertTrue(compile_once())
            self.assertEqual(run.call_count, 3)

    def test_marker_cache_rechecks_changed_objects_and_corruption(self):
        from report_watcom_markers import ComparisonCache
        with patch('report_watcom_markers.compare', return_value=(4, 0, [], [], 0)) as compare:
            cache = ComparisonCache(self.root)
            args = b'ordinary', b'marked', 'public', (), {}
            cache.measure(*args)
            cache.save()
            cache = ComparisonCache(self.root)
            cache.measure(*args)
            self.assertEqual(cache.hits, 1)
            cache.measure(b'changed', *args[1:])
            cache.measure(args[0], b'changed', *args[2:])
            next(iter(cache.old.values()))['data'][0][1] = 4
            cache.measure(*args)
            self.assertEqual(compare.call_count, 4)

    def test_finish_rejects_reuse(self):
        import restore
        with patch.object(sys, 'argv', ['restore.py', 'batch', '--finish', '--reuse-checks']):
            with self.assertRaises(SystemExit) as error:
                restore.main()
        self.assertEqual(error.exception.code, 2)
