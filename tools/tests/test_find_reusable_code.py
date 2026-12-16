"""Instruction-window safety checks for the reuse search."""
import unittest

from find_reusable_code import instruction_windows


class InstructionWindowTests(unittest.TestCase):
    def test_excludes_control_flow_and_relocations(self):
        code = bytes.fromhex('31c9 31d2 6655 cd10 665d eb00 90 c3')
        windows = list(instruction_windows(code, {4, 5}, 2, 16))
        self.assertTrue(any(start == 0 and end == 4 for start, end, _ in windows))
        self.assertTrue(all(not (start <= 4 < end) for start, end, _ in windows))
        self.assertTrue(all(not (start < 12 and end > 10) for start, end, _ in windows))

    def test_respects_instruction_and_size_bounds(self):
        code = bytes.fromhex('b801000000 31c9 90 c3')
        windows = list(instruction_windows(code, set(), 3, 7))
        self.assertTrue(any(start == 0 and end == 7 for start, end, _ in windows))
        self.assertTrue(all(3 <= end - start <= 7 for start, end, _ in windows))
        self.assertTrue(all(start != 1 for start, _, _ in windows))


if __name__ == '__main__':
    unittest.main()
