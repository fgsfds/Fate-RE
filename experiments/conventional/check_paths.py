"""Verify the WMAKE path archive, all function segments and the navigation table."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import sys

from check_defaults import CRT
from check_library import CLIB105, compare_archive
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES,
                           SPRITE_PATH_BOARDS, parsed_leaf_object)

EXPECTED = '6d197d73b2e5d8ecbcea5eb2f55229193adbce0f69f6089ca41e6b2abff4a67d'
DATA, SECTORS = '_board_path_data', '_board_path_sectors'
TRIAL = {DATA: 0x70, SECTORS: 0xdb8c}
LIMITS = {DATA: 56008, SECTORS: 0x10c2 + 24 * 2}


def check_members(stage, rekit, controls):
    library = stage / 'paths.lib'
    raw = library.read_bytes()
    members = report(rekit, 'relocs', library, '--members')
    require([PureWindowsPath(m['name']).stem.lower() for m in members] == ['brdpath', 'navdata'],
            'Physical archive order or membership changed')
    for member, stem in zip(members, ('brdpath', 'navdata'), strict=True):
        start = member['offset']
        body = raw[start:start + member['size']]
        archived = parsed_leaf_object(body)
        require(sha256(body).hexdigest() == member['sha256'] and
                archived == parsed_leaf_object((stage / (stem + '.obj')).read_bytes()),
                f'{stem} archive contents differ from the loose object')
        if stem == 'brdpath':
            code = archived
        elif controls:
            require(archived == parsed_leaf_object((controls / 'navdata.obj').read_bytes()),
                    'Navigation table differs from the exact build')
    segments, publics, externals, groups, fixups = code
    ordered = sorted(publics)
    active = [n for n, seg in enumerate(segments) if seg and seg['data']]
    require([name for _, _, name in ordered] == list(SPRITE_PATH_BOARDS) and
            [s for s, _, _ in ordered] == active and len(fixups) == 839 and
            externals == (None, DATA, SECTORS), 'Unexpected /zm contributions')
    for index, (number, offset, symbol) in enumerate(ordered, 1):
        seg = segments[number]
        require(offset == 0 and seg['cls'] == 'CODE' and len(seg['data']) == LEAVES[symbol][1],
                f'Unexpected segment for {symbol}')
        if controls:
            # Only the source segment number differs between the isolated
            # compilations and this object. Compare every operand in order.
            old, names, refs, flat, fields = parsed_leaf_object(
                (controls / f'path{index:02}.obj').read_bytes())
            local = [f for f in fixups if f.segment == number]
            require(names == ((1, 0, symbol),) and old[1] == seg and
                    (refs, flat) == (externals, groups) and
                    local == [replace(f, segment=number) for f in fields],
                    f'{symbol} differs from its individual object')
    return active


def check_placements(stage, rekit, executable, active, *, demo=False):
    library = stage / 'paths.lib'
    options = [] if demo else [stage / 'pathhost.obj', '--wlink-map', stage / 'paths.map',
                               '--require-clean-map']
    proof = report(rekit, 'omf-candidates', executable, library, *options, '--all-code',
                   '--with-data', '2', library)
    if not demo:
        evidence = proof['wlink_map']
        require(not evidence['unsupported_inputs'] and not evidence['diagnostics'] and
                (evidence['supported_placements'], evidence['public_names'],
                 evidence['referenced_names']) == (27, 27, 2), 'Incomplete path map')
        host, = proof['inputs'][1]['matches']
        pos, = host['placements']
        require(pos['wlink']['supported'] and (pos['address'], host['segment']['size']) == (0x10010, 93),
                'Unexpected link harness placement')

    code, tables = proof['inputs'][0], proof['inputs'][-1]
    bases = DATA_OFFSETS if demo else TRIAL
    table, = tables['matches']
    placement, = table['placements']
    require(table['member']['ordinal'] == 2 and table['segment']['size'] == LIMITS[DATA] and
            placement['offset'] == bases[DATA] and not placement['bindings'] and
            (demo or placement['wlink']['supported']), 'Navigation data differs')
    require([m['segment']['segment'] for m in code['matches']] == active,
            'Missing or reordered board segment')
    start = FUNCTION_ADDRESSES[SPRITE_PATH_BOARDS[0]] if demo else 0x1006d
    cursor, total = start, 0
    for symbol, match in zip(SPRITE_PATH_BOARDS, code['matches'], strict=True):
        public, = match['publics']
        size = LEAVES[symbol][1]
        require(match['member']['ordinal'] == 1 and public['name'] == symbol and
                not public['local'] and public['offset'] == 0 and match['segment']['size'] == size,
                f'Unexpected public for {symbol}')
        # Several boards have identical literals. Check the named entry
        # and both inferred bases instead of taking the first candidate.
        expected = FUNCTION_ADDRESSES[symbol] if demo else cursor
        hits = [p for p in match['placements'] if p['address'] == expected and
                (demo or p['wlink']['supported'])]
        require(cursor == expected and len(hits) == 1, f'{symbol} placement')
        fields = hits[0]['bindings']
        require({f['target'].get('external') for f in fields} == set(LIMITS),
                f'{symbol} data dependencies')
        for field in fields:
            name = field['target']['external']
            require(not field['relative'] and field['object'] == 2 and
                    field['inferred_base'] == bases[name] and 0 <= field['addend'] < LIMITS[name],
                    f'{symbol} data reference at {field["site"]}')
        cursor += size
        total += len(fields)
    require((cursor - start, total) == (13259, 839), 'Incomplete board coverage')
    return dict(start=start, code=cursor - start, bindings=total, initialized=LIMITS[DATA])


def verify(stage, rekit, reference=None, controls=None):
    path = stage / 'paths.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == CLIB105,
            'Unknown Watcom runtime')
    providers = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)',
                           (stage / 'paths.map').read_text('ascii'), re.I | re.M)
    require(tuple(providers) == CRT, 'Unexpected CRT providers')
    info = report(rekit, 'le-summary', path)
    require(info['sha256'] == EXPECTED and not info['issues'] and
            (info['header_offset'], info['pages'], info['objects'], info['records'],
             info['unique_sites'], info['cross_page_sites']) == (11392, 18, 2, 916, 915, 1),
            'Unexpected path image or LE layout')
    active = check_members(stage, rekit, controls)
    result = dict(sha256=EXPECTED, records=info['records'],
                  trial=check_placements(stage, rekit, path, active))
    if reference is not None:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_placements(stage, rekit, reference, active, demo=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path)
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require(other['trial'] == result['trial'], 'Changed paths trial')
        for stem in ('pathhost', 'navdata', 'brdpath'):
            name = stem + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(),
                    f'Changed object {name}')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'paths.lib')
    print(json.dumps(result, indent=2))
