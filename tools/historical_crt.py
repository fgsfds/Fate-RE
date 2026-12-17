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


def bind_members(library):
    if sha(library) != LIB_SHA256:
        raise ValueError('Expected the pinned Watcom 10.0a DOS CLIB3R.LIB')
    result = []
    for row in inventory():
        member = library[row['member_offset']:row['member_offset'] + row['member_size']]
        if sha(member) != row['sha256']:
            raise ValueError(f"Runtime member differs: {row['name']}")
        segments, publics = read_object(member)
        if ([list(p) for p in publics] != row['publics']
                or segments[1]['cls'] != 'CODE' or len(segments[1]['data']) != row['size']):
            raise ValueError(f"Runtime layout differs: {row['name']}")
        code = bytearray(segments[1]['data'])
        fixups = [f for f in read_fixups(member) if f.segment == 1]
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
        result.append((row['address'] + RAW_BIAS, bytes(code)))
    return result


def report():
    rows = inventory()
    return dict(library='Watcom 10.0a DOS CLIB3R.LIB', library_sha256=LIB_SHA256,
                code_bytes=sum(r['size'] for r in rows), source_credit_bytes=0,
                companion_segments='existing source owners',
                members=[dict(name=r['name'], sha256=r['sha256'],
                              raw_offset=hex(r['address'] + RAW_BIAS), code_bytes=r['size'],
                              fixups=len(r['fixups'])) for r in rows])
