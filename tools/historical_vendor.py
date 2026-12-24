"""Pinned optional Watcom library members, with existing C owners preserved."""
import json
from pathlib import Path
from historical_crt import bind_pinned_members, selected_ranges, RAW_BIAS

PACKAGES = {
    'emu387': ('Watcom DOS EMU387.LIB', '5b150d1cdca625eb27747b7ac182e36f5a66571e4441ccc19caccc6fbf773b5c'),
    'clib105': ('Watcom 10.5 DOS CLIB3R.LIB', '151fc7d895b171145466f77b1624d27952fa631971b0fc33d479e02eda3bbcc8'),
    'graphics105': ('Watcom 10.5 DOS GRAPH.LIB', '95a4c2dd3b078e65f3793e0451b654abadf63ce0d73a5a5c53b9a9f78f087c04'),
    'graphics': ('Watcom 10.0a DOS GRAPH.LIB', '93701eb6ae0d6bed268dc2b3217b5fe0b1da6ce43a9bea4b94c223b7ec4cc85e'),
    'math': ('Watcom 10.0a MATH387R.LIB', '0317ecaae6a4f993f991885466a15277c966c0b7e2be64ff9b0fc9812617a889'),
}


def inventory(kind):
    if kind not in PACKAGES:
        raise ValueError('Unknown historical library')
    return json.loads((Path(__file__).parent / f'data/historical-{kind}-bindings.json').read_text(encoding='utf-8'))


def bind_members(kind, library):
    return bind_pinned_members(library, PACKAGES[kind][1], inventory(kind))


def default_code():
    """Yield independently rebound bytes and member identities for the default link."""
    directory = Path(__file__).parent / 'inputs/watcom/lib386/dos'
    for kind, filename in (('graphics105', 'GRAPH.LIB'), ('clib105', 'CLIB3R.LIB'), ('emu387', 'EMU387.LIB')):
        rows = inventory(kind)
        parts = bind_pinned_members((directory / filename).read_bytes(), PACKAGES[kind][1], rows)
        expected = ((r, offset, size) for r in rows for offset, size in selected_ranges(r))
        for (raw, data), (row, offset, size) in zip(parts, expected, strict=True):
            if raw != row['address'] + RAW_BIAS + offset or len(data) != size:
                raise ValueError('Unexpected library member extent: ' + row['name'])
            yield raw, data, kind, row['name']


def report(kind):
    rows = inventory(kind)
    name, digest = PACKAGES[kind]
    return dict(library=name, library_sha256=digest,
                code_bytes=sum(n for r in rows for _, n in selected_ranges(r)),
                source_credit_bytes=0, companion_segments='existing source owners',
                members=[dict(name=r['name'], sha256=r['sha256'],
                              raw_offset=hex(r['address'] + RAW_BIAS),
                              code_bytes=sum(n for _, n in selected_ranges(r)),
                              member_code_bytes=r['size'], fixups=len(r['fixups'])) for r in rows])
