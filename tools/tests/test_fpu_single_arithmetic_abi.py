from pathlib import Path
import unittest


class FpuSingleArithmeticAbiTests(unittest.TestCase):
    def test_reverse_operations_swap_extended_operand_addresses(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'src/runtime/fpu_single_arithmetic.c').read_text()
        for routine, helper in (
            ('fsubr_m32real', 'subtract_extended_for_single'),
            ('fdivr_m32real', 'divide_extended_for_single'),
        ):
            start = source.index(f'void {routine}(void)')
            body_start = source.index('{', start)
            body_end = source.index('\n}', body_start)
            body = source[body_start:body_end]
            self.assertLess(
                body.index('left = single_scratch_address_eax();'),
                body.index('right = single_top_address_edx();'),
            )
            self.assertIn(f'{helper}(left, right, destination);', body)


if __name__ == '__main__':
    unittest.main()
