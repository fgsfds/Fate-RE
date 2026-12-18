"""Check a reviewed inline-to-C transfer between byte-identical OMF objects.

The old marker build must independently match the old ordinary object. The
caller reviews the source change and selects whole instructions to transfer.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from compare_watcom_markers import compare, decode
from match_objects import read_object
from omf_fixups import read_externals, read_fixups


def transfer(before, after, marker, symbol, start, end):
    old_segments, old_publics = read_object(before)
    new_segments, new_publics = read_object(after)
    if (old_segments != new_segments or old_publics != new_publics
            or read_fixups(before) != read_fixups(after)
            or read_externals(before) != read_externals(after)):
        raise ValueError('Ordinary objects differ in segment data, publics or references')
    size, inline, ranges, _, _ = compare(before, marker, symbol)
    span = decode(before, symbol, False)
    boundaries = {i.address for i in span.instructions} | {size}
    if not 0 <= start < end <= size or start not in boundaries or end not in boundaries:
        raise ValueError('Transfer must cover whole instructions')
    if not any(a <= start and end <= b for a, b in ranges):
        raise ValueError('Transfer is outside measured inline ranges')
    remaining = []
    for a, b in ranges:
        if a < end and start < b:
            if a < start:
                remaining.append([a, start])
            if end < b:
                remaining.append([end, b])
        else:
            remaining.append([a, b])
    return dict(symbol=symbol, bytes=size, previous_inline=inline,
                transferred=[start, end], inline_bytes=inline-(end-start),
                inline_offsets=remaining, before_sha256=sha256(before).hexdigest(),
                after_sha256=sha256(after).hexdigest(), marker_sha256=sha256(marker).hexdigest())


def transfer_ranges(before, after, marker, after_marker, symbol, ranges):
    """Review disjoint instruction transfers and independently verify the new markers."""
    ranges = sorted(ranges)
    if not ranges or any(b > c for (_, b), (c, _) in zip(ranges, ranges[1:])):
        raise ValueError('Transfer ranges must be nonempty and disjoint')
    rows = [transfer(before, after, marker, symbol, a, b) for a, b in ranges]
    remaining = rows[0]['inline_offsets']
    for start, end in ranges[1:]:
        updated = []
        for a, b in remaining:
            if a < end and start < b:
                if a < start:
                    updated.append([a, start])
                if end < b:
                    updated.append([end, b])
            else:
                updated.append([a, b])
        remaining = updated
    size, inline, measured, _, _ = compare(after, after_marker, symbol)
    if (size != rows[0]['bytes'] or [list(pair) for pair in measured] != remaining
            or inline != sum(b-a for a, b in remaining)):
        raise ValueError('New marker measurement differs from reviewed transfers')
    result = dict(rows[0], transferred_ranges=ranges, inline_offsets=remaining,
                  inline_bytes=inline, after_marker_sha256=sha256(after_marker).hexdigest())
    del result['transferred']
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'marker'):
        parser.add_argument(name, type=Path)
    parser.add_argument('symbol')
    parser.add_argument('start', type=lambda s: int(s, 0))
    parser.add_argument('end', type=lambda s: int(s, 0))
    args = parser.parse_args()
    print(json.dumps(transfer(args.before.read_bytes(), args.after.read_bytes(),
                              args.marker.read_bytes(), args.symbol, args.start, args.end), indent=2))
