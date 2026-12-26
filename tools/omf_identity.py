"""Compare Watcom objects independently of source times and EXTDEF batching."""
from hashlib import sha256

from omf_fixups import Reader


def records(blob):
    pos = 0
    while pos < len(blob):
        if pos + 3 > len(blob):
            raise ValueError('Truncated OMF record header')
        size = int.from_bytes(blob[pos + 1:pos + 3], 'little')
        end = pos + 3 + size
        if size < 1 or end > len(blob):
            raise ValueError('Invalid OMF record size')
        row = blob[pos:end]
        # Retain the source path and the separate empty 0xe9 comment.
        if row[0] == 0x88 and size >= 7 and row[3:5] == b'\x80\xe9':
            if sum(row) & 255:
                raise ValueError('Invalid OMF timestamp checksum')
            row = checked(row[:5] + bytes(4) + row[9:-1])
        yield row
        pos = end


def checked(prefix):
    return prefix + bytes([-sum(prefix) & 255])


def external_payload(row):
    if sum(row) & 255:
        raise ValueError('Invalid EXTDEF checksum')
    fields = Reader(row[3:-1])
    if not fields.data:
        raise ValueError('Empty EXTDEF')
    while fields.pos < len(fields.data):
        fields.name()
        fields.index()
    return fields.data


def content_digest(blob):
    """Hash OMF content without modifying the input to the linker."""
    # WCC386 can flush an EXTDEF before PUBDEF32 and continue it afterwards.
    # Only join complete lists in that run. Keep each symbol and type index
    # in order, and never cross data, fixups or any other index definitions.
    digest = sha256()
    pending = []
    for row in records(blob):
        if row[0] == 0x8c or (pending and row[0] == 0x91):
            pending.append(row)
            continue
        if pending:
            digest.update(public_run(pending))
            pending.clear()
        digest.update(row)
    if pending:
        digest.update(public_run(pending))
    return digest.hexdigest()


def public_run(rows):
    last = max(i for i, row in enumerate(rows) if row[0] == 0x8c)
    if not last:
        return b''.join(rows)
    payload = b''.join(external_payload(r) for r in rows if r[0] == 0x8c)
    if len(payload) + 1 > 0xffff:
        return b''.join(rows)
    public = b''.join(r for r in rows[:last] if r[0] == 0x91)
    combined = checked(b'\x8c' + (len(payload) + 1).to_bytes(2, 'little') + payload)
    return public + combined + b''.join(rows[last+1:])
