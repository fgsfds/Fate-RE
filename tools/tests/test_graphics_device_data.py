import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import graphics_device_data as graphics


class GraphicsDeviceDataTests(unittest.TestCase):
    def test_link_checks_decoded_table_and_callback_count(self):
        import build_object_images as images
        payload = b'graphics data'
        row = dict(object='gfxcgat.obj', raw_offset='0x1234', bytes=len(payload),
                   object_sha256='different metadata', le_targets=1,
                   payload_sha256=sha256(payload).hexdigest())
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'gfxcgat.obj').write_bytes(b'host-specific metadata')
            with patch.object(images, 'read_inventory', return_value=[row]), \
                 patch.object(images, 'load_fonts', return_value=[]), \
                 patch.object(graphics, 'bind_table', return_value=(payload, {0: 123})) as bind:
                self.assertEqual(list(images.data_images(path, path, b'')), [(0x1234, payload)])
                bind.return_value = (payload, {})
                with self.assertRaises(ValueError):
                    list(images.data_images(path, path, b''))
                bind.return_value = (b'changed data', {0: 123})
                with self.assertRaises(ValueError):
                    list(images.data_images(path, path, b''))

    def setUp(self):
        self.segment = {'cls': 'DATA', 'data': bytes(80)}
        self.fix = SimpleNamespace(segment=1, width=4, location=9, relative=False,
                                   frame=(1, 2), target=(2, 1), displacement=0, offset=0)

    def bind(self, fixups, externals):
        with patch.object(graphics, 'read_object', return_value=([None, self.segment],
                                                                [(1, 0, '_graphics_hercules_device')])), \
             patch.object(graphics, 'read_fixups', return_value=fixups), \
             patch.object(graphics, 'read_externals', return_value=externals):
            return graphics.bind_table('gfxherc.obj', b'object')

    def test_callback_is_bound_to_code_relative_offset(self):
        data, targets = self.bind([self.fix], [None, 'gfx_cb_70293_'])
        self.assertEqual(data[:4], (0x60293).to_bytes(4, 'little'))
        self.assertEqual(targets, {0: 0x70293})

    def test_rejects_unsupported_and_duplicate_fixups(self):
        for fixups, names in (([self.fix, self.fix], [None, 'gfx_cb_70293_']),
                              ([self.fix], [None, 'unknown'])):
            with self.assertRaises(ValueError):
                self.bind(fixups, names)
        self.fix.relative = True
        with self.assertRaises(ValueError):
            self.bind([self.fix], [None, 'gfx_cb_70293_'])
