"""Focused checks for optional 10.0a builds. No external kit is needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build_object_images as images
import build_watcom100a as alt
from component_inventory import replace_owners


class HistoricalModules(unittest.TestCase):
    def test_old_code_files_are_not_opened(self):
        groups = {'matching-routines': [dict(object='old.obj', raw_offset='0x3748e')],
                  'matching-assembly': [dict(binary='old.bin', raw_offset='0x3745e')]}
        with TemporaryDirectory() as tmp, patch.object(images, 'read_inventory', groups.__getitem__), \
                patch.object(images, 'switch_groups', return_value={}):
            excluded = {'old.obj', 'old.bin'}
            self.assertEqual(list(images.code_images(Path(tmp), Path(tmp), exclude=excluded)), [])
            with self.assertRaises(FileNotFoundError):
                list(images.code_images(Path(tmp), Path(tmp), exclude={'old.bin'}))
        for start in (4, 6):
            with self.assertRaisesRegex(ValueError, 'Gap or overlap'):
                images.place([(0, b'first'), (start, b'other')], 0, 10)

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
        rows = [dict(region='CODE', raw_offset=start, bytes=48, binary='sector_panning.bin'),
                dict(region='CODE', raw_offset=start + 48, bytes=78, object='sectpan.obj'),
                dict(region='CODE', raw_offset=start + 126, bytes=184, object='sectpan.obj')]
        extra = dict(region='DATA', raw_offset=start + 310, bytes=10, object='sectpan.obj')
        result = replace_owners([*rows, extra], (module,))
        self.assertEqual([(r['implementation'], r['bytes']) for r in result[:-1]],
                         [('compiler table or alignment', 48), ('compiler instructions', 262)])
        self.assertEqual(result[-1], extra)
        self.assertEqual(result[1]['source'], 'src/fate/sector_panning.c')
        for invalid in (rows[:-1], rows[1:], [*rows, rows[-1]]):
            with self.assertRaises(ValueError):
                replace_owners(invalid, (module,))
        with self.assertRaises(ValueError):
            replace_owners(rows, (module, module))
