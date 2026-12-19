"""Read the 80386 MetaWare OMF dialect used by historical Watcom libraries."""


def record_features(blob):
    """Identify dialect markers and iterated data at record boundaries."""
    cursor, metaware, iterated = 0, False, False
    while cursor < len(blob):
        if cursor + 3 > len(blob):
            raise ValueError('Truncated OMF record')
        kind = blob[cursor]
        length = int.from_bytes(blob[cursor + 1:cursor + 3], 'little')
        end = cursor + 3 + length
        if length < 1 or end > len(blob):
            raise ValueError('Truncated OMF record')
        metaware |= kind == 0x88 and blob[cursor + 3:end - 1] == b'\x80\xaa80386'
        iterated |= kind in (0xa2, 0xa3)
        cursor = end
    return metaware, iterated


def extended_records(blob):
    """Convert 16-bit record tags carrying 32-bit offsets for the OMF reader.

    The original bytes must be retained for fixup decoding and provenance.
    """
    cursor, extended, result = 0, False, bytearray()
    while cursor < len(blob):
        if cursor + 3 > len(blob):
            raise ValueError('Truncated MetaWare record')
        kind = blob[cursor]
        length = int.from_bytes(blob[cursor + 1:cursor + 3], 'little')
        end = cursor + 3 + length
        if length < 1 or end > len(blob):
            raise ValueError('Truncated MetaWare record')
        if blob[end - 1] and sum(blob[cursor:end]) & 255:
            raise ValueError('Invalid MetaWare checksum')
        data = blob[cursor + 3:end - 1]
        if kind == 0x88 and data == b'\x80\xaa80386':
            extended = True
        if extended and kind in (0xa2, 0xa3):
            raise ValueError('MetaWare iterated data is not supported by this adapter')
        tag = {0x98: 0x99, 0x90: 0x91, 0xa0: 0xa1}.get(kind, kind)
        if extended and tag != kind:
            result.extend(bytes([tag]) + length.to_bytes(2, 'little') + data + b'\0')
        else:
            result.extend(blob[cursor:end])
        cursor = end
    if not extended:
        raise ValueError('Missing MetaWare 80386 marker')
    return bytes(result)
