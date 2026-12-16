import unittest

from omf_identity import content_digest


def record(kind, payload):
    head = bytes([kind]) + (len(payload) + 1).to_bytes(2, 'little') + payload
    return head + bytes([-sum(head) & 255])


class OmfIdentityTests(unittest.TestCase):
    def test_only_timestamp_is_ignored(self):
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
