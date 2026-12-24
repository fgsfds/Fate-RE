"""Check a gamecore archive or its native DOS/4G startup link after WMAKE."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

from check_library import CLIB105, LEGACY, compare_archive, compare_code
from verify import DEMO, report, require


UNITS = ('startgrp', 'levrest', 'levsave', 'proxupd', 'sprseq', 'plyrdist', 'statpan',
         'statadj', 'peffspn', 'melee', 'blast', 'event', 'reclook', 'spawn')
# Ordered CODE digests, segment attributes, public layouts and symbolic OMF fields.
SIGNATURE = '64849c2452139c770e0860b2ca0c8fed285daf5d8daef763508753059f147714'
START, SIZE, ABSOLUTE = 0x10010, 4497, 274
# Pinned CLIB3R -> linked image, native LE records and selected runtime members.
IMAGES = {
    CLIB105: ('48565d08b7b4d58efa7f71345680ca24c8f7d84b8738160d33c3e9470e77b705', 596, 98),
    LEGACY: ('7ea148bb568eb2ce8a8407b96a96388a122f16b7ef42db8d7ab69ed88eaf239d', 524, 87),
}


def check_placements(result, layouts, *, linked=False):
    matches = result['inputs'][0]['matches']
    require(len(matches) == len(UNITS), 'Missing archive placement')
    correlations = result['correlations']
    require(not correlations['conflicts'] and not correlations['competing_starts'],
            'Archive members disagree on placement or symbol bindings')
    first = cursor = None
    for ordinal, (match, layout) in enumerate(zip(matches, layouts, strict=True), 1):
        require(match['member']['ordinal'] == ordinal, 'Missing or repeated member')
        require(len(match['placements']) == 1, f'Ambiguous placement for {UNITS[ordinal - 1]}')
        position = match['placements'][0]
        if linked:
            require(position['wlink']['supported'], f'Map disagreement for {UNITS[ordinal - 1]}')
        if first is None:
            first = cursor = position['address']
        require(position['address'] == cursor and match['segment']['size'] == layout['size'],
                f'Non-contiguous member {UNITS[ordinal - 1]}')
        require(len(position['bindings']) == layout['fields'], 'Incomplete binding coverage')
        cursor += layout['size']
    require((first, cursor) == (START, START + SIZE), 'Unexpected startup range')
    publics = {m['placements'][0]['offset'] + p['offset']: p['name']
               for m in matches for p in m['publics'] if not p.get('local')}
    calls = []
    absolute = 0
    for match in matches:
        pos, = match['placements']
        for field in pos['bindings']:
            absolute += not field['relative']
            if 'segment' in field['target']:
                require(field['object'] == 1 and field['inferred_base'] == pos['offset'],
                        'Wrong local melee target')
            if field['relative'] and field['object'] == 1 and field.get('inferred_base') in publics:
                name = publics[field['inferred_base']]
                require(field['target'].get('external') == name, f'Unresolved internal call to {name}')
                calls.append(name)
    require(absolute == ABSOLUTE, 'Startup LE site count changed')
    require(sorted(calls) == ['adjust_status_value_', 'spawn_sprite_at_position_'],
            'Expected two calls to other gamecore members')
    return dict(start=hex(first), end_exclusive=hex(cursor), bytes=cursor - first, internal_calls=calls)


def check_startup(stage, rekit, layouts, demo_layout, comparison, controls):
    image = stage / 'startup.exe'
    link_map = stage / 'startup.map'
    library = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(library in IMAGES, 'Unknown startup runtime')
    digest, records, count = IMAGES[library]
    le = report(rekit, 'le-summary', image)
    require(le['sha256'] == digest and not le['issues'] and
            le['records'] == le['unique_sites'] == records, 'Changed DOS/4G executable or LE records')
    runtime = re.findall(r'^Module: .*?(clib3r|math387r|emu387|noemu387)\.lib\(([^)]+)\)',
                         link_map.read_text('ascii'), re.I | re.M)
    require(len(runtime) == count and ('clib3r', 'cstrt386') in runtime and
            [(lib, member) for lib, member in runtime if lib != 'clib3r'] == [('math387r', 'fchop')],
            'Unexpected CRT or math providers')
    result = report(rekit, 'omf-candidates', image, stage / 'gamecore.lib', stage / 'ksqrt.obj',
                    stage / 'gchost.obj', '--segment', '_TEXT', '--require-all-members',
                    '--wlink-map', link_map, '--wlink-aliases', stage / 'startup.rsp', '--require-clean-map')
    proof = result['wlink_map']
    require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
            (proof['supported_placements'], proof['public_names'], proof['referenced_names']) ==
            (16, 52, 169), 'Incomplete startup map evidence')
    require(check_placements(result, layouts, linked=True) == demo_layout,
            'Startup layout or internal calls differ from the demo')
    _, ksqrt, host = result['inputs']
    require(comparison['equal'] and comparison['control_sha256'] == digest and
            (comparison['external_names'], comparison['providers'], len(comparison['shared'])) ==
            (168, 144, 18), 'Unexpected shared targets or target objects')
    groups = {name: group['references'] for group in comparison['shared'] for name in group['references']}
    aliases = proof['aliases']
    require(len(aliases) == len({a['alias'] for a in aliases}) == 24, 'Missing or repeated WLINK alias')
    for alias in aliases:
        name, target = alias['alias'], alias['target']['symbol']
        require(alias['verified'] and name != target and target in groups.get(name, ()),
                f'Unverified startup alias {name}')
    for data, start, size in ((ksqrt, START + SIZE, 54), (host, START + SIZE + 54, 693)):
        match, = data['matches']
        pos, = match['placements']
        require(pos['wlink']['supported'] and (pos['address'], match['segment']['size']) == (start, size),
                'Unexpected Build or link-only support placement')
    if controls:
        compare_code(rekit, stage / 'ksqrt.obj', controls / 'ksqrt.obj')
    return dict(sha256=digest, records=records, runtime_members=count, aliases=len(aliases),
                external_names=comparison['external_names'], providers=comparison['providers'])


def verify(stage, rekit, *, demo=None, controls=None, startup=False):
    require(not startup or demo, 'The startup link check needs --reference for alias evidence')
    lib = stage / 'gamecore.lib'
    members = report(rekit, 'relocs', lib, '--members')
    require(tuple(PureWindowsPath(m['name']).stem.lower() for m in members) == UNITS,
            'Unexpected gamecore.lib members or order')
    layouts, counts = [], []
    fields = report(rekit, 'relocs', lib)
    # Preserve every symbolic field, including order, target, frame and addend.
    # Use physical ordinals so container timestamps and offsets do not enter the digest.
    for field in fields:
        field['member'] = field['member']['ordinal']
    for ordinal, unit in enumerate(UNITS, 1):
        obj = stage / (unit + '.obj')
        entry = report(rekit, 'omf-layout', lib, '--member', str(ordinal), '--segment', '_TEXT')
        del entry['member']
        layouts.append(entry)
        require(entry == report(rekit, 'omf-layout', obj, '--segment', '_TEXT'), f'{unit} loose layout')
        compare_code(rekit, obj, lib, '--actual-member', str(ordinal))
        if controls:
            control = controls / obj.name
            require(entry == report(rekit, 'omf-layout', control, '--segment', '_TEXT'), f'{unit} control layout')
            compare_code(rekit, obj, control)
        counts.append(dict(size=entry['layout']['size'], fields=entry['relocations']))
    signature = sha256(json.dumps([layouts, fields], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(signature == SIGNATURE, 'Changed CODE, public layout or ordered fixups')
    result = dict(members=len(layouts), publics=sum(len(e['layout']['publics']) for e in layouts),
                  code=sum(c['size'] for c in counts), fields=len(fields),
                  relative=sum(f['relative'] for f in fields), local=sum('segment' in f['target'] for f in fields),
                  signature=signature)
    if demo:
        require(sha256(demo.read_bytes()).hexdigest() == DEMO, 'Wrong demo')
        # Only the archive is common to both layouts. Check the host separately
        # in the map so its link-only stubs can never count as recovered source.
        options = ['--compare-providers', stage / 'startup.exe'] if startup else []
        reference = report(rekit, 'omf-candidates', demo, lib, '--segment', '_TEXT', *options)
        result['demo'] = check_placements(reference, counts)
        if startup:
            result['startup'] = check_startup(stage, rekit, counts, result['demo'],
                                              reference['provider_comparison'], controls)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--startup', action='store_true', help='Verify the complete startup link against --reference')
    parser.add_argument('--controls', type=Path, help='Optional exact-build directory of loose objects')
    parser.add_argument('--repeat', type=Path, help='A second fresh stage made with the same compiler')
    args = parser.parse_args()
    summary = verify(args.stage, args.rekit, demo=args.reference, controls=args.controls, startup=args.startup)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Repeat requires a different stage')
        repeat = verify(args.repeat, args.rekit, demo=args.reference, startup=args.startup)
        require(repeat == summary, 'Different gamecore verification results')
        for unit in UNITS + (('ksqrt', 'gchost') if args.startup else ()):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        summary['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'gamecore.lib')
    print(json.dumps(summary, indent=2))
