"""Verify completed gamecore archives without constructing or patching any object."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

from check_library import compare_archive, compare_code
from verify import DEMO, report, require


UNITS = ('startgrp', 'levrest', 'levsave', 'proxupd', 'sprseq', 'plyrdist', 'statpan',
         'statadj', 'peffspn', 'melee', 'blast', 'event', 'reclook', 'spawn')
# Ordered CODE digests, segment attributes, public layouts and symbolic OMF fields.
SIGNATURE = '64849c2452139c770e0860b2ca0c8fed285daf5d8daef763508753059f147714'


def check_demo(rekit, lib, layouts, demo):
    require(sha256(demo.read_bytes()).hexdigest() == DEMO, 'Wrong demo')
    result = report(rekit, 'omf-candidates', demo, lib, '--segment', '_TEXT')
    matches = result['inputs'][0]['matches']
    require(len(matches) == len(UNITS), 'Some archive members have no demo placement')
    correlations = result['correlations']
    require(not correlations['conflicts'] and not correlations['competing_starts'],
            'Archive members disagree on placement or symbol bindings')
    first = cursor = None
    for ordinal, (match, layout) in enumerate(zip(matches, layouts, strict=True), 1):
        require(match['member']['ordinal'] == ordinal, 'Missing or repeated member')
        require(len(match['placements']) == 1, f'Ambiguous placement for {UNITS[ordinal - 1]}')
        position = match['placements'][0]
        if first is None:
            first = cursor = position['address']
        require(position['address'] == cursor and match['segment']['size'] == layout['size'],
                f'Non-contiguous demo member {UNITS[ordinal - 1]}')
        require(len(position['bindings']) == layout['fields'], 'Incomplete demo binding coverage')
        cursor += layout['size']
    publics = {m['placements'][0]['offset'] + p['offset']: p['name']
               for m in matches for p in m['publics'] if not p.get('local')}
    calls = []
    for match in matches:
        for field in match['placements'][0]['bindings']:
            if field['relative'] and field.get('inferred_base') in publics:
                name = publics[field['inferred_base']]
                require(field['target'].get('external') == name, f'Unresolved internal call to {name}')
                calls.append(name)
    require(sorted(calls) == ['adjust_status_value_', 'spawn_sprite_at_position_'],
            'Expected two calls to other gamecore members')
    return dict(start=hex(first), end_exclusive=hex(cursor), bytes=cursor - first, internal_calls=calls)


def verify(stage, rekit, *, demo=None, controls=None):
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
        result['demo'] = check_demo(rekit, lib, counts, demo)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Optional exact-build directory of loose objects')
    parser.add_argument('--repeat', type=Path, help='A second fresh stage made with the same compiler')
    args = parser.parse_args()
    summary = verify(args.stage, args.rekit, demo=args.reference, controls=args.controls)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Repeat requires a different stage')
        repeat = verify(args.repeat, args.rekit, demo=args.reference)
        require(repeat == summary, 'Different gamecore verification results')
        for unit in UNITS:
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        summary['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'gamecore.lib')
    print(json.dumps(summary, indent=2))
