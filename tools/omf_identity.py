"""Compare OMF objects while ignoring Watcom's source timestamp comment."""
from hashlib import sha256


def content_digest(blob):
    """Hash every record byte except the source timestamp and its checksum."""
    data = bytearray(blob)
    pos = 0
    while pos < len(data):
        if pos + 3 > len(data):
            raise ValueError('Truncated OMF record header')
        size = int.from_bytes(data[pos + 1:pos + 3], 'little')
        end = pos + 3 + size
        if size < 1 or end > len(data):
            raise ValueError('Invalid OMF record size')
        # COMENT, attribute 0x80, Watcom source timestamp class 0xe9.
        # The separate empty 0xe9 comment is retained unchanged.
        if data[pos] == 0x88 and size >= 7 and data[pos+3:pos+5] == b'\x80\xe9':
            if sum(data[pos:end]) & 255:
                raise ValueError('Invalid OMF timestamp checksum')
            data[pos+5:pos+9] = bytes(4)
            data[end-1] = (-sum(data[pos:end-1])) & 255
        pos = end
    return sha256(data).hexdigest()
