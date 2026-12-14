"""Configuration consumers must share the tables and retain the two interior key references."""
from struct import pack
from unittest import TestCase
from unittest.mock import patch

from test_match_objects import record
from test_verify_c_leaf import fixture
from verify_interaction_configuration import (
    CONSUMERS, DATA_OFFSETS, DS, PUBLICS, SIZE, USES, check_consumer, verify,
)


def consumer(bindings):
    names = list(dict.fromkeys(name for name, _ in bindings))
    code = b''.join(pack('<I', addend) for _, addend in bindings)
    refs = b''.join(bytes((0xe4, i * 4, 0x16, 1, names.index(name) + 1))
                    for i, (name, _) in enumerate(bindings))
    externals = b''.join(bytes([len(name)]) + name.encode('ascii') + b'\0' for name in names)
    return fixture(refs, code).replace(record(0x8c, b'\x06global\0'), record(0x8c, externals))


class Configuration(TestCase):
    def test_replay_controls_are_distinct_array_elements(self):
        bindings = CONSUMERS['playrec']
        check_consumer('playrec', consumer(bindings))
        self.assertEqual([offset for name, offset in bindings if name == '_session_key_bindings'], [15, 14])
        for bad in (14, 16, 0):
            altered = [('_session_key_bindings', bad) if offset == 15 else (name, offset)
                       for name, offset in bindings]
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'bindings'):
                check_consumer('playrec', consumer(altered))

    def test_status_mask_and_aliases(self):
        check_consumer('sprview', consumer([('_frame_status_mask', 0)]))
        for name, offset in (('_frame_status_mask', 11), ('_frame_recording_mode', 0)):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'bindings'):
                check_consumer('sprview', consumer([(name, offset)]))
        with patch.dict(DATA_OFFSETS, {'_copied_mask': DS + 223}):
            with self.assertRaisesRegex(ValueError, 'alias'):
                check_consumer('sprview', consumer([('_frame_status_mask', 0), ('_copied_mask', 0)]))

    @patch('verify_interaction_configuration.verify_scalars')
    @patch('verify_interaction_configuration.read_le_fixups')
    def test_references_and_public_offsets(self, read, scalars):
        base = 0x80000 + DS
        addresses = [base + dict(PUBLICS)[name] for name, count in USES.items() for _ in range(count)]
        addresses.extend([base + 190, base + 191])
        self.assertEqual((len(PUBLICS), len(addresses), sum(map(len, CONSUMERS.values()))), (28, 140, 34))
        targets = dict(enumerate(addresses))
        read.return_value = {'pointers': {**targets, 140: base + SIZE, 141: base - 1}}
        self.assertIs(verify(b'', b''), scalars.return_value)
        with patch.dict(DATA_OFFSETS, {'_session_key_bindings': DS + 190}):
            with self.assertRaisesRegex(ValueError, 'public offset'):
                verify(b'', b'')
        for bad in ({**targets, 139: base + 190}, {**targets, 138: base + 176},
                    {**targets, 140: base}, dict(enumerate(addresses[:-1]))):
            read.return_value = {'pointers': bad}
            with self.assertRaisesRegex(ValueError, 'configuration references'):
                verify(b'', b'')
