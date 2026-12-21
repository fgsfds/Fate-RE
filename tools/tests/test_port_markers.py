import unittest
from types import SimpleNamespace
from unittest.mock import patch

from measure_port_markers import verify_mode_x


class PortMarkers(unittest.TestCase):
    def setUp(self):
        stream = [b'\xec'] * 13 + [b'\xee'] * 15 + [b'\x66\xef'] * 92 + [b'\xc3']
        self.instructions = []
        address = 0
        for op in stream:
            name = {b'\xec': 'in', b'\xc3': 'ret'}.get(op, 'out')
            self.instructions.append(SimpleNamespace(
                address=address, size=len(op), bytes=op, mnemonic=name))
            address += len(op)
        self.reads = [(i, i + 1) for i in range(13)]
        decoder = patch('measure_port_markers.decode', return_value=SimpleNamespace(
            instructions=self.instructions))
        decoder.start()
        self.addCleanup(decoder.stop)

    def test_marks_each_input_once(self):
        verify_mode_x(b'base', self.reads)
        for bad in (self.reads[1:], self.reads + [(0, 1)], self.reads + [(13, 14)],
                    self.reads + [(28, 30)], [(0, 2)] + self.reads[2:]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'byte reads'):
                verify_mode_x(b'base', bad)

    def test_wrong_output_width(self):
        self.instructions[-2].bytes = b'\xee'
        with self.assertRaisesRegex(ValueError, 'port sequence'):
            verify_mode_x(b'base', self.reads)
