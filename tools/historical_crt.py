"""Bind pinned historical Watcom runtime CODE members into the exact image.

Companion segments remain owned by the existing source build. These bindings
are specific to the pinned image and are independently checked by its hash.
"""
import hashlib
import json
from pathlib import Path
import struct

from match_objects import read_object
from omf_fixups import read_fixups

LIB_SHA256 = '8241274ed4fd62f81b1524025cf0207245690241a340ba7388624145518a3eca'
RAW_BIAS = 0x25600
CODE_BASE = 0x10000


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    return json.loads((Path(__file__).parent / 'data/historical-crt-bindings.json').read_text(encoding='utf-8'))


def selected_ranges(row):
    """Return the disjoint member-relative ranges assigned to the library."""
    ranges = row.get('slices', [[0, row['size']]])
    end = 0
    for start, length in ranges:
        if start < end or length <= 0 or start + length > row['size']:
            raise ValueError(f"Invalid runtime slice: {row['name']}")
        end = start + length
    if not ranges:
        raise ValueError('Empty runtime selection')
    return ranges


def bind_members(library):
    return bind_pinned_members(library, LIB_SHA256, inventory())


def bind_pinned_members(library, expected_sha, rows):
    return [(row['address'] + RAW_BIAS + start, code[start:start + length])
            for row, code in bound_member_images(library, expected_sha, rows)
            for start, length in selected_ranges(row)]


def bound_member_images(library, expected_sha, rows):
    """Rebind complete members once, before selecting production ranges."""
    if sha(library) != expected_sha:
        raise ValueError('pinned historical library hash differs')
    for row in rows:
        member = library[row['member_offset']:row['member_offset'] + row['member_size']]
        if sha(member) != row['sha256']:
            raise ValueError(f"Runtime member differs: {row['name']}")
        if row.get('metaware', False):
            from omf_metaware import extended_records
            object_records = extended_records(member)
        else:
            object_records = member
        segments, publics = read_object(object_records)
        code_segment = row.get('code_segment', 1)
        if ([list(p) for p in publics] != row['publics']
                or segments[code_segment]['cls'] != 'CODE'
                or len(segments[code_segment]['data']) != row['size']):
            raise ValueError(f"Runtime layout differs: {row['name']}")
        code = bytearray(segments[code_segment]['data'])
        fixups = [f for f in read_fixups(member, metaware=row.get('metaware', False),
                                        allow_unfixed_lidata=row.get('unfixed_lidata', False))
                  if f.segment == code_segment]
        if len(fixups) != len(row['fixups']):
            raise ValueError('Runtime fixup count differs')
        for f, expected in zip(fixups, row['fixups']):
            if (f.width != 4 or f.location != 9 or f.offset != expected['site']
                    or f.relative != expected['relative'] or list(f.frame) != expected['frame']
                    or list(f.target) != expected['target'] or f.displacement != expected['displacement']
                    or struct.unpack_from('<I', code, f.offset)[0] != expected['original']
                    or expected['object'] not in (1, 2)
                    or (f.relative and expected['object'] != 1)):
                raise ValueError(f"Runtime fixup differs: {row['name']} at {f.offset:#x}")
            value = expected['offset']
            if f.relative:
                value -= row['address'] - CODE_BASE + f.offset + 4
            struct.pack_into('<I', code, f.offset, value & 0xffffffff)
        yield row, bytes(code)


def report():
    rows = inventory()
    return dict(library='Watcom 10.0a DOS CLIB3R.LIB', library_sha256=LIB_SHA256,
                code_bytes=sum(n for r in rows for _, n in selected_ranges(r)), source_credit_bytes=0,
                companion_segments='existing source owners',
                members=[dict(name=r['name'], sha256=r['sha256'],
                              raw_offset=hex(r['address'] + RAW_BIAS),
                              code_bytes=sum(n for _, n in selected_ranges(r)), member_code_bytes=r['size'],
                              fixups=len(r['fixups'])) for r in rows])
