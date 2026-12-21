from pathlib import Path
import unittest


class FpuSingleArithmeticAbiTests(unittest.TestCase):
    def test_reverse_operations_swap_extended_operand_addresses(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'src/runtime/fpu_single_arithmetic.c').read_text()
        frame = (root / 'src/runtime/emuframe.h').read_text()
        self.assertIn('#pragma aux x87_right = "lea edx,[ebp+edi+1ch]" value [edx]', frame)
        self.assertIn('#pragma aux x87_top_slot = "" parm [edi] value [edi]', frame)
        for op, helper in (('sub', 'subtract_extended_for_single'),
                           ('div', 'divide_extended_for_single')):
            for suffix, left, right in (('', 'X87_SLOT(slot)', 'X87_TEMP'),
                                        ('r', 'X87_TEMP', 'x87_right()')):
                routine = f'f{op}{suffix}_m32real'
                with self.subTest(routine=routine):
                    self.assertIn(f'#pragma aux {routine} parm [edi] aborts', source)
                    start = source.index(f'void {routine}(unsigned slot)\n{{')
                    body = source[start:source.index('\n}', start)]
                    order = [body.index(line) for line in (
                        f'left = x87_left({left});',
                        f'right = {right};',
                        'destination = X87_SLOT(x87_top_slot(slot));',
                        f'{helper}(left, right, destination);',
                    )]
                    self.assertEqual(order, sorted(order))


if __name__ == '__main__':
    unittest.main()
