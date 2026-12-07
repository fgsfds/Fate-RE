import unittest

import verify_assembly_suite as assembly
import verify_c_leaf as leaf
import verify_c_suite as suite


class AudioStopCSlices(unittest.TestCase):
    def test_native_stores_are_sliced_from_the_stop_service(self):
        expected_c = {
            'audio_stop_control_stores_': (0x8c0a9, 14,
                                          ('audio_stop_set_control_', 0, 14, 15)),
            'audio_stop_selector_stores_': (0x8c0bb, 10,
                                            ('audio_stop_set_selector_', 0, 10, 11)),
        }
        for symbol, (address, size, code_slice) in expected_c.items():
            with self.subTest(symbol=symbol):
                self.assertEqual(leaf.LEAVES[symbol], (address, size))
                self.assertEqual(leaf.LEAF_CODE_SLICES[symbol], code_slice)
                self.assertEqual(suite.OBJECT_NAMES[symbol], 'astopcs')

        expected_asm = {
            'stop_real_mode_audio_service_retained_0':
                (0x66a98, 17, {0x0d: 0x96ba0}, (0x0d,)),
            'stop_real_mode_audio_service_retained_1f':
                (0x66ab7, 4, {}, ()),
            'stop_real_mode_audio_service_retained_2d':
                (0x66ac5, 32, {0x0d: 0x96ba0}, (0x0d,)),
        }
        rows = {row[0]: row for row in assembly.ROUTINES
                if row[0].startswith('stop_real_mode_audio_service_retained_')}
        self.assertEqual(set(rows), set(expected_asm))
        for symbol, (address, size, fixups, data_sites) in expected_asm.items():
            with self.subTest(symbol=symbol):
                row = rows[symbol]
                self.assertEqual((row[3], row[4], row[5]), (address, size, fixups))
                self.assertEqual(assembly.DATA_POINTER_SITES[symbol], data_sites)
