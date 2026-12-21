"""Verify a completed WMAKE shared-return trial without supplying build inputs."""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import subprocess
import sys

from verify import report, require


GROUPS = {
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

CODE_SHA = '2c234472960ef9c68bd47a0b008c5ec798e1e77b8ff66991b5fff1b66106a97d'
FIXUPS_SHA = '255917cc81d2e50e4bcd0f938f9645408a20059e4938c509989054758c14189d'
ENGINE_SHA = '42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561'
RENAMES = {'load_art_files_': 'loadpics_', 'initialize_color_lookup_': 'initfastcolorlookup_',
           'draw_ega_text_': 'printext16_'}


@dataclass(frozen=True)
class Trial:
    unit: str
    archive: str
    groups: dict
    size: int
    absolute: int
    relative: int
    jumps: int
    exits: int
    code_sha: str
    fixups_sha: str


NATIVE = Trial('engunit', 'native.lib', GROUPS, 15186, 907, 108, 22, 16, CODE_SHA, FIXUPS_SHA)
MOVEMENT = Trial('moveunit', 'movement.lib',
                 {'cliplins': ('clipmove_', 'getcliplines_'), 'zrange': ('getzrange_',)},
                 7780, 162, 29, 2, 1,
                 '69c58edc85fb20f75367a88d2a24c5b180100801e84603c3e0da3cb18ca1ce93',
                 'e92be32e12cfee822db1162a8e59d3426c24869c84ecead20c89ea4f66ab9190')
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


def check_controls(rekit, obj, directory, fields, exits, trial):
    """Compare full consecutive objects. Only externalized return operands may differ."""
    base = 0
    retained = []
    remaining = set(exits)
    for unit, names in trial.groups.items():
        control = directory / (unit + '.obj')
        layout = report(rekit, 'omf-layout', control, '--segment', 'CODE')['layout']
        require(tuple(p['name'] for p in layout['publics']) == names and
                layout['publics'][0]['offset'] == 0, f'{unit} split layout')
        limit = base + layout['size']
        extra = {s for s in remaining if base <= s < limit}
        options = [option for name in names for option in ('--public', name)]
        result = compare(rekit, obj, control, *options, different=bool(extra))
        require(result.get('public_offsets_equal', True), f'{unit} moved public')
        require(result['expected_size'] == result['actual_size'] == layout['size'], f'{unit} extent')
        allowed = {s - base + off for s in extra for off in range(4)}
        changed = {i for lo, hi in result['ranges'] for i in range(lo, hi)}
        require(len(changed) == result['different_bytes'] and changed <= allowed, f'{unit} bytes')
        for field in report(rekit, 'relocs', control):
            site = base + field['site']
            require(base <= site < limit and field['section']['class'] == 'CODE', f'{unit} field')
            if site in extra:
                require(field['relative'] and field['width'] == 4 and field['kind'] == 'OMF:9'
                        and field['stored'] == '00000000' and field['addend'] == 0
                        and field['frame'].get('name') == 'FLAT' and field['target'].get('external'),
                        f'{unit} return operand')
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


def check(stage, rekit, controls=None, historical=None, *, trial=NATIVE):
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
    layout = report(rekit, 'omf-layout', obj, *options)
    packed = report(rekit, 'omf-layout', archive, '--member', '1', *options)
    member = packed.pop('member')
    require(member.pop('library_sha256') == sha256(archive.read_bytes()).hexdigest()
            and member == members[0] and packed == layout, 'Archive layout differs from loose object')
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
    if trial == MOVEMENT:
        require([(j['next_site'], j['target_public']['delta']) for j in jumps] == [(4814, 867), (7780, 867)]
                and exits == {7776: ('getzrange_', 'clipmove_', 867)}, 'Wrong movement return sites')
    if controls:
        check_controls(rekit, obj, controls, fields, exits, trial)
    if historical:
        check_historical(rekit, historical, obj, exits)
    return dict(code=trial.size, absolute=trial.absolute, relative=trial.relative, shared_returns=len(exits),
                owners=Counter(owner for _, owner, _ in exits.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--movement', action='store_true', help='Check the shared movement and height query return')
    mode.add_argument('--walls', action='store_true', help='Check the 10.0a walls stage')
    parser.add_argument('--controls', type=Path, help='Split objects directory (wat100a for --walls)')
    parser.add_argument('--historical', type=Path, help='Original October 1995 ENGINE.OBJ')
    parser.add_argument('--repeat', type=Path, help='A second clean stage for the same target')
    args = parser.parse_args()
    trial = MOVEMENT if args.movement else WALLS if args.walls else NATIVE
    result = check(args.stage, args.rekit, args.controls, args.historical, trial=trial)
    if args.repeat:
        first, second = [p / (trial.unit + '.obj') for p in (args.stage, args.repeat)]
        require(not first.samefile(second), 'Repeated object must be independent')
        require(check(args.repeat, args.rekit, trial=trial) == result and first.read_bytes() == second.read_bytes(),
                'Combined object changed across clean builds')
    print(json.dumps(result, indent=2))
