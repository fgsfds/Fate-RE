from pathlib import Path
import unittest


class FpuWordMemoryAbiTests(unittest.TestCase):
    def test_rounding_mode_uses_distinct_full_edx_carrier(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'src/runtime/fpu_word_memory_m16_restore.c').read_text()
        self.assertRegex(
            source,
            r'RegisterWord set_integer_rounding_control\(void\);\s*'
            r'#pragma aux set_integer_rounding_control =[\s\S]*?value \[edx\]',
        )
        self.assertRegex(
            source,
            r'extern void round_to_integer_with_control\(RegisterWord address,\s*'
            r'RegisterWord rounding_control\);\s*'
            r'#pragma aux round_to_integer_with_control "round_to_integer" '
            r'parm \[eax\] \[edx\]',
        )
        self.assertIn(
            'round_to_integer_with_control(address, rounding_control);', source
        )


if __name__ == '__main__':
    unittest.main()