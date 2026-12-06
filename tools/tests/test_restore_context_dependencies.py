import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]


class RestoreContextDependencies(unittest.TestCase):
    def test_context_loads_requested_dependencies_before_inventory(self):
        try:
            import capstone
        except ImportError:
            self.skipTest('full validation supplies the pinned Capstone dependency')
        dependencies = Path(capstone.__file__).resolve().parent.parent
        env = dict(os.environ)
        env.pop('PYTHONPATH', None)
        result = subprocess.run(
            [sys.executable, str(ROOT / 'tools' / 'restore.py'), 'context',
             'map_video_memory', '--dependencies', str(dependencies)],
            cwd=ROOT, env=env, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['assembly'][0]['symbol'],
                         'map_video_memory')


if __name__ == '__main__':
    unittest.main()