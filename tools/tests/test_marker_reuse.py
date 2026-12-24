"""Marker reuse must be independent of the production object cache."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from marker_reuse import MANIFEST, compile_markers


class MarkerReuse(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dosbox = self.root / 'dosbox.exe'
        self.dosbox.write_bytes(b'emulator')
        self.calls = []
        self.first = self.stage('first')
        self.build(self.first)
        self.assertEqual(len(self.calls), 1)
        self.calls.clear()

    def stage(self, name):
        directory = self.root / name
        directory.mkdir()
        files = {
            'wcc386.exe': 'compiler', 'w32run.exe': 'runner',
            'count.conf': f'mount c "{directory.resolve().as_posix()}"\nc:\ncall count.bat\n',
            'a.c': '#include "helper.c"\n', 'helper.c': '#include "x.h"\n',
            'x.h': '#define VALUE 1\n', 'b.c': 'void b(void) {}\n',
            'count.bat': ('wcc386 a.c /4r /s /or /bt=dos /fo=a.obj > a.log\n'
                          'wcc386 b.c /4r /s /or /bt=dos /fo=b.obj > b.log\n'),
        }
        for path, text in files.items():
            (directory / path).write_text(text, encoding='ascii')
        return directory

    def run_compiler(self, directory, dosbox, batch_size, *, commands):
        self.assertEqual((dosbox, batch_size), (self.dosbox, 3))
        self.calls.append([cmd.split()[1] for cmd in commands])
        for cmd in commands:
            name = cmd.split()[1][:-2]
            (directory / f'{name}.obj').write_bytes(b'compiled ' + cmd.encode('ascii'))
            (directory / f'{name}.log').write_text('1 lines, 0 warnings, 0 errors\n')
        (directory / 'done.txt').write_text('DONE\n')

    def build(self, directory, previous=None):
        compile_markers(directory, self.dosbox, 3, self.run_compiler, previous)
        return json.loads((directory / MANIFEST).read_bytes())

    def test_all_hits_avoid_dosbox_and_keep_complete_plan(self):
        current = self.stage('all')
        report = self.build(current, self.first)
        self.assertEqual(self.calls, [])
        self.assertEqual(report, json.loads((self.first / MANIFEST).read_bytes()))
        for name in ('count.bat', 'a.obj', 'b.log', 'done.txt'):
            self.assertEqual((self.first / name).read_bytes(), (current / name).read_bytes())

    def test_narrow_invalidation(self):
        for name in ('a.c', 'helper.c', 'x.h', 'count.bat', 'a.obj', 'a.log'):
            with self.subTest(path=name):
                current = self.stage('new-' + name)
                path = current / name
                if name == 'count.bat':
                    path.write_text(path.read_text().replace('/or', '/os', 1))
                elif name.endswith(('.obj', '.log')):
                    path = self.first / name
                    original = path.read_bytes()
                    path.write_bytes(original + b'altered')
                else:
                    path.write_text(path.read_text() + '\n')
                self.build(current, self.first)
                self.assertEqual(self.calls.pop(), ['a.c'])
                if name.endswith(('.obj', '.log')):
                    path.write_bytes(original)

    def test_missing_output_and_unverified_build(self):
        (self.first / 'b.log').unlink()
        self.build(self.stage('missing'), self.first)
        self.assertEqual(self.calls, [['b.c']])
        (self.first / 'done.txt').write_text('PENDING')
        with self.assertRaisesRegex(ValueError, 'Incomplete previous'):
            self.build(self.stage('pending'), self.first)

    def test_environment_changes_require_fresh_outputs(self):
        for name in ('count.conf', 'wcc386.exe', 'w32run.exe', 'dosbox.exe'):
            current = self.stage('new-' + name)
            path = self.dosbox if name == 'dosbox.exe' else current / name
            path.write_text('different')
            self.build(current, self.first)
            self.assertEqual(self.calls.pop(), ['a.c', 'b.c'])

    def test_input_mutation_does_not_publish_a_receipt(self):
        current = self.stage('mutated')

        def mutate(*args, **kwargs):
            self.run_compiler(*args, **kwargs)
            (current / 'x.h').write_text('#define VALUE 2\n')

        with self.assertRaisesRegex(ValueError, 'changed while compiling'):
            compile_markers(current, self.dosbox, 3, mutate)
        self.assertFalse((current / MANIFEST).exists())

    def test_dynamic_and_unknown_dependencies_are_always_recompiled(self):
        for index, text in enumerate(('#include MACRO', '#include "missing.h"', '__TIME__', '__DATE__')):
            current = self.stage('dynamic' + str(index))
            (current / 'x.h').write_text(text)
            receipt = self.build(current, self.first)
            self.assertNotIn('a', receipt['keys'])
            self.assertEqual(self.calls.pop(), ['a.c'])

    def test_short_and_long_names_use_the_same_staged_dependency(self):
        def prepare(name, short=True, flag=True):
            directory = self.stage(name)
            plan = directory / 'count.bat'
            flags = '/zm /dFATE_DOS_SHORT_NAMES' if flag else '/zm'
            plan.write_text(plan.read_text().replace('/or', flags))
            (directory / 'a.c').write_text('#ifdef FATE_DOS_SHORT_NAMES\n'
                                           + ('#include "helper.c"\n' if short else '')
                                           + '#else\n#include "long_helper.c"\n#endif\n')
            return directory

        names = {'helper.c': Path('runtime/long_helper.c')}
        with patch('marker_reuse.staged_sources', return_value=names):
            first = prepare('aliases')
            saved = self.build(first)
            self.assertEqual(saved['keys']['a']['aliases'], {'long_helper.c': 'helper.c'})
            self.calls.clear()
            self.build(prepare('unchanged'), first)
            self.assertEqual(self.calls, [])
            changed = prepare('changed')
            (changed / 'x.h').write_text('#define VALUE 2\n')
            self.build(changed, first)
            self.assertEqual(self.calls.pop(), ['a.c'])
            self.assertNotIn('a', self.build(prepare('no-short', short=False), first)['keys'])
            self.assertEqual(self.calls.pop(), ['a.c'])
            self.build(prepare('no-flag', flag=False), first)
            self.assertEqual(self.calls.pop(), ['a.c', 'b.c'])
            shadow = prepare('shadow')
            (shadow / 'long_helper.c').write_text('int different;\n')
            self.assertNotIn('aliases', self.build(shadow, first)['keys']['a'])
            self.assertEqual(self.calls.pop(), ['a.c'])
            names['b.c'] = Path('engine/long_helper.c')
            self.assertNotIn('a', self.build(prepare('ambiguous'), first)['keys'])
            self.assertEqual(self.calls.pop(), ['a.c'])

    def test_unsupported_switch_still_forces_a_fresh_marker(self):
        current = self.stage('unsupported')
        plan = current / 'count.bat'
        plan.write_text(plan.read_text().replace('/or', '/zmx', 1))
        self.assertNotIn('a', self.build(current, self.first)['keys'])
        self.assertEqual(self.calls, [['a.c']])

    def test_duplicate_commands_rejected(self):
        current = self.stage('duplicate')
        plan = current / 'count.bat'
        plan.write_text(plan.read_text() * 2)
        with self.assertRaisesRegex(ValueError, 'Duplicate marker'):
            self.build(current, self.first)
