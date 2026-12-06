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

    def test_nonpopping_integer_store_preserves_extended_temporary(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'src/runtime/fpu_integer_memory.c').read_text()
        self.assertRegex(
            source,
            r'#pragma aux save_extended_integer_state =\s*'
            r'[\s\S]*?"push dword ptr \[ebx\]"[\s\S]*?'
            r'"push dword ptr \[ebx\+4\]"[\s\S]*?'
            r'"push dword ptr \[ebx\+6\]"',
        )
        self.assertRegex(
            source,
            r'#pragma aux restore_extended_integer_state =\s*'
            r'[\s\S]*?"pop dword ptr \[ebx\+6\]"[\s\S]*?'
            r'"pop dword ptr \[ebx\+4\]"[\s\S]*?'
            r'"pop dword ptr \[ebx\]"',
        )
        self.assertIn('save_extended_integer_state();', source)
        self.assertIn('restore_extended_integer_state();', source)


if __name__ == '__main__':
    unittest.main()
