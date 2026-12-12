import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from measure_port_markers import measure_ports, port_sources, stage_ports


SOURCE = ('#pragma aux koutp = "out dx,al" parm [edx] [eax]\n'
          '#pragma aux koutpw = "out dx,ax" parm [edx] [eax]\n'
          '#pragma aux kinp = "in al,dx" parm [edx]\n')


class PortMarkers(unittest.TestCase):
    def test_exclusive_groups(self):
        split = port_sources(SOURCE)
        self.assertEqual(set(split), {'sxbyte', 'sxword'})
        for i, line in enumerate(SOURCE.splitlines()):
            copies = [text.splitlines()[i] for text in split.values()]
            self.assertEqual(copies.count(line), 1)
            self.assertEqual(sum('0xf1' in text and '0xf4' in text for text in copies), 1)
        for malformed in (SOURCE + '#include "extra.h"\n', SOURCE * 2, SOURCE.replace('kinp', 'other')):
            with self.assertRaises(ValueError):
                port_sources(malformed)

    def test_verify_union_and_fail_closed(self):
        decoded = SimpleNamespace(instructions=[
            SimpleNamespace(address=i, size=len(op), bytes=op)
            for i, op in [(0, b'\xec'), (1, b'\x66\xef'), (3, b'\xee'), (4, b'\xc3')]])
        spans = {b'sxbyte': [(0, 1), (3, 4)], b'sxword': [(1, 3)]}

        def compare(original, probe, symbol, invocation_ranges):
            invocation_ranges.extend(spans[probe])
            return 5, sum(b - a for a, b in spans[probe]), [], [], len(spans[probe])

        with tempfile.TemporaryDirectory() as tmp, \
                patch('compare_watcom_markers.compare', compare), \
                patch('compare_watcom_markers.decode', return_value=decoded):
            root = Path(tmp)
            (root / 'setxmode.c').write_text(SOURCE)
            commands = ['wcc386 setxmode.c /4r /s /or /bt=dos /fo=setxmode.obj > setxmode.log']
            stage_ports(root, root, commands)
            for name in ('sxbyte', 'sxword'):
                (root / (name + '.log')).write_text('0 warnings, 0 errors')
                (root / (name + '.obj')).write_bytes(name.encode())
                self.assertIn(f'wcc386 {name}.c /4r /s /or /bt=dos /fo={name}.obj > {name}.log', commands)
            self.assertEqual(measure_ports(root, root, b'base'), (5, 4, [(0, 1), (1, 3), (3, 4)], [], 3))
            for bad in ([(0, 1)], [(0, 1), (0, 1)], [(1, 3)], [(4, 5)], []):
                with self.subTest(bad=bad), patch.dict(spans, {b'sxbyte': bad}), self.assertRaises(ValueError):
                    measure_ports(root, root, b'base')
            (root / 'sxword.c').write_text(SOURCE)
            with self.assertRaisesRegex(ValueError, 'source'):
                measure_ports(root, root, b'base')
