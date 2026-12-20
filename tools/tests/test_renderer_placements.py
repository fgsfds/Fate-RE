"""Relocation-aware renderer placement checks."""
from struct import pack
import unittest

from renderer_placements import compare_loaded


class RendererCalls(unittest.TestCase):
    def test_only_a_declared_terminal_jump_can_share_an_epilogue(self):
        def jump(start):
            return b'\xe9' + pack('<i', 0x6000 - start - 5)

        original = jump(0x5000)
        source = b'\x50' + jump(0x3001)

        def compare(blob=source, end=0x6000, expected=original):
            compare_loaded(expected, 0x5000, blob, 0x3000, 1, {2: 0x6000}, shared_exit=end)

        compare()
        for end in (None, 0x6001):
            with self.assertRaises(AssertionError):
                compare(end=end)
        with self.assertRaises(AssertionError):
            compare(blob=source + b'\x90')
        with self.assertRaises(AssertionError):
            compare(expected=jump(0x5001))
        with self.assertRaises(AssertionError):
            compare(blob=b'\x50' + jump(0x3000))
        with self.assertRaises(AssertionError):
            compare_loaded(source[3:], 0x5002, source, 0x3000, 3, {2: 0x6000}, shared_exit=0x6000)

    def test_relocated_calls_inside_a_run(self):
        def body(start):
            return (b'\x50\xe8' + pack('<i', 0x6000 - start - 6) +
                    b'\x58\xe8' + pack('<i', 0x4000 - start - 12) + b'\x90')

        original = body(0x5000)
        rebound = b'\x90' + body(0x3001)
        fields = {9: 0x4000, 3: 0x6000}

        def compare(data=rebound, expected=original, targets=fields):
            compare_loaded(expected, 0x5000, data, 0x3000, 1, targets)

        compare()
        for i in range(len(original)):
            bad = bytearray(rebound)
            bad[1 + i] ^= 1
            with self.assertRaises(AssertionError, msg=i):
                compare(bad)
            bad = bytearray(original)
            bad[i] ^= 1
            with self.assertRaises(AssertionError, msg=i):
                compare(expected=bad)
        with self.assertRaises(AssertionError):
            compare(targets={3: 0x6001, 9: 0x4000})
        with self.assertRaises(AssertionError):
            compare(expected=original[:5])
        with self.assertRaises(AssertionError):
            compare(targets={3: 0x6000})


if __name__ == '__main__':
    unittest.main()
