import unittest
import verify_c_leaf as leaf

class CompareNanSlices(unittest.TestCase):
    def test_slices_cover_only_registered_native_ranges(self):
        expected={
            'compare_nan_left_save_':(0x01,0x06,0x00,0x05),
            'compare_nan_left_gate_':(0x0b,0x12,0x0b,0x12),
            'compare_nan_right_exp_':(0x18,0x1c,0x1f,0x23),
            'compare_nan_right_gate_':(0x21,0x28,0x29,0x30),
            'compare_nan_right_payload_':(0x2a,0x2e,0x32,0x36),
        }
        covered=set()
        for symbol,(a,b,lo,hi) in expected.items():
            self.assertEqual(leaf.LEAVES[symbol],(0x8ed3a+a,b-a))
            self.assertEqual(leaf.LEAF_CODE_SLICES[symbol],('compare_nan_pair_',lo,hi,58))
            self.assertFalse(covered.intersection(range(a,b)))
            covered.update(range(a,b))
        self.assertEqual(len(covered),27)
        self.assertEqual(leaf.FUNCTION_ADDRESSES['compare_nan_pair_'],0x6973a)
        self.assertEqual(leaf.LEAF_SECTION_BRANCHES['compare_nan_pair_'],(58,153,{
            0x0d:(b'\x75',0x1f,0x18),0x2b:(b'\x75',0x36,0x2e),0x34:(b'\x75',0x18,0x6b),
        }))

if __name__=='__main__':unittest.main()
