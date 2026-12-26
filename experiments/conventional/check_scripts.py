"""Verify separate script entry points, their switch table and native LE fixups."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from check_defaults import CRT
from check_library import CLIB105, LEGACY
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import bind_level_script_dispatch as dispatch
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, parsed_leaf_object
from verify_c_suite import SCRIPT_UNITS, verify_board_segments

IMAGES = {
    CLIB105: (11392, 'bd2edc9833fcb8c132d5b9f747c6dfd13f02250f49dc467625ae791050ae274b'),
    LEGACY: (10832, '761de686b81f3896c465405cd945222486234d7a7253ec436c6d8f84b3be19c4'),
}
OBJECTS = ('lvlstub', 'boards', 'brdsp')
# Only two adjacent hooks precede the puzzle and encounter in the demo.
RANGES = [(0x1dae8, 2, 0), (0x1e41d, 815, 55), (dispatch.BASE, dispatch.SIZE, 34)]
DISPATCH = 'update_board_actors_and_script_'
TARGETS = DATA_OFFSETS | FUNCTION_ADDRESSES | dispatch.DATA | dispatch.CALLS


def placement(match, name, size, offset, address, demo):
    public, = match['publics']
    require((public['name'], public['local'], public['offset'], match['segment']['size']) ==
            (name, False, offset, size), f'Unexpected script public {name}')
    # A bare return has many possible placements. Only the exact named entry
    # may be used, and WLINK must independently confirm it in the trial.
    positions = [p for p in match['placements'] if p['address'] == address and
                 (demo or p['wlink']['supported'])]
    require(len(positions) == 1, f'Missing or ambiguous entry for {name}')
    return positions[0]


def check_fields(pos, demo, entries):
    for field in pos['bindings']:
        name = field['target'].get('external')
        if not name:
            require(not field['relative'] and field['object'] == 1 and
                    field['inferred_base'] == pos['offset'], 'Switch points outside its segment')
        elif field['relative']:
            require(field['object'] == 1 and not field['addend'], f'Invalid call to {name}')
            address = 0x10000 + field['offset']
            if name in entries:
                require(address == entries[name], f'Call missed script entry {name}')
            if demo:
                require(address == TARGETS[name], f'Wrong call target {name}')
        else:
            require(field['object'] == 2 and (not demo or field['inferred_base'] == TARGETS[name]),
                    f'Unexpected data base for {name}')


def check_switch(pos, entries, demo):
    fields = pos['bindings']
    check_fields(pos, demo, entries)
    table = [(b['site'], b['addend']) for b in fields if 'segment' in b['target']]
    require(table == [(4 * i, 212 + 10 * i) for i in range(25)] + [(208, 0)],
            'Unexpected switch destinations or table pointer')
    calls = [(b['site'], b['target']['external']) for b in fields if b['relative']]
    require(calls == [(169, 'update_actor_')] +
            [(213 + 10 * i, f'update_board_{i + 1}_script_') for i in range(25)],
            'Wrong actor or board calls')
    require(len(fields) == 60, 'Unexpected dispatcher fixup count')


def check_image(stage, rekit, path, *, demo=False):
    args = [] if demo else [stage / 'scrhost.obj', '--wlink-map', stage / 'scripts.map',
                            '--require-clean-map']
    # Bound the search for repeated returns to the span of the script objects.
    first, end = (0x1dae8, 0x1e91a) if demo else (0x10010, 0x10581)
    proof = report(rekit, 'omf-candidates', path, *(stage / (u + '.obj') for u in OBJECTS),
                   *args, '--all-code', '--min-literal-bytes', '1', '--target-range',
                   str(first - 0x10000), str(end - first))
    if not demo:
        info = proof['wlink_map']
        require(not info['unsupported_inputs'] and not info['diagnostics'] and
                (info['supported_placements'], info['public_names'], info['referenced_names']) ==
                (25, 34, 63), 'Incomplete script map')
        host, = proof['inputs'][3]['matches']
        harness, = host['placements']
        require(harness['wlink']['supported'] and
                (harness['address'], host['segment']['size']) == (0x1050f, 114),
                'Unexpected script harness')
    cursor, entries = first, {}
    for source, (unit, numbers), (base, length, count) in zip(
            proof['inputs'][:2], SCRIPT_UNITS.items(), RANGES[:2], strict=True):
        if demo:
            cursor = base
        start, absolute = cursor, 0
        for match, n in zip(source['matches'], numbers, strict=True):
            name = f'update_board_{n}_script_'
            size = LEAVES[name][1]
            if demo:
                require(cursor == dispatch.CALLS[name], f'Unexpected location for {name}')
            pos = placement(match, name, size, 0, cursor, demo)
            entries[name] = cursor
            check_fields(pos, demo, entries)
            fields = pos['bindings']
            relative = sum(b['relative'] for b in fields)
            actual = len(fields) - relative, relative
            require(actual == {5: (32, 4), 7: (23, 3)}.get(n, (0, 0)), f'{name} fixups')
            absolute += actual[0]
            cursor += size
        require((cursor - start, absolute) == (length, count), f'{unit} size or sites')
    match, = proof['inputs'][2]['matches']
    pos = placement(match, DISPATCH, dispatch.SIZE, dispatch.PREFIX, cursor, demo)
    check_switch(pos, entries, demo)
    require(cursor + dispatch.SIZE == (dispatch.BASE + dispatch.SIZE if demo else harness['address']),
            'Unexpected script block end')
    return dict(code=sum(size for _, size, _ in RANGES), entries=len(entries),
                absolute=sum(count for _, _, count in RANGES), relative=33)


def verify(stage, rekit, reference=None, controls=None):
    for unit in OBJECTS:
        name = unit + '.obj'
        blob = (stage / name).read_bytes()
        if unit in SCRIPT_UNITS:
            verify_board_segments(blob, SCRIPT_UNITS[unit])
        if controls:
            require(parsed_leaf_object(blob) == parsed_leaf_object((controls / name).read_bytes()),
                    f'{name} differs from the exact control')
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown script runtime')
    header, digest = IMAGES[runtime]
    crt = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)',
                     (stage / 'scripts.map').read_text('ascii'), re.I | re.M)
    require(tuple(crt) == CRT, 'Unexpected CRT members')
    path = stage / 'scripts.exe'
    info = report(rekit, 'le-summary', path)
    require(info['sha256'] == digest and not info['issues'] and
            (info['header_offset'], info['objects'], info['pages'], info['records'],
             info['unique_sites'], info['cross_page_sites']) == (header, 2, 2, 148, 148, 0),
            'Unexpected script executable or LE layout')
    result = dict(sha256=digest, records=info['records'], trial=check_image(stage, rekit, path))
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_image(stage, rekit, reference, demo=True)
        require(result['trial'] == result['demo'], 'Script contributions changed')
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
        require(other == {k: v for k, v in result.items() if k != 'demo'}, 'Changed scripts trial')
        for unit in (*OBJECTS, 'scrhost'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(),
                    f'Changed object {name}')
    print(json.dumps(result, indent=2))
