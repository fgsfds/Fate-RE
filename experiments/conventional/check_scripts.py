"""Check script dispatch, board loading and status across one native DOS link."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from check_storage import data_scopes
from check_library import CLIB105, LEGACY
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import bind_level_script_dispatch as dispatch
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, parsed_leaf_object
from verify_c_suite import SCRIPT_UNITS, verify_board_segments

CRT = tuple('''
    sprintf printf exit strcpy strcat strlen labs cstrt386 prtf iob fprtf cmain386 inirt386 seg386
    crwd386 itoa noefgfmt ltoa toupper stinit fputc ioalloc flush stack386 cinit ___argc xmsg
    initfile ioexit seterrno chktty nmalloc qwrit lseek amblksiz enterdb allocfp fclose errno
    isatt memalloc grownear nmemneed heapmod iomode dosret set386 nfree gtpid ftell _clse
    remove minreal heapen sbrk386 __stos tell unlnk
'''.split())
IMAGES = {
    CLIB105: (11392, 769, '3995e4cda4740ba78676fa4f384b983dc0833482439efc15175f04e987678238'),
    LEGACY: (10832, 768, 'bb7f32a736cffa3ea81133ee8c6bf8070b48f78a8f3495b0bd225bb2c02d0fad'),
}
OBJECTS = ('lvlstub', 'boards', 'brdsp')
# Demo position, segment length, absolute fields, calls and public offsets.
GAME = {
    'boardact': (0x26749, 737, 46, 8, {'restore_board_actor_sprites_': 0, 'report_game_error_': 698}),
    'numboard': (0x276e5, 935, 81, 13, {'load_numbered_board_': 0}),
    'adjpstat': (0x29317, 308, 23, 6, {'adjust_player_status_': 0}),
    'prjhit': (0x13115, 941, 61, 10, {'apply_projectile_hit_': 0, 'update_projectiles_': 290}),
    'floupd': (0x136af, 433, 23, 8, {'update_float_sprites_': 0, 'spawn_float_sprite_': 163}),
    'telterm': (0x13d9f, 334, 24, 5, {'check_teleport_terminals_': 0}),
    'savboard': (0x13eed, 582, 41, 14, {'save_level_and_load_board_': 0,
                                       'discard_level_and_load_board_': 349}),
    'gamup': (0x14133, 1245, 113, 20, {'update_gameplay_': 0}),
    'actdisp': (0x14610, 647, 31, 22, {'dispatch_actor_update_': 0}),
}
ENGINE = {
    'inside': (0x4c88f, 189, 6, 0, {'inside_': 0}),
    'updsect': (0x542c4, 184, 5, 3, {'updatesector_': 0}),
    'krand': (0x562e5, 20, 2, 0, {'krand_': 0}),
}
SUPPORT = {
    'ksqrt': (0x4ca38, 54, 2, 0, {'ksqrt_': 0}),
    'statadj': (0x1092e, 203, 14, 2, {'adjust_status_value_': 0}),
    'randcrt': (0x602ca, 58, 1, 2, {'initrandnext_': 0, 'rand_': 6, 'srand_': 42}),
}
CODE = GAME | ENGINE | SUPPORT
STATE = '604033e38a7250fd009122318cbbe454be09acffad7e1c5371f7c43b7a5064a9'
# Initialized size, public count and trial and demo offsets in LE object two.
STORAGE = {'actstate': (2431, 13, 0x58, 0x225d), 'termdata': (3864, 11, 0x9d8, 0x3e04)}
# Only two adjacent hooks precede the puzzle and encounter in the demo.
RANGES = [(0x1dae8, 2, 0), (0x1e41d, 815, 55), (dispatch.BASE, dispatch.SIZE, 34)]
RANGES.extend(row[:3] for row in GAME.values())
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


def check_fields(pos, demo, entries, uses):
    for field in pos['bindings']:
        name = field['target'].get('external')
        if not name:
            require(not field['relative'] and field['object'] == 1 and
                    field['inferred_base'] == pos['offset'], 'Switch points outside its segment')
            continue
        uses[name] += 1
        if field['relative']:
            require(field['object'] == 1 and not field['addend'], f'Invalid call to {name}')
            address = 0x10000 + field['offset']
            require(address == entries.setdefault(name, address), f'Call missed entry {name}')
            if demo:
                require(address == TARGETS[name], f'Wrong call target {name}')
        else:
            base = field['inferred_base']
            require(field['object'] == 2 and base == entries.setdefault(name, base) and
                    (not demo or base == TARGETS[name]),
                    f'Unexpected data base for {name}')


def check_switch(pos, entries, demo, uses):
    fields = pos['bindings']
    check_fields(pos, demo, entries, uses)
    table = [(b['site'], b['addend']) for b in fields if 'segment' in b['target']]
    require(table == [(4 * i, 212 + 10 * i) for i in range(25)] + [(208, 0)],
            'Unexpected switch destinations or table pointer')
    calls = [(b['site'], b['target']['external']) for b in fields if b['relative']]
    require(calls == [(169, 'dispatch_actor_update_')] +
            [(213 + 10 * i, f'update_board_{i + 1}_script_') for i in range(25)],
            'Wrong actor or board calls')
    require(len(fields) == 60, 'Unexpected dispatcher fixup count')


def check_map(proof, expected):
    info = proof['wlink_map']
    require(not info['unsupported_inputs'] and not info['diagnostics'] and
            (info['supported_placements'], info['public_names'], info['referenced_names']) == expected,
            'Incomplete script map')


def check_loading(stage, rekit, path, args, demo, start):
    # Search the complete image separately so the tiny script returns stay bounded.
    proof = report(rekit, 'omf-candidates', path, *(stage / (u + '.obj') for u in CODE),
                   *([] if demo else [stage / 'scrhost.obj']), *args, '--all-code',
                   *(arg for unit in STORAGE for arg in ('--with-data', '2', stage / (unit + '.obj'))))
    if not demo:
        check_map(proof, (18, 91, 205))
    objects = proof['inputs'][:-len(STORAGE)]
    entries = {}
    for obj, (unit, (size, count, trial, original)) in zip(
            proof['inputs'][-len(STORAGE):], STORAGE.items(), strict=True):
        match, = obj['matches']
        data, = match['placements']
        require(match['segment']['size'] == size and len(match['publics']) == count and
                data['offset'] == (original if demo else trial) and not data['bindings'] and
                (demo or data['wlink']['supported']), f'Changed {unit} data')
        for public in match['publics']:
            name = public['name']
            require(name not in entries, f'Duplicate initialized public {name}')
            entries[name] = data['offset'] + public['offset']
    cursor = start
    positions = []
    if not demo:
        harness, = objects.pop()['matches']
    for obj, (unit, (address, size, absolute, relative, names)) in zip(objects, CODE.items(), strict=True):
        match, = obj['matches']
        pos, = match['placements']
        require(pos['address'] == (address if demo else cursor) and
                match['segment']['size'] == size and (demo or pos['wlink']['supported']),
                f'Changed {unit} placement')
        require({p['name']: p['offset'] for p in match['publics']} == names and
                all(not p['local'] for p in match['publics']), f'Unexpected {unit} entries')
        for name, offset in names.items():
            entries[name] = pos['address'] + offset
        fields = pos['bindings']
        require(len(fields) == absolute + relative and sum(b['relative'] for b in fields) == relative
                and all('external' in b['target'] for b in fields), f'Unexpected {unit} fields')
        positions.append(pos)
        cursor += size
    if not demo:
        host, = harness['placements']
        require(host['wlink']['supported'] and host['address'] == cursor and
                harness['segment']['size'] == 569, 'Unexpected script harness')
        for public in harness['publics']:
            entries[public['name']] = cursor + public['offset']
    uses = Counter()
    for pos in positions:
        check_fields(pos, demo, entries, uses)
    # Every consumer uses the same base. Count member addends separately
    # to catch accesses that still fall inside the correct object.
    def offsets(symbol):
        return sorted(b['addend'] for pos in positions for b in pos['bindings']
                      if b['target'].get('external') == symbol)

    require(offsets('_actor_tiles') == [0, 0, 2, 2, 4, 4, 6, 6, 8, 8, 10, 10, 12, 9018, 9018],
            'Unexpected tile row or actor health field')
    require(offsets('_level_icons') == [0, 0, 2, 2, 4, 4], 'Unexpected inventory fields')
    require(offsets('_teleport_terminals') == list(range(0, 24, 4)), 'Unexpected terminal fields')
    return entries, uses


def check_image(stage, rekit, path, *, demo=False):
    args = [] if demo else ['--wlink-map', stage / 'scripts.map', '--require-clean-map']
    first, end = (0x1dae8, 0x1e91a) if demo else (0x10010, 0x1050f)
    proof = report(rekit, 'omf-candidates', path, *(stage / (u + '.obj') for u in OBJECTS),
                   *args, '--all-code', '--min-literal-bytes', '1', '--target-range',
                   str(first - 0x10000), str(end - first))
    if not demo:
        check_map(proof, (24, 24, 62))
    entries, uses = check_loading(stage, rekit, path, args, demo, end)
    cursor = first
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
            check_fields(pos, demo, entries, uses)
            fields = pos['bindings']
            relative = sum(b['relative'] for b in fields)
            actual = len(fields) - relative, relative
            require(actual == {5: (32, 4), 7: (23, 3)}.get(n, (0, 0)), f'{name} fixups')
            absolute += actual[0]
            cursor += size
        require((cursor - start, absolute) == (length, count), f'{unit} size or sites')
    match, = proof['inputs'][2]['matches']
    pos = placement(match, DISPATCH, dispatch.SIZE, dispatch.PREFIX, cursor, demo)
    check_switch(pos, entries, demo, uses)
    require(cursor + dispatch.SIZE == end, 'Unexpected script block end')
    expected = {
        'updatesector_': 4, 'inside_': 3, 'krand_': 1, 'report_game_error_': 8,
        'restore_board_actor_sprites_': 1, 'check_teleport_terminals_': 1,
        'update_float_sprites_': 1, 'update_projectiles_': 1, 'apply_projectile_hit_': 1,
        'dispatch_actor_update_': 1, 'save_level_and_load_board_': 1,
        'adjust_status_value_': 2, 'rand_': 2, 'initrandnext_': 2, 'labs_': 6,
        '_animatecnt': 1, '_advance_clock': 3, '_actor_templates': 16,
        '_board_script_sprites': 2, '_right_icon': 7,
    }
    require(all(uses[key] == value for key, value in expected.items()), 'Changed board bindings')
    return dict(code=sum(size for _, size, _ in RANGES), scripts=sum(map(len, SCRIPT_UNITS.values())),
                absolute=sum(count for _, _, count in RANGES),
                relative=33 + sum(row[3] for row in GAME.values()))


def check_crt(stage, rekit, runtime, path, demo=False):
    # Three same-named modules expose both an exact prefix and two misses.
    # Ordinals select original library members only for post-link inspection.
    if runtime == LEGACY:
        ordinals = '108,206,299'
        expected = {'strcat': (55, 0, 0), 'seterrno': (59, 1, 3), 'nfree': (94, 6, 1)}
    else:
        ordinals = '85,193,429'
        expected = {'strcat': (51, 0, 0), 'seterrno': (52, 0, 3), 'nfree': (130, 8, 1)}
        if demo:
            expected = {'seterrno': expected['seterrno']}
    args = [] if demo else ['--wlink-map', stage / 'scripts.map', '--require-clean-map',
                            '--require-all-members']
    scan = report(rekit, 'omf-candidates', path, stage / 'lib386/dos/clib3r.lib',
                  '--segment', '_TEXT', '--members', ordinals, *args)
    lib, = scan['inputs']
    require(lib['counts']['compared'] == 3 and not lib['skipped'], 'Incomplete CRT comparison')
    addresses = {'strcat': 0x60223, 'seterrno': 0x64689, 'nfree': 0x6170a}
    found = {}
    for match in lib['matches']:
        name = match['member']['name']
        pos, = match['placements']
        require(pos['address'] == addresses[name] if demo else pos['wlink']['supported'],
                f'Unconfirmed {name} member')
        calls = sum(b['relative'] for b in pos['bindings'])
        found[name] = match['segment']['size'], len(pos['bindings']) - calls, calls
    require(found == expected, 'Changed string, error or allocator runtime member')
    return {name: row[0] for name, row in found.items()}


def verify(stage, rekit, reference=None, controls=None):
    data_scopes(stage, rekit, controls, STORAGE, STATE)
    for unit in (*OBJECTS, *CODE):
        name = unit + '.obj'
        blob = (stage / name).read_bytes()
        if unit in SCRIPT_UNITS:
            verify_board_segments(blob, SCRIPT_UNITS[unit])
        if controls:
            require(parsed_leaf_object(blob) == parsed_leaf_object((controls / name).read_bytes()),
                    f'{name} differs from the exact control')
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown script runtime')
    header, records, digest = IMAGES[runtime]
    crt = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)',
                     (stage / 'scripts.map').read_text('ascii'), re.I | re.M)
    require(tuple(crt) == CRT, 'Unexpected CRT members')
    path = stage / 'scripts.exe'
    info = report(rekit, 'le-summary', path)
    require(info['sha256'] == digest and not info['issues'] and
            (info['header_offset'], info['objects'], info['pages'], info['records'],
             info['unique_sites'], info['cross_page_sites']) == (header, 2, 7, records, records - 1, 1),
            'Unexpected script executable or LE layout')
    result = dict(sha256=digest, records=info['records'], trial=check_image(stage, rekit, path),
                  runtime=check_crt(stage, rekit, runtime, path))
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['runtime_in_demo'] = check_crt(stage, rekit, runtime, reference, demo=True)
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
        expected = {k: v for k, v in result.items() if k not in ('demo', 'runtime_in_demo')}
        require(other == expected, 'Changed scripts trial')
        for unit in (*OBJECTS, *CODE, *STORAGE, 'scrhost'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(),
                    f'Changed object {name}')
    print(json.dumps(result, indent=2))
