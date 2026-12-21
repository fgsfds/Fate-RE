from pathlib import Path
import unittest


class FpuSingleArithmeticAbiTests(unittest.TestCase):
    def test_reverse_operations_swap_extended_operand_addresses(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'src/runtime/fpu_single_arithmetic.c').read_text()
        frame = (root / 'src/runtime/emuframe.h').read_text()
        self.assertNotIn('lea edx', frame)
        self.assertNotIn('x87_right', source)
        for op, helper in (('sub', 'subtract_extended_for_single'),
                           ('div', 'divide_extended_for_single')):
            for suffix, left, right in (('', 'X87_SLOT(slot)', 'X87_TEMP'),
                                        ('r', 'X87_TEMP', 'X87_SLOT(slot)')):
                routine = f'f{op}{suffix}_m32real'
                with self.subTest(routine=routine):
                    self.assertIn(f'#pragma aux {routine} parm [edi] aborts', source)
                    start = source.index(f'void {routine}(unsigned slot)\n{{')
                    body = source[start:source.index('\n}', start)]
                    order = [body.index(line) for line in (
                        f'left = x87_left({left});',
                        f'right = {right};',
                        'destination = X87_SLOT(slot);',
                        f'{helper}(left, right, destination);',
                    )]
                    self.assertEqual(order, sorted(order))

    def test_register_arithmetic_uses_both_decoder_parameters(self):
        root = Path(__file__).resolve().parents[2]
        source = (root / 'src/runtime/fpu_register_handlers.c').read_text()
        for op in ('add', 'mul', 'sub', 'subr', 'div', 'divr'):
            with self.subTest(op=op):
                name = 'f' + op + '_sti_st0'
                self.assertIn(f'#pragma aux {name} parm [edi] [esi] aborts', source)
                body = source.split(f'void {name}(', 1)[1].split('}', 1)[0]
                left, right = ('slot', 'source_slot') if op.endswith('r') else ('source_slot', 'slot')
                self.assertIn(f'left = x87_left(X87_SLOT({left}));', body)
                self.assertIn(f'right = X87_SLOT({right});', body)
                self.assertIn('destination = X87_SLOT(source_slot);', body)


if __name__ == '__main__':
    unittest.main()
