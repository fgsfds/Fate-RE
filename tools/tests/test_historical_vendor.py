import argparse
import unittest
from unittest.mock import patch

import historical_vendor as vendor
from research_historical_vendor import positions, generate_vendor


class HistoricalVendorTests(unittest.TestCase):
    def test_source_only_code_keeps_font_data_and_skips_all_vendor_code(self):
        import build_object_images as images
        parser = argparse.ArgumentParser()
        images.add_code_option(parser)
        self.assertIsNone(parser.parse_args([]).precompiled_code)
        self.assertTrue(parser.parse_args(['--precompiled-code']).precompiled_code)
        args = parser.parse_args(['--no-precompiled-code'])
        self.assertFalse(args.precompiled_code)
        code = b'x' * images.CODE_SIZE
        data = b'y' * images.DATA_SIZE
        with patch.object(images, 'code_images', return_value=[(images.CODE_RAW, code)]) as compiler, \
             patch.object(images, 'data_images', return_value=[(images.DATA_RAW, data)]) as initialized, \
             patch.object(images.Path, 'read_bytes', side_effect=AssertionError('unexpected archive read')), \
             patch.object(vendor, 'bind_members', side_effect=AssertionError('unexpected library binding')):
            self.assertEqual(images.build('objects', 'asm', b'fonts'), (code, data))
            compiler.assert_called_once_with('objects', 'asm')
            initialized.assert_called_once_with('objects', 'asm', b'fonts')
            compiler.reset_mock()
            initialized.reset_mock()
            result = images.build('objects', 'asm', b'fonts', precompiled_code=args.precompiled_code)
        self.assertEqual(result, (code, data))
        compiler.assert_called_once_with('objects', 'asm')
        initialized.assert_called_once_with('objects', 'asm', b'fonts')

    def test_precompiled_comparison_requires_an_explicit_request(self):
        import build_object_images as images
        for selection in [dict(precompiled_code=True), dict(runtime_library=b'crt'),
                          dict(vendor_libraries={'math': b'archive'})]:
            with self.subTest(selection=selection), patch.object(
                    images.Path, 'read_bytes', side_effect=FileNotFoundError('comparison archive')):
                with self.assertRaisesRegex(FileNotFoundError, 'comparison archive'):
                    images.build(None, None, None, **selection)

    def test_source_only_code_rejects_explicit_vendor_selections(self):
        from build_object_images import build
        for selection in [dict(runtime_library=b''), dict(vendor_libraries={'math': b'archive'})]:
            with self.subTest(selection=selection), self.assertRaisesRegex(ValueError, 'no-precompiled-code'):
                build(None, None, None, precompiled_code=False, **selection)

    def test_all_vendor_owners_follow_current_assembly(self):
        from build_object_images import read_inventory
        from sync_historical_crt_owners import sync_owners
        assembly = read_inventory('matching-assembly')
        for kind in vendor.PACKAGES:
            with self.subTest(kind=kind):
                rows = vendor.inventory(kind)
                self.assertEqual(sync_owners(rows, assembly), rows)

    def test_pins_and_disjoint_ownership(self):
        from historical_crt import inventory as crt_inventory
        used = positions(crt_inventory())
        for kind, expected in [('graphics', 2250), ('math', 593)]:
            rows = vendor.inventory(kind)
            selected = positions(rows)
            self.assertEqual(len(selected), expected)
            self.assertFalse(used & selected)
            self.assertEqual(vendor.report(kind)['source_credit_bytes'], 0)
            used.update(selected)

    def test_reject_unpinned_inputs(self):
        for kind in vendor.PACKAGES:
            with self.assertRaisesRegex(ValueError, 'hash'):
                vendor.bind_members(kind, b'not a library')
            with self.assertRaisesRegex(ValueError, 'Unexpected reference'):
                generate_vendor(kind, b'bad', b'bad', {})

    def test_unknown_inventory(self):
        with self.assertRaises(ValueError):
            vendor.inventory('unknown')


if __name__ == '__main__':
    unittest.main()
