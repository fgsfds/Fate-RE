"""Check a WMAKE native stage without supplying any inputs to the build."""
import argparse
from collections import Counter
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
    'maskdraw': ('drawmaskwall_',),
    'ceilspr': ('ceilspritescan_', 'ceilspritehline_'),
    'rotpoint': ('rotatepoint_',),
    'palinit': ('initialize_color_lookup_', 'getclosestcol_'),
    'setbrigh': ('setbrightness_',),
}

CODE_SHA = '6328e0f6112275663995ed13e7d6f0e39ba726dda49babee0bf8ad24870de24c'
FIXUPS_SHA = '582f118668db8dbab77166012ec8715fad157e241b88a0dcd5ac2ccc324e90ee'
ENGINE_SHA = '42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561'
RENAMES = {'load_art_files_': 'loadpics_', 'initialize_color_lookup_': 'initfastcolorlookup_'}


def compare(rekit, first, second, *options, different):
    args = [sys.executable, rekit, 'diff', first, second, '--segment', 'CODE', *options]
    result = subprocess.run(args, stdout=subprocess.PIPE)
    require(result.returncode == int(different), f'Unexpected diff result for {second.name} {options}')
    return json.loads(result.stdout)


def check_controls(rekit, obj, directory, fields, exits):
    """Compare full consecutive objects. Only externalized return operands may differ."""
    base = 0
    retained = []
    remaining = set(exits)
    for unit, names in GROUPS.items():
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
                remaining.remove(site)
            else:
                retained.append(dict(field, site=site, section=dict(field['section'], size=11825)))
        base = limit
    require(not remaining and base == 11825 and retained == fields, 'Split CODE or ordered fixups differ')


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
            sites.add(site)
    require(sites == set(exits), 'Missing historical shared return')


def check(stage, rekit, controls=None, historical=None):
    obj, archive = stage / 'engunit.obj', stage / 'native.lib'
    members = report(rekit, 'relocs', archive, '--members')
    require(len(members) == 1 and PureWindowsPath(members[0]['name']).stem.lower() == 'engunit',
            'Unexpected archive members')
    archived = compare(rekit, obj, archive, '--actual-member', '1', different=False)
    require(archived['segment_sha256'] == [CODE_SHA, CODE_SHA], 'Combined CODE differs')
    fields = report(rekit, 'relocs', obj)
    digest = sha256(json.dumps(fields, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(len(fields) == 888 and sum(f['relative'] for f in fields) == 88
            and digest == FIXUPS_SHA, 'Ordered OMF fixups differ')
    layout = report(rekit, 'omf-layout', obj, '--segment', 'CODE',
                    '--slice', '0', '11825', '--x86-32-from', '0')
    group = {name: unit for unit, names in GROUPS.items() for name in names}
    require(layout['layout']['size'] == 11825 and [p['name'] for p in layout['layout']['publics']]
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
    require(len(jumps) == 20 and len(exits) == 14, 'Unexpected cross-public jumps')
    if controls:
        check_controls(rekit, obj, controls, fields, exits)
    if historical:
        check_historical(rekit, historical, obj, exits)
    return dict(code=11825, absolute=800, relative=88, shared_returns=len(exits),
                owners=Counter(owner for _, owner, _ in exits.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--controls', type=Path, help='Accepted split build directory')
    parser.add_argument('--historical', type=Path, help='Original October 1995 ENGINE.OBJ')
    parser.add_argument('--repeat', type=Path, help='A second clean native stage')
    args = parser.parse_args()
    result = check(args.stage, args.rekit, args.controls, args.historical)
    if args.repeat:
        first, second = [p / 'engunit.obj' for p in (args.stage, args.repeat)]
        require(not first.samefile(second), 'Repeated object must be independent')
        require(check(args.repeat, args.rekit) == result and first.read_bytes() == second.read_bytes(),
                'Combined object changed across clean builds')
    print(json.dumps(result, indent=2))
