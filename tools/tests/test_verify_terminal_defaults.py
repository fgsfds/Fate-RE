"""Inventory and terminal defaults retain their real providers and field widths."""
from struct import pack
from unittest import TestCase
from unittest.mock import patch

from test_verify_c_leaf import fixture
from verify_terminal_defaults import CONSUMERS, DS, PUBLICS, SIZE, USES, check_consumer, verify


def consumer(name, addends, opcode=0xe4):
    code = b''.join(pack('<I', n) for n in addends)
    refs = b''.join(bytes([opcode, 4 * i, 0x16, 1, 1]) for i in range(len(addends)))
    return fixture(refs, code, external=name)


class TerminalDefaults(TestCase):
    def test_six_fields_one_array(self):
        offsets = [0, 4, 8, 12, 16, 20]
        check_consumer('telterm', consumer(b'_teleport_terminals', offsets))
        for bad in (offsets[:-1], offsets[::-1], offsets + [24], offsets[:-1] + [16]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check_consumer('telterm', consumer(b'_teleport_terminals', bad))
        for obj in (consumer(b'_terminal_x', offsets), consumer(b'_teleport_terminals', offsets, 0xa4)):
            with self.assertRaises(ValueError):
                check_consumer('telterm', obj)

    def test_animation_counter_alias(self):
        check_consumer('savboard', consumer(b'_animatecnt', [0]))
        for name, field in ((b'_restore_count', 0), (b'_animatecnt', 4), (b'_main_finished', 0)):
            with self.subTest(name=name, field=field), self.assertRaises(ValueError):
                check_consumer('savboard', consumer(name, [field]))

    @patch('verify_terminal_defaults.verify_scalars')
    @patch('verify_terminal_defaults.read_le_fixups')
    def test_le_references_include_field_offsets_and_multiplicity(self, read, scalars):
        base = 0x80000 + DS
        addresses = [base + dict(PUBLICS)[name] for name, count in USES.items() for _ in range(count)]
        addresses.extend(base + 112 + n for n in range(0, 24, 4))
        self.assertEqual((len(PUBLICS), len(addresses), len(CONSUMERS['telterm'])), (11, 56, 6))
        targets = dict(enumerate(addresses))
        read.return_value = {'pointers': {**targets, 99: base + SIZE}}
        self.assertIs(verify(b'', b''), scalars.return_value)
        for bad in ({**targets, 55: base + 112}, {**targets, 1: base + 10}, {**targets, 100: base},
                    dict(enumerate(addresses[:-1]))):
            read.return_value = {'pointers': bad}
            with self.assertRaisesRegex(ValueError, 'inventory references'):
                verify(b'', b'')
