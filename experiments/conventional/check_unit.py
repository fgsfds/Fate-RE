"""Verify a completed WMAKE shared-return trial without supplying build inputs."""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import subprocess
import sys

from verify import CRT, DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from match_objects import read_object


GROUPS = {
    'walfrnt': ('wallfront_',),
    'planes': ('ceilscan_', 'florscan_'),
    'transcol': ('transmaskvline_', 'transmaskvline2_'),
    'loadart': ('loadtile_', 'allocatepermanenttile_', 'load_art_files_'),
    'clipline': ('clipinsideboxline_',),
    'scrncap': ('readpixel16_', 'screencapture_'),
    'tilecopy': ('copytilepiece_',),
    'maskdraw': ('drawmaskwall_',),
    'ceilspr': ('ceilspritescan_', 'ceilspritehline_'),
    'pushmove': ('pushmove_',),
    'rotpoint': ('rotatepoint_',),
    'palinit': ('initialize_color_lookup_', 'getclosestcol_'),
    'setbrigh': ('setbrightness_',),
    'fillpoly': ('fillpolygon_',),
}

CODE_SHA = 'a26dd5de3625be4540b99d6fdccd7bcb64ea12a8cdb0c5afb6dc37eb79d6cf38'
FIXUPS_SHA = 'd9ce6d29b13f62092a68b818747d3b3f05a0ec6d8f1322d31a54b57ad3e1e5bd'
ENGINE_SHA = '42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561'
RENAMES = {'load_art_files_': 'loadpics_', 'initialize_color_lookup_': 'initfastcolorlookup_',
           'draw_ega_text_': 'printext16_'}


@dataclass(frozen=True)
class Trial:
    unit: str
    archive: str | None
    groups: dict
    size: int
    absolute: int
    relative: int
    jumps: int
    exits: int
    code_sha: str
    fixups_sha: str


NATIVE = Trial('engunit', 'native.lib', GROUPS, 15718, 917, 108, 23, 17, CODE_SHA, FIXUPS_SHA)
MOVEMENT = Trial('moveunit', 'movement.lib', {
    'tilecopy': ('copytilepiece_',), 'vizporta': ('cansee_',),
    'cliplins': ('clipmove_', 'getcliplines_'), 'pushmove': ('pushmove_',),
    'zrange': ('getzrange_',), 'prepmir': ('preparemirror_',),
}, 10309, 235, 43, 5, 4,
    '16f08db72c6e38f5a1ad833ebae4d9ff98f9b04da8191594aa3f564febf8629f',
    '9787252e12a8f42e0e3bc0ae251a65f79874890438e165396d2d13c7069687d8')
EDITOR = Trial('editunit', 'editor.lib', {
    'editor16': ('drawline256_', 'drawline16_', 'qsetmode640350_', 'qsetmode640480_',
                 'clear2dscreen_', 'draw2dgrid_'),
    'screen2d': ('draw2dscreen_',),
}, 6593, 124, 19, 3, 1,
    '1613bd9606166009bd4020797d73519457ab8babbabee7c7e59491f059f13b52',
    '9073571edb80ce4e18ecbe7c3bdb5fc7a962fce293fffb2616ebe9b452fbe827')
EDITOR_IMAGE = '7b36a54fb0f5055b71ce6cb0c2fa68d796369babfa44d726da0401968831fe9e'
WALLS = Trial('wallunit', 'walls.lib',
              {'wcols100': ('wallscan_', 'maskwallscan_'), 'ega100': ('draw_ega_text_',)},
              6909, 371, 45, 7, 1,
              'cf78b288829d607f0183a281b17f1481d63458ae99d75d1b5ffd8ccd25ef2747',
              'cce95ea900df63e1c8d275ff839c70738056a3cfd380c1d40e2ff64f12bd8f32')


def compare(rekit, first, second, *options, different):
    args = [sys.executable, rekit, 'diff', first, second, '--segment', 'CODE', *options]
    result = subprocess.run(args, stdout=subprocess.PIPE)
    require(result.returncode == int(different), f'Unexpected diff result for {second.name} {options}')
    return json.loads(result.stdout)


def control_code(path, entry):
    """Join the local OMF reader's bytes to the plugin's layout and ordered fields."""
    module, = entry['modules']
    scope = module['scope']
    blob = path.read_bytes()
    require(module['member'] is None and sha256(blob).hexdigest() == module['sha256'],
            f'{path.name} split control changed')
    segments, _ = read_object(blob)
    code = bytes(segments[scope['segment']['segment']]['data'])
    require(len(code) == scope['layout']['size'] and sha256(code).hexdigest() == scope['segment_sha256'],
            f'{path.name} CODE readers disagree')
    return code, scope


def check_controls(rekit, obj, directory, fields, exits, trial, check_exit=None, *,
                   companions=(), adjust=None):
    """Compare consecutive controls and account for externalized returns."""
    names = (*trial.groups, *companions)
    require(len(names) == len(set(names)), 'Repeated split control')
    paths = [obj, *(directory / (unit + '.obj') for unit in names)]
    combined, *parts = report(rekit, 'omf-layouts', *paths, '--segment', 'CODE')['inputs']
    body, whole = control_code(obj, combined)
    require(whole['fields'] == fields and whole['segment_sha256'] == trial.code_sha,
            'Combined CODE or fixups changed during validation')
    publics = {p['name']: p['offset'] for p in whole['layout']['publics']}
    base = 0
    retained = []
    remaining = set(exits)
    controls = {name: control_code(path, entry)
                for name, path, entry in zip(names, paths[1:], parts, strict=True)}
    for unit, names in trial.groups.items():
        code, scope = controls[unit]
        origin = 0
        if adjust:
            code, scope, origin = adjust(unit, controls, base)
        layout = scope['layout']
        split = ('wallfront_', 'wallfront_geometry_') if unit == 'walfrnt' else names
        require(tuple(p['name'] for p in layout['publics']) == split and
                layout['publics'][0]['offset'] == origin, f'{unit} split layout')
        require(all(publics[name] == base + point['offset'] for name, point in zip(names, layout['publics'])),
                f'{unit} moved public')
        limit = base + len(code)
        if unit in ('vesainit', 'clpoly'):
            # The separate compiler output has a private six-byte restore. In
            # the renderer WCC386 branches to the same bytes in ceilspritescan.
            limit -= 1
            site = limit - 4
            owner = publics['ceilspritescan_'] + 214
            size = 1073 if unit == 'vesainit' else 3464
            require(len(code) == size and body[site - 1] == 0xe9
                    and exits.get(site) == (names[0], 'ceilspritescan_', 214)
                    and limit + int.from_bytes(body[site:limit], 'little', signed=True) == owner
                    and code[-6:] == body[owner:owner+6], f'{unit} shared return')
            remaining.remove(site)
            code = code[:-6]
        extra = {s for s in remaining if base <= s < limit}
        if unit == 'walfrnt':
            # The control separates its five register saves from the geometry.
            require(layout['size'] == 532 and layout['publics'][1]['offset'] == 5
                    and extra == {base + 528}, 'Wall ordering layout')
        cursor = 0
        for site in sorted(extra):
            pos = site - base
            require(cursor <= pos <= len(code) - 4 and code[cursor:pos] == body[base + cursor:site]
                    and code[pos:pos+4] != body[site:site+4], f'{unit} return at {pos:#x}')
            cursor = pos + 4
        require(code[cursor:] == body[base + cursor:base + len(code)], f'{unit} literal bytes')
        # A split control may already share a local return. Check both
        # destinations without introducing an external relocation.
        for pos, (symbol, delta, tail) in scope.get('local_returns', {}).items():
            site = base + pos
            target = publics[symbol] + delta
            require(site in extra and exits[site][1:] == (symbol, delta)
                    and body[site-1] == 0xe9 and body[target:target+len(tail)] == tail
                    and site + 4 + int.from_bytes(body[site:site+4], 'little', signed=True) == target
                    and all(f['site']+f['width'] <= pos-1 or f['site'] >= pos+4 for f in scope['fields']),
                    f'{unit} shared local restore')
            remaining.remove(site)
        for field in scope['fields']:
            site = base + field['site']
            require(0 <= field['site'] <= len(code) - field['width']
                    and field['section']['class'] == 'CODE', f'{unit} field')
            if site in extra:
                require(field['relative'] and field['width'] == 4 and field['kind'] == 'OMF:9'
                        and field['stored'] == '00000000' and field['addend'] == 0
                        and field['frame'].get('name') == 'FLAT' and field['target'].get('external'),
                        f'{unit} return operand')
                if check_exit is not None:
                    check_exit(site, field['target']['external'])
                if unit == 'walfrnt':
                    require(field['target']['external'] == 'ceiling_sprite_restore_registers_',
                            'Wall ordering external return')
                if unit == 'vizporta':
                    require(field['target']['external'] == 'finish_visibility_', 'Visibility external return')
                if unit == 'prepmir':
                    require(field['target']['external'] == 'preparemirror_restore_', 'Mirror external return')
                if unit == 'zrange':
                    require(field['target']['external'] == 'clipmove_return_', 'Height query external return')
                if unit == 'pushmove':
                    require(field['target']['external'] == 'finish_wall_push_', 'Wall push external return')
                if unit == 'fillpoly':
                    require(field['target']['external'] == 'finish_page_', 'Polygon external return')
                if unit == 'ega100':
                    require(field['target']['external'] == 'finish_ega_text_', 'EGA external return')
                remaining.remove(site)
            else:
                retained.append(dict(field, site=site, section=dict(field['section'], size=trial.size)))
        base = limit
    require(not remaining and base == trial.size and retained == fields, 'Split CODE or ordered fixups differ')


def check_historical(rekit, original, obj, exits):
    """Check common owners and identical return sequences in the pinned historical object."""
    require(sha256(original.read_bytes()).hexdigest() == ENGINE_SHA, 'Unknown historical object')
    sites = set()
    for name in sorted({source for source, _, _ in exits.values()}):
        result = compare(rekit, original, obj, '--public', RENAMES.get(name, name),
                         '--actual-public', name, '--arch', 'x86', different=True)
        evidence = result['shared_return_candidates']
        # The historical tile debug string was local to CONST.
        other = 2 if name == 'loadtile_' else 0
        require(evidence['other_byte_differences'] == other and not evidence['omitted'], name)
        for jump in evidence['jumps']:
            site = result['extents'][1]['start'] + jump['site']
            require(exits.get(site) == (name, jump['owner'], jump['owner_offset']), name)
            if name == 'wallfront_':
                require((jump['owner'], jump['owner_offset'], jump['site']) == ('ceilspritescan_', 214, 528)
                        and jump['return_bytes'] == '5d5f5e595bc3', 'Wrong wall ordering return')
            if name == 'rotatepoint_':
                require((jump['owner'], jump['owner_offset']) == ('clipinsideboxline_', 216)
                        and jump.get('stack_release_bytes') == jump.get('callee_cleanup_bytes') == 12,
                        'Point rotation must release 12 local bytes and 12 stack argument bytes')
            if name == 'getzrange_':
                require((jump['owner'], jump['owner_offset'], jump['site']) == ('clipmove_', 867, 2962)
                        and jump['return_bytes'] == '5d5f5ec21800' and jump['stack_release_bytes'] == 0
                        and jump['callee_cleanup_bytes'] == 24, 'Wrong height query epilogue')
            if name == 'pushmove_':
                require((jump['owner'], jump['owner_offset'], jump['site']) == ('copytilepiece_', 330, 995)
                        and jump['return_bytes'] == '5d5f5ec21000' and jump['stack_release_bytes'] == 0
                        and jump['callee_cleanup_bytes'] == 16, 'Wrong wall push epilogue')
            if name == 'fillpolygon_':
                require(jump['owner'] == 'transmaskvline_' and jump['owner_offset'] == 406
                        and jump['return_bytes'] == '5d5f5e5a595bc3', 'Wrong polygon epilogue')
            if name == 'draw_ega_text_':
                require(jump['owner'] == 'wallscan_' and jump['owner_offset'] == 3076
                        and jump['return_bytes'] == '5d5f5ec20800' and jump['stack_release_bytes'] == 0
                        and jump['callee_cleanup_bytes'] == 8, 'Wrong EGA return or stack cleanup')
            sites.add(site)
    require(sites == set(exits), 'Missing historical shared return')


def check_editor(stage, rekit, controls, historical, reference):
    """Check the archive member in the linked stage and optionally in the demo."""
    archive, exe, link_map = (stage / ('editor.' + ext) for ext in ('lib', 'exe', 'map'))
    info = report(rekit, 'le-summary', exe)
    require(not info['issues'] and info['sha256'] == EDITOR_IMAGE and
            (info['header_offset'], info['pages'], info['objects'], info['records'], info['unique_sites'])
            == (11392, 3, 2, 175, 175), 'Unexpected editor LE image')
    text = link_map.read_text(encoding='ascii')
    crt = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', text, re.I | re.M)
    require(tuple(crt) == CRT and text.count(r'Module: editor.lib(C:\editunit.c)') == 1,
            'Unexpected editor member or CRT selection')

    def placement(image, address, *options):
        sources = [archive, stage / 'edhost.obj'] if options else [archive]
        result = report(rekit, 'omf-candidates', image, *sources, '--segment', '_TEXT', *options)
        match, = result['inputs'][0]['matches']
        position, = match['placements']
        fields = position['bindings']
        calls = Counter(b['target']['external'] for b in fields if b['relative'])
        require(match['segment']['size'] == EDITOR.size and position['address'] == address
                and len(fields) == EDITOR.absolute + EDITOR.relative
                and calls == dict(drawline16_=12, faketimerhandler_=5, clear2dscreen_=1, draw2dgrid_=1),
                f'Unexpected editor placement or bindings in {image.name}')
        if options:
            caller, = result['inputs'][1]['matches']
            host, = caller['placements']
            require(host['wlink']['supported'] and
                    [(b['target']['external'], b['relative']) for b in host['bindings']]
                    == [('_qsetmode', False), ('draw2dscreen_', True)], 'Editor driver bindings')
            proof = result['wlink_map']
            require(position['wlink']['supported'] and not proof['diagnostics'] and not proof['unsupported_inputs']
                    and (proof['supported_placements'], proof['public_names'], proof['referenced_names'])
                    == (2, 9, 35), 'Editor map coverage')

    placement(exe, 0x10036, '--wlink-map', link_map, '--require-clean-map')
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        placement(reference, 0x5446b)
    prefix, last = EDITOR.groups.values()
    if historical:
        require(sha256(historical.read_bytes()).hexdigest() == ENGINE_SHA, 'Unknown historical object')
    # These public functions are contiguous in both the historical object
    # and the demo. No substituted return operands are needed.
    pairs = [(historical, prefix + last, EDITOR.size)]
    if controls:
        pairs.append((controls / 'editor16.obj', prefix + last, EDITOR.size))
    for source, names, size in pairs:
        if source:
            args = [a for name in names for a in ('--public', name)]
            diff = compare(rekit, source, stage / 'editunit.obj', *args, different=False)
            require(diff['expected_size'] == diff['actual_size'] == size and diff['public_offsets_equal']
                    and diff['relocations_equal'] and not diff['different_bytes'], 'Editor source mismatch')
    return dict(image=info['sha256'], records=info['records'],
                host=sha256((stage / 'edhost.obj').read_bytes()).hexdigest())


def check_wall_ordering(obj, reference, public_layout):
    """Exercise the ordinary C entry and real shared exit from the combined object."""
    import check_wallfront as wall
    from verify_c_leaf import bind_leaf_details, DATA_OFFSETS, FUNCTION_ADDRESSES

    original = reference.read_bytes()
    require(sha256(original).hexdigest() == DEMO, 'Unknown reference')
    image = wall.image(original)
    offsets = {p['name']: p['offset'] for p in public_layout}
    data = {name: wall.DS + value for name, value in DATA_OFFSETS.items()}
    blob = obj.read_bytes()
    for base in (wall.ENTRY, 0x330000):
        owner = base + offsets['ceilspritescan_']
        code, fields = bind_leaf_details(blob, 'wallfront_', data, address=base, functions=FUNCTION_ADDRESSES)
        scan, _ = bind_leaf_details(blob, 'ceilspritescan_', data, address=owner, functions=FUNCTION_ADDRESSES)
        restore = owner + 214
        tail = scan[214:]
        require(len(code) == wall.SIZE and len(fields) == 10
                and code[:-4] == image[wall.ENTRY:wall.ENTRY + wall.SIZE - 4]
                and base + len(code) + int.from_bytes(code[-4:], 'little', signed=True) == restore
                and tail == image[wall.RESTORE:wall.RESTORE + 6], 'Wall ordering code or destination')
        for name, second, camera, expected in wall.CASES:
            require(wall.run_case(code, tail, second, camera, entry=base, restore=restore) == expected, name)


def check_native_returns(scan, jumps, exits):
    require(scan['decoded_publics'] == 21 and not any(scan[k] for k in
            ('omitted', 'ambiguous_or_empty', 'incomplete_publics')), 'Incomplete engine return scan')
    # One branch enters the timer call *before* the register restores.
    calls = [j for j in jumps if j['target_mnemonic'] == 'call']
    require(len(calls) == 1 and calls[0]['site'] == 3794 and calls[0]['target'] == 2142
            and calls[0]['mnemonic'] == 'jge', 'Wrong floor scan handoff')
    expected = {(j['site'], j['target']) for j in jumps if j['target_mnemonic'] != 'call'}
    require(len(expected) == 22 and expected == {(r['instruction'], r['destination']) for r in scan['jumps']},
            'Return scan differs from full instruction decode')
    require(exits.get(528) == ('wallfront_', 'ceilspritescan_', 214), 'Wrong wall ordering return owner')
    wall, = [row for row in scan['jumps'] if row['caller'] == 'wallfront_']
    require(wall['return_bytes'] == '5d5f5e595bc3' and wall['destination'] == 10318
            and wall['callee_cleanup_bytes'] == wall['stack_release_bytes'] == 0, 'Wall register restore')


def split_exits(layout, trial):
    """Separate compiler-local branches between formerly independent objects."""
    group = {name: unit for unit, names in trial.groups.items() for name in names}
    require(layout['layout']['size'] == trial.size and [p['name'] for p in layout['layout']['publics']]
            == list(group), 'Public order')
    jumps = [j for j in layout['slice']['x86_32']['jumps'] if j.get('cross_public')]
    exits = {}
    for jump in jumps:
        source, = jump['source_public']['names']
        owner, = jump['target_public']['names']
        require(jump['boundary'] == 'start', 'Shared jump misses an instruction boundary')
        if group[source] != group[owner]:
            require(jump['immediate_width'] == 4, 'Unexpected branch width')
            exits[jump['next_site'] - 4] = (source, owner, jump['target_public']['delta'])
    require(len(jumps) == trial.jumps and len(exits) == trial.exits, 'Unexpected cross-public jumps')
    return jumps, exits


def check(stage, rekit, controls=None, historical=None, *, trial=NATIVE, reference=None):
    obj, archive = stage / (trial.unit + '.obj'), stage / trial.archive
    members = report(rekit, 'relocs', archive, '--members')
    require(len(members) == 1 and PureWindowsPath(members[0]['name']).stem.lower() == trial.unit,
            'Unexpected archive members')
    archived = compare(rekit, obj, archive, '--actual-member', '1', different=False)
    require(archived['segment_sha256'] == [trial.code_sha] * 2 and archived['relocations_equal'],
            'Combined CODE or archived fixups differ')
    fields = report(rekit, 'relocs', obj)
    digest = sha256(json.dumps(fields, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(len(fields) == trial.absolute + trial.relative and sum(f['relative'] for f in fields) == trial.relative
            and digest == trial.fixups_sha, 'Ordered OMF fixups differ')
    options = ['--segment', 'CODE', '--slice', '0', str(trial.size), '--x86-32-from', '0']
    if trial == NATIVE:
        options.append('--x86-32-returns')
    layout = report(rekit, 'omf-layout', obj, *options)
    packed = report(rekit, 'omf-layout', archive, '--member', '1', *options)
    member = packed.pop('member')
    require(member.pop('library_sha256') == sha256(archive.read_bytes()).hexdigest()
            and member == members[0] and packed == layout, 'Archive layout differs from loose object')
    jumps, exits = split_exits(layout, trial)
    if trial == NATIVE:
        check_native_returns(layout['shared_return_candidates'], jumps, exits)
    if trial == MOVEMENT:
        require([(j['next_site'], j['target_public']['delta']) for j in jumps] ==
                [(818, 330), (5632, 867), (6631, 330), (9597, 867), (10309, 867)] and
                exits == {814: ('cansee_', 'copytilepiece_', 330),
                          6627: ('pushmove_', 'copytilepiece_', 330),
                          9593: ('getzrange_', 'clipmove_', 867),
                          10305: ('preparemirror_', 'clipmove_', 867)}, 'Wrong movement return sites')
    result = dict(code=trial.size, absolute=trial.absolute, relative=trial.relative, shared_returns=len(exits),
                  owners=Counter(owner for _, owner, _ in exits.values()))
    if trial == MOVEMENT:
        # getcliplines already shared clipmove's restore in the split control.
        result['shared_returns'] = len(jumps)
        result['owners'] = Counter(j['target_public']['names'][0] for j in jumps)
    if trial == EDITOR:
        require([p['offset'] for p in layout['layout']['publics']] == [0, 1123, 2348, 2491, 2743, 2841, 3516]
                and [(j['next_site'], j['target_public']['delta']) for j in jumps]
                == [(2348, 1117), (3516, 1117), (6593, 1117)]
                and exits == {6589: ('draw2dscreen_', 'drawline256_', 1117)}, 'Editor returns')
        result.update(check_editor(stage, rekit, controls, historical, reference))
        result['shared_returns'] = len(jumps)
        result['owners'] = Counter(j['target_public']['names'][0] for j in jumps)
    else:
        if reference:
            require(trial == NATIVE, '--reference requires --editor or the native engine trial')
            check_wall_ordering(obj, reference, layout['layout']['publics'])
        if controls:
            check_controls(rekit, obj, controls, fields, exits, trial)
        if historical:
            check_historical(rekit, historical, obj, exits)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--movement', action='store_const', dest='trial', const=MOVEMENT,
                      help='Check the shared movement and height query return')
    mode.add_argument('--editor', action='store_const', dest='trial', const=EDITOR,
                      help='Check the linked editor stage with either compiler')
    parser.add_argument('--reference', type=Path, help='Verify native wall ordering or the editor archive against the pinned demo')
    mode.add_argument('--walls', action='store_const', dest='trial', const=WALLS,
                      help='Check the 10.0a walls stage')
    parser.add_argument('--controls', type=Path, help='Split objects directory (wat100a for --walls)')
    parser.add_argument('--historical', type=Path, help='Original October 1995 ENGINE.OBJ')
    parser.add_argument('--repeat', type=Path, help='A second clean stage for the same target')
    parser.set_defaults(trial=NATIVE)
    args = parser.parse_args()
    trial = args.trial
    result = check(args.stage, args.rekit, args.controls, args.historical, trial=trial, reference=args.reference)
    if args.repeat:
        first, second = [p / (trial.unit + '.obj') for p in (args.stage, args.repeat)]
        require(not first.samefile(second), 'Repeated object must be independent')
        require(check(args.repeat, args.rekit, trial=trial) == result and first.read_bytes() == second.read_bytes(),
                'Combined object changed across clean builds')
    print(json.dumps(result, indent=2))
