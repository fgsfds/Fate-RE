"""Find exact 24-byte OMF code anchors in pinned FATE.EXE.

Discovery only: relocation fields are not resolved, and anchor matches are not
proof that a whole function/object matches. Never count these as rebuilt bytes.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
from compare_exe import TARGET_SHA256

MAX_LIDATA_DEPTH = 32
MAX_LIDATA_EXPANSION = 1 << 24


def index(data, offset):
    value = data[offset]
    if value & 128:
        return ((value & 127) << 8) | data[offset+1], offset+2
    return value, offset+1


def _data_fill(payload, width, remaining):
    """Read Watcom's single repeated byte in a fixup-free DATA record."""
    if len(payload) != width + 4 or payload[width:-1] != b'\0\0\1':
        raise ValueError('Expected a single one-byte LIDATA leaf')
    count = int.from_bytes(payload[:width], 'little')
    if not 0 < count <= remaining:
        raise ValueError('Invalid LIDATA repeat count')
    return payload[-1:] * count


def _expand_lidata(payload, width, limit):
    """Expand nested OMF LIDATA blocks with a strict output bound."""
    if width not in (2, 4) or limit < 0:
        raise ValueError('Invalid LIDATA parameters')
    limit = min(limit, MAX_LIDATA_EXPANSION)
    cursor = 0

    def take(size):
        nonlocal cursor
        if size < 0 or cursor + size > len(payload):
            raise ValueError('Truncated LIDATA block')
        result = payload[cursor:cursor+size]
        cursor += size
        return result

    def block(base, depth):
        if depth >= MAX_LIDATA_DEPTH:
            raise ValueError('LIDATA nesting is too deep')
        repeats = int.from_bytes(take(width), 'little')
        children = int.from_bytes(take(2), 'little')
        if children:
            if children > (len(payload) - cursor) // (width + 3):
                raise ValueError('Truncated LIDATA children')
            chunk = bytearray()
            for _ in range(children):
                chunk.extend(block(base + len(chunk), depth + 1))
        else:
            length = take(1)[0]
            chunk = bytearray(take(length))
        if len(chunk) * repeats > limit - base:
            raise ValueError('LIDATA exceeds segment extent or expansion limit')
        return bytes(chunk) * repeats

    output = bytearray()
    while cursor < len(payload):
        output.extend(block(len(output), 0))
    return bytes(output)


def read_code_object(blob):
    # Keep module-local code boundaries private. Ordinary public scans
    # must continue to exclude LPUBDEF, including address-taken callbacks.
    from heap_growth_unit import LOCALS as grownear_locals
    return read_object(blob, code_locals={
        b'grownear': grownear_locals,
        b'fprtf': ('file_putc_',),
        b'noefgfmt': ('_no_support_loaded_',),
        b'initargv': ('_SplitParms_',),
        b'chk8087': ('__save_8087_', '__rest_8087_'),
    })


def read_object(blob, *, scalar_size=None, code_locals=None):
    """Optionally require one complete initialized DATA segment.

    Only this mode accepts iterated fills. Reject external symbols,
    FIXUPP records and any gap or overlap, including implicit BSS zeros.
    """
    scalar_segment = None
    written = 0
    if scalar_size is not None and (type(scalar_size) is not int or not 0 < scalar_size <= 0x28a300):
        raise ValueError('Expected a positive scalar extent within DATA')
    names = ['']
    segments = [None]
    publics = []
    private_names = ()
    offset = 0
    while offset < len(blob):
        kind = blob[offset]
        length = int.from_bytes(blob[offset+1:offset+3], 'little')
        end = offset+3+length
        if length < 1 or end > len(blob):
            raise ValueError('Truncated OMF record')
        if blob[end-1] and sum(blob[offset:end]) & 255:
            raise ValueError('Invalid OMF checksum')
        data = blob[offset+3:end-1]
        if scalar_size is not None:
            if kind not in (0x80, 0x88, 0x96, 0x98, 0x99, 0x9a, 0x90, 0x91,
                            0xa0, 0xa1, 0xa2, 0xa3, 0x8a, 0x8b):
                raise ValueError('Unexpected dependency, fixup or record in scalar object')
            if (kind == 0x80) != (offset == 0) or (kind in (0x8a, 0x8b)) != (end == len(blob)):
                raise ValueError('Expected one complete scalar module')
            if kind in (0x8a, 0x8b) and data != b'\0':
                raise ValueError('Unexpected scalar module entry')
        if code_locals and kind == 0x80:
            if not data or data[0] != len(data) - 1:
                raise ValueError('Invalid THEADR name')
            private_names = code_locals.get(data[1:], ())
        if kind == 0x96:
            cursor = 0
            while cursor < len(data):
                size = data[cursor]
                names.append(data[cursor+1:cursor+1+size].decode('ascii'))
                cursor += size+1
        elif kind in (0x98, 0x99):
            cursor = 1
            if data[0] >> 5 == 0:
                cursor += 3
            width = 4 if kind & 1 else 2
            size = int.from_bytes(data[cursor:cursor+width], 'little')
            cursor += width
            name, cursor = index(data, cursor)
            cls, cursor = index(data, cursor)
            if scalar_size is not None and data[0] & 2:
                raise ValueError('Unexpected big scalar segment')
            if scalar_size is not None and size:
                if (scalar_segment is not None or size != scalar_size
                        or (names[name], names[cls]) != ('_DATA', 'DATA')):
                    raise ValueError('Unexpected scalar storage')
                scalar_segment = len(segments)
            segments.append(dict(name=names[name], cls=names[cls], data=bytearray(size)))
        elif kind in (0xa0, 0xa1, 0xa2, 0xa3):
            seg, cursor = index(data, 0)
            width = 4 if kind & 1 else 2
            start = int.from_bytes(data[cursor:cursor+width], 'little')
            payload = data[cursor+width:]
            if scalar_size is not None:
                if seg != scalar_segment or not payload or start != written:
                    raise ValueError('Noncontiguous or misplaced scalar data')
                if kind in (0xa2, 0xa3):
                    payload = _data_fill(payload, width, scalar_size - written)
                written += len(payload)
            elif kind in (0xa2, 0xa3):
                payload = _expand_lidata(payload, width, len(segments[seg]['data']) - start)
            if start+len(payload) > len(segments[seg]['data']):
                raise ValueError('LEDATA exceeds segment')
            segments[seg]['data'][start:start+len(payload)] = payload
        elif kind in (0x90, 0x91) or (private_names and kind in (0xb6, 0xb7)):
            group, cursor = index(data, 0)
            seg, cursor = index(data, cursor)
            if seg == 0:
                cursor += 2
            width = 4 if kind & 1 else 2
            while cursor < len(data):
                size = data[cursor]
                name = data[cursor+1:cursor+1+size].decode('ascii')
                cursor += size+1
                address = int.from_bytes(data[cursor:cursor+width], 'little')
                cursor += width
                type_index, cursor = index(data, cursor)
                if kind in (0xb6, 0xb7):
                    if name not in private_names:
                        continue
                    if (not 0 < seg < len(segments) or segments[seg]['cls'] != 'CODE'
                            or address >= len(segments[seg]['data'])):
                        raise ValueError('Local code entry outside CODE')
                publics.append((seg, address, name))
        offset = end
    if scalar_size is not None and written != scalar_size:
        raise ValueError('Incomplete scalar data')
    return segments, publics


def scan(blob, code):
    segments, publics = read_object(blob)
    matches = []
    for seg, start, name in publics:
        if seg == 0 or segments[seg]['cls'] != 'CODE':
            continue
        block = bytes(segments[seg]['data'])
        end = min([a for s, a, n in publics if s == seg and a > start] or [len(block)])
        votes = Counter()
        for off in range(start, end-23, 8):
            anchor = block[off:off+24]
            if len(set(anchor)) < 6:
                continue
            found = code.find(anchor)
            if found >= 0 and code.find(anchor, found+1) < 0:
                votes[found-(off-start)] += 1
        if votes:
            candidate, count = votes.most_common(1)[0]
            matches.append(dict(symbol=name, object_offset=hex(start),
                                candidate_address=hex(candidate+0x10000),
                                anchor_votes=count, public_span=end-start))
    return matches


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('objects', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        parser.error('Unknown FATE.EXE')
    code = exe[0x35600:0x35600+414639]
    result = {}
    for path in sorted(args.objects.rglob('*.OBJ')):
        blob = path.read_bytes()
        hits = scan(blob, code)
        result[str(path.relative_to(args.objects))] = dict(
            sha256=hashlib.sha256(blob).hexdigest(), matches=hits)
        print(path.parent.name, path.name, len(hits), 'public symbols with exact anchors')
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
