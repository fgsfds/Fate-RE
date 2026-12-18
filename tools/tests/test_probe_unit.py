import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import probe_unit
from restoration_build import Unit


class ProbeUnitTests(unittest.TestCase):
    def test_stages_selected_production_flags_without_changing_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'work').mkdir()
            tools = root / 'tools'
            compiler = tools / 'inputs/watcom/binw'
            compiler.mkdir(parents=True)
            for name in ('wcc386.exe', 'w32run.exe'):
                (compiler / name).write_bytes(b'tool')
            candidate = root / 'candidate.c'
            candidate.write_bytes(b'int value;')
            unit = Unit('runtime/example', 'example', '/4r /os /bt=dos')

            def compile_batch(stage, units, dosbox):
                self.assertEqual(units, [unit])
                self.assertEqual((stage / unit.filename).read_bytes(), candidate.read_bytes())
                (stage / 'example.obj').write_bytes(b'object')
                (stage / 'example.log').write_text('0 warnings, 0 errors')

            with patch.multiple(probe_unit, ROOT=root, TOOLS=tools), \
                 patch.object(probe_unit, 'load_units', return_value=[unit]), \
                 patch.object(probe_unit, 'tool_identity', return_value={'compiler': 'pin'}), \
                 patch.object(probe_unit, 'staged_sources', return_value={}), \
                 patch.object(probe_unit, 'run_compiler_batch', side_effect=compile_batch):
                stage = root / 'work/probe'
                report = probe_unit.compile_probe('example', candidate, stage)
                self.assertEqual(report['flags'], unit.flags)
                self.assertEqual(json.loads((stage / 'probe.json').read_text())['flags'], unit.flags)
                with self.assertRaises(FileExistsError):
                    probe_unit.compile_probe('example', candidate, stage)
                with self.assertRaises(ValueError):
                    probe_unit.compile_probe('example', candidate, root / 'elsewhere')


if __name__ == '__main__':
    unittest.main()
