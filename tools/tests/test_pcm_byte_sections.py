"""The complete PCM matrix must retain its OMF boundaries and typed fixups."""
from hashlib import sha256
import unittest
from unittest.mock import patch

import pcm_byte_layout as pcm
from test_match_objects import record
from verify_c_leaf import context_record_digest, context_records, parsed_leaf_object


def fixture(*, wrong=None):
    """Use synthetic data, with independent fields per function and no game code."""
    raw = bytearray(bytes(pcm.TABLE_SIZE) + b'\x90' * pcm.SIZE)
    names = list(pcm.EXTERNALS)
    if wrong == 'declaration':
        names[1], names[2] = names[2], names[1]
    blob = record(0x96, b'\x05_TEXT\x04CODE\x06DGROUP\x04FLAT')
    blob += record(0x99, b'\x69' + len(raw).to_bytes(4, 'little') + b'\x01\x02\x00')
    blob += record(0x9a, b'\x03') + record(0x9a, b'\x04')
    blob += record(0x8c, b''.join(bytes([len(n)]) + n.encode() + b'\0' for n in names[1:]))
    table = b'_audio_input_dispatch'
    blob += record(0x91, b'\0\1' + bytes([len(table)]) + table + bytes(5))
    fields = [(4 * i, i + 1) for i in range(len(pcm.PUBLICS))]
    for name, (start, _, _) in pcm.OWNERS.items():
        label = name.encode()
        pos = pcm.TABLE_SIZE + start + int(wrong == 'offset' and start == 0)
        if wrong != 'missing public' or start:
            blob += record(0x91, b'\0\1' + bytes([len(label)]) + label + pos.to_bytes(4, 'little') + b'\0')
        targets = [1, 2]
        if name.startswith('resample_'):
            targets.extend((3, 4))
        if '_scaled_' in name:
            targets.append(5)
            if '_to_stereo_' in name:
                targets.append(6)
        for index, target in enumerate(targets):
            site = pcm.TABLE_SIZE + start + 2 + 4*index
            fields.append((site, len(pcm.PUBLICS) + target))
            raw[site:site+4] = bytes(4)
    if wrong == 'extra public':
        blob += record(0x91, b'\0\1\x05extra' + bytes(5))
    if wrong == 'missing field':
        fields.pop()
    if wrong == 'code':
        raw[-1] ^= 1
    if wrong == 'addend':
        raw[fields[0][0]] = 1
    if wrong == 'order':
        fields[0], fields[1] = fields[1], fields[0]
    start = 0
    while start < len(raw):
        end = min(start + 900, len(raw))
        while any(site < end < site + 4 for site, _ in fields):
            end -= 1
        blob += record(0xa1, b'\1' + start.to_bytes(4, 'little') + raw[start:end])
        encoded = bytearray()
        for site, target in fields:
            if not start <= site < end:
                continue
            frame, tag = 2, 0xe4
            if site == pcm.TABLE_SIZE + 2:
                if wrong == 'target':
                    target = 2
                elif wrong == 'frame':
                    frame = 1
                elif wrong == 'relative':
                    tag = 0xa4
            off = site - start
            encoded += bytes((tag | (off >> 8), off & 255, 0x16, frame))
            if target > 127:
                encoded.append(0x80 | (target >> 8))
            encoded.append(target & 255)
        blob += record(0x9d, encoded)
        start = end
    if wrong == 'bss':
        blob += record(0x99, b'\x69\x01\x00\x00\x00\x01\x02\x00')
    return blob


class MixerObject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blob = fixture()
        segments, _, names, groups, fields = parsed_leaf_object(cls.blob)
        cls.code = sha256(segments[1]['data']).hexdigest()
        cls.records = context_record_digest(context_records(names, groups, fields))

    def setUp(self):
        signatures = patch.multiple(pcm, CODE_SHA256=self.code, RECORD_SHA256=self.records)
        signatures.start()
        self.addCleanup(signatures.stop)

    def test_all_functions_have_one_contiguous_extent(self):
        self.assertEqual(len(pcm.OWNERS), 128)
        pcm.verify_context(self.blob)

    def test_moved_missing_or_additional_public_is_rejected(self):
        for wrong in ('offset', 'missing public', 'extra public'):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                pcm.verify_context(fixture(wrong=wrong))

    def test_unexpected_code_addend_or_storage_is_rejected(self):
        for wrong in ('code', 'addend', 'bss'):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                pcm.verify_context(fixture(wrong=wrong))

    def test_all_symbolic_operands_are_pinned_in_order(self):
        for wrong in ('declaration', 'missing field', 'order', 'target', 'frame', 'relative'):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                pcm.verify_context(fixture(wrong=wrong))

    def test_gaps_and_overlaps_are_rejected(self):
        name = pcm.PUBLICS[1]
        start, size, address = pcm.OWNERS[name]
        for delta in (-1, 1):
            with patch.dict(pcm.OWNERS, {name: (start + delta, size, address)}), self.assertRaises(ValueError):
                pcm.verify_context(self.blob)


if __name__ == '__main__':
    unittest.main()
