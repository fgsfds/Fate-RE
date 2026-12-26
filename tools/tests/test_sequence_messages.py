"""OMF diagnostics stay tied to their named CODE consumers and actual LE targets."""
from unittest import TestCase
from unittest.mock import patch

from test_verify_c_leaf import fixture
from verify_sequence_messages import CONSUMERS, DS, PUBLICS, SIZE, check_consumer, verify


def consumer(fix='e4 00 16 01 01', code=bytes(4), name=b'_start_sequence_overflow_text'):
    return fixture(bytes.fromhex(fix), code, external=name)


class SequenceMessages(TestCase):
    def test_external_in_flat_code(self):
        check_consumer('startseq', consumer())

    def test_symbol_consumer_and_class(self):
        for obj in (consumer(name=b'_pan_overflow'), consumer(name=b'_unknown'),
                    consumer(code=b'\x01\0\0\0'), consumer('a4 00 16 01 01'),
                    consumer('e4 00 16 01 01 e4 04 16 01 01', bytes(8)),
                    consumer('e4 00 12 01 01 01 00 00 00')):
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                check_consumer('startseq', obj)

    def test_public_boundaries_and_unique_consumers(self):
        names = [n for group in CONSUMERS.values() for n in group]
        self.assertEqual((len(CONSUMERS), len(names), len(set(names))), (8, 10, 10))
        self.assertEqual(CONSUMERS['sprmake'], ('_sprite_event_overflow_text',
                                                '_record_icon_error', '_record_type_error'))
        self.assertEqual([offset for _, offset in PUBLICS],
                         [0, 36, 84, 132, 168, 204, 240, 276, 316, 352])

    @patch('verify_sequence_messages.verify_scalars')
    @patch('verify_sequence_messages.read_le_fixups')
    def test_targets_cannot_be_missing_duplicated_or_in_padding(self, read, scalars):
        targets = {i: 0x80000 + DS + offset for i, (_, offset) in enumerate(PUBLICS)}
        read.return_value = {'pointers': {**targets, 99: 0x80000 + DS + SIZE}}
        self.assertIs(verify(b'', b''), scalars.return_value)
        for invalid in ({i: v for i, v in targets.items() if i},
                        {**targets, 10: targets[0]}, {**targets, 0: targets[1]},
                        {**targets, 0: targets[1] - 1}):
            read.return_value = {'pointers': invalid}
            with self.assertRaisesRegex(ValueError, 'exactly one reference'):
                verify(b'', b'')
