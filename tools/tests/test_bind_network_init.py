"""The network object must already contain all four internal exit branches."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import bind_network_init as net


def compiler_output():
    code = bytearray(1972)
    code[292] = 0xc3
    code[301:303] = bytes.fromhex('7ef5')
    code[335:337] = bytes.fromhex('7cd3')
    code[1301:1308] = bytes.fromhex('5d5e5a595bc390')
    code[1350:1352] = bytes.fromhex('ebcd')
    code[1967:1972] = bytes.fromhex('e961fdffff')
    return bytes(code)


class NetworkSharedReturns(unittest.TestCase):
    def bind(self, code, fixes=()):
        bound = (code, {45: 0x1234}, {0: 0x4567}, {90: 0x12345})
        with patch.object(net, 'bind_switch_groups', return_value=bound) as group, \
                patch.object(net, 'read_fixups', return_value=fixes):
            result = net.bind(b'omf', loaded=True)
            group.assert_called_once_with(b'omf', base=0x4152a, loaded=True, tables=net.TABLES,
                                          data_targets=net.DATA, call_targets=net.CALLS)
            self.assertIs(result, bound)
            return result

    def test_all_five_publics_and_both_switch_tables_pass_through(self):
        code = compiler_output()
        self.assertEqual(self.bind(code)[0], code)
        self.assertEqual([start + size for start, size, _, _ in net.TABLES],
                         [24, 293, 337, 362, 1324])
        for symbol in ('initialize_ipx_', 'initialize_serial_network_'):
            self.assertNotIn(symbol, net.CALLS)

    def test_truncation_and_extra_code_fail(self):
        for code in (compiler_output()[:-1], compiler_output() + b'\x90'):
            with self.assertRaisesRegex(ValueError, 'extent'):
                self.bind(code)

    def test_displaced_returns_opcodes_and_padding_fail(self):
        for offset in (292, 301, 302, 335, 336, 1301, 1306, 1307, 1350, 1351, 1967, 1971):
            code = bytearray(compiler_output())
            code[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'return'):
                self.bind(bytes(code))

    def test_fixups_must_not_touch_a_shared_exit(self):
        for offset in (289, 300, 336, 1301, 1307, 1350, 1968):
            fix = SimpleNamespace(segment=1, offset=offset, width=4)
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'return'):
                self.bind(compiler_output(), [fix])
