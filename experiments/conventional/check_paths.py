"""Verify the WMAKE path archive, all function segments and the navigation table."""
import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import sys

from check_defaults import CRT
from check_library import CLIB105, LEGACY, compare_archive
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import bind_sprite_routes as route
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES,
                           SPRITE_PATH_BOARDS, parsed_leaf_object)

IMAGES = {
    CLIB105: (11392, '6d197d73b2e5d8ecbcea5eb2f55229193adbce0f69f6089ca41e6b2abff4a67d',
              'd961dce7914f43fc409a27ca274f100225a8a843341e45a4d6ec1aa8e2343a9a'),
    LEGACY: (10832, 'ffd3899dc5e5d44ea42b6adf57dff1dfa6907a862fde5e6edd357c25bd7147a6',
             '7716a2c87d52d0fd12d1bb02eacdbf6f951fbce5ee1e072fa79a500b4468c17e'),
}
DATA, SECTORS = '_board_path_data', '_board_path_sectors'
TRIAL = {DATA: 0x70, SECTORS: 0xdb8c}
ROUTED = {DATA: 0x64, SECTORS: 0x4560c}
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


def check_dispatcher(match, boards, demo):
    """The switch, board calls and record fields must refer to the same providers."""
    public, = match['publics']
    pos, = match['placements']
    base = route.BASE if demo else 0x10020
    require(public['name'] == route.PUBLIC and not public['local'] and public['offset'] == route.PREFIX
            and match['segment']['size'] == route.SIZE and pos['address'] == base and
            (demo or pos['wlink']['supported']), 'Unexpected route dispatcher')
    fields = pos['bindings']
    require(len({f['site'] for f in fields}) == len(fields) == 210 and
            all(f['frame'] == {'group': 2, 'name': 'FLAT'} for f in fields),
            'Incomplete route bindings')
    calls = [f for f in fields if f['relative']]
    local = [f for f in fields if 'segment' in f['target']]
    data = [f for f in fields if f['object'] == 2]
    require((len(calls), len(local), len(data)) == (34, 26, 150), 'Route field classes differ')
    require([f['site'] for f in local] == list(range(0, 100, 4)) + [188] and
            local[-1]['addend'] == 0 and all(
                not f['relative'] and f['object'] == 1 and f['target']['segment'] == 1
                and f['inferred_base'] == pos['offset'] for f in local), 'Unexpected jump table')
    for entry, call, name in zip(local[:-1], calls[:25], reversed(SPRITE_PATH_BOARDS), strict=True):
        require(call['site'] == entry['addend'] + 21 and call['target']['external'] == name and
                call['inferred_base'] == boards[name] - 0x10000, f'Misdirected case for {name}')
    for field in calls:
        name = field['target']['external']
        require(field['object'] == 1 and not field['addend'] and
                (not demo or field['inferred_base'] == FUNCTION_ADDRESSES[name] - 0x10000),
                f'Unexpected route call to {name}')
    for field in data:
        name = field['target']['external']
        require(not field['relative'] and (not demo or field['inferred_base'] == DATA_OFFSETS[name]),
                f'Unexpected route reference to {name}')
    for name, offsets in [('_sprite', {0: 2, 4: 2, 8: 2, 24: 1, 42: 1}),
                          ('_route_records', {0: 30, 4: 4, 8: 2, 12: 2, 14: 2, 18: 2})]:
        require(Counter(f['addend'] for f in data if f['target']['external'] == name) == offsets,
                f'Unexpected member offsets in {name}')
    return dict(start=base, code=route.SIZE, sites=len(local) + len(data), calls=len(calls))


def check_placements(stage, rekit, executable, active, *, demo=False, routed=False):
    library = stage / 'paths.lib'
    options = [stage / 'routesec.obj'] if routed else []
    if not demo:
        options += [stage / ('rtehost.obj' if routed else 'pathhost.obj'), '--wlink-map',
                    executable.with_suffix('.map'), '--require-clean-map']
    proof = report(rekit, 'omf-candidates', executable, library, *options, '--all-code',
                   '--with-data', '2', library)
    if not demo:
        evidence = proof['wlink_map']
        require(not evidence['unsupported_inputs'] and not evidence['diagnostics'] and
                (evidence['supported_placements'], evidence['public_names'],
                 evidence['referenced_names']) == ((28, 34, 47) if routed else (27, 27, 2)),
                'Incomplete path map')
        host, = proof['inputs'][-2]['matches']
        pos, = host['placements']
        require(pos['wlink']['supported'] and
                (pos['address'], host['segment']['size']) == (0x10010, 16 if routed else 93),
                'Unexpected link harness placement')

    code, tables = proof['inputs'][0], proof['inputs'][-1]
    bases = DATA_OFFSETS if demo else ROUTED if routed else TRIAL
    table, = tables['matches']
    placement, = table['placements']
    require(table['member']['ordinal'] == 2 and table['segment']['size'] == LIMITS[DATA] and
            placement['offset'] == bases[DATA] and not placement['bindings'] and
            (demo or placement['wlink']['supported']), 'Navigation data differs')
    require([m['segment']['segment'] for m in code['matches']] == active,
            'Missing or reordered board segment')
    start = FUNCTION_ADDRESSES[SPRITE_PATH_BOARDS[0]] if demo else 0x10a57 if routed else 0x1006d
    cursor, total = start, 0
    boards = {}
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
        boards[symbol] = hits[0]['address']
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
    result = dict(start=start, code=cursor - start, bindings=total, initialized=LIMITS[DATA])
    if routed:
        dispatcher, = proof['inputs'][1]['matches']
        result['dispatcher'] = check_dispatcher(dispatcher, boards, demo)
        require(not demo or cursor == route.BASE, 'Gap before demo dispatcher')
    return result


def verify_image(stage, rekit, stem, active, header, digest, layout):
    path = stage / (stem + '.exe')
    providers = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)',
                           path.with_suffix('.map').read_text('ascii'), re.I | re.M)
    require(tuple(providers) == CRT, 'Unexpected CRT providers')
    info = report(rekit, 'le-summary', path)
    require(info['sha256'] == digest and not info['issues'] and
            (info['header_offset'], info['pages'], info['objects'], info['records'],
             info['unique_sites'], info['cross_page_sites']) == (header, 18, 2, *layout),
            f'Unexpected {stem} image or LE layout')
    return dict(sha256=digest, records=info['records'],
                trial=check_placements(stage, rekit, path, active, routed=stem == 'routes'))


def verify(stage, rekit, reference=None, controls=None):
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown Watcom runtime')
    header, paths, routes = IMAGES[runtime]
    active = check_members(stage, rekit, controls)
    if controls:
        require(parsed_leaf_object((stage / 'routesec.obj').read_bytes()) ==
                parsed_leaf_object((controls / 'routesec.obj').read_bytes()),
                'Dispatcher differs from its exact control')
    result = verify_image(stage, rekit, 'paths', active, header, paths, (916, 915, 1))
    result['routes'] = verify_image(stage, rekit, 'routes', active, header, routes, (1065, 1065, 0))
    if reference is not None:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_placements(stage, rekit, reference, active, demo=True, routed=True)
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
        require(other == {k: v for k, v in result.items() if k != 'demo'}, 'Changed paths trial')
        for stem in ('pathhost', 'navdata', 'brdpath', 'rtehost', 'routesec'):
            name = stem + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(),
                    f'Changed object {name}')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'paths.lib')
    print(json.dumps(result, indent=2))
