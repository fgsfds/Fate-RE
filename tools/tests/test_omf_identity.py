import unittest

from omf_identity import content_digest


def record(kind, payload):
    head = bytes([kind]) + (len(payload) + 1).to_bytes(2, 'little') + payload
    return head + bytes([-sum(head) & 255])


class OmfIdentityTests(unittest.TestCase):
    def test_timestamp_keeps_source_path_and_data(self):
        def obj(stamp, name=b'file.c', data=b'abc'):
            return record(0x88, b'\x80\xe9' + stamp + name) + record(0xa0, data)
        first = obj(b'1234')
        self.assertEqual(content_digest(first), content_digest(obj(b'5678')))
        self.assertNotEqual(content_digest(first), content_digest(obj(b'1234', b'other.c')))
        self.assertNotEqual(content_digest(first), content_digest(obj(b'1234', data=b'abd')))

    def test_rejects_invalid_records_and_timestamp_checksum(self):
        valid = record(0x88, b'\x80\xe91234')
        for blob in (b'\x88', b'\x88\xff\xff', valid[:-1] + bytes([valid[-1] ^ 1])):
            with self.assertRaises(ValueError):
                content_digest(blob)

    def test_split_externals_keep_order_and_type_indices(self):
        first, second = b'\x03one\x00', b'\x03two\x80\x81'
        public = record(0x91, b'\x01\x04\x03pub\x00\x00\x00\x00\x00')
        data = record(0xa1, b'\x04\x00\x00\x00\x00value')
        a, b = record(0x8c, first), record(0x8c, second)
        joined = public + record(0x8c, first + second)
        split = a + public + b
        self.assertEqual(content_digest(joined), content_digest(split))
        self.assertEqual(content_digest(joined + data), content_digest(split + data))
        for altered in (b + public + a, a + public + record(0x8c, b'\x03two\x00'),
                        a + public + record(0x8c, b'\x03new\x80\x81'),
                        a + public + b + b, a + b + public, a + data + public + b,
                        split + record(0xa1, b'\x04\x00\x00\x00\x00other')):
            with self.subTest(altered=altered):
                self.assertNotEqual(content_digest(altered), content_digest(joined))
                self.assertNotEqual(content_digest(altered), content_digest(joined + data))

    def test_external_boundaries_preserve_public_order_and_fixups(self):
        one, two = b'\x01A\0', b'\x01B\0'
        a, b = record(0x8c, one), record(0x8c, two)
        pub = b'\x01\x04\x01'
        p, q = (record(0x91, pub + name + bytes(5)) for name in (b'x', b'y'))
        expected = content_digest(p + q + record(0x8c, one + two))
        self.assertEqual(content_digest(a + p + q + b), expected)
        self.assertNotEqual(content_digest(a + q + p + b), expected)
        for kind in (0x88, 0x9d, 0xa1, 0xb4):
            barrier = record(kind, b'abc')
            self.assertNotEqual(content_digest(a + p + barrier + b),
                                content_digest(p + barrier + record(0x8c, one + two)))

    def test_split_externals_are_validated_before_joining(self):
        first = record(0x8c, b'\x03one\x00')
        second = record(0x8c, b'\x03two\x00')
        for broken in (first[:-1] + bytes([first[-1] ^ 1]), record(0x8c, b''),
                       record(0x8c, b'\x03on'), record(0x8c, b'\x03one\x80')):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                content_digest(broken + second)
