"""Check a gamecore archive or its native DOS/4G startup link after WMAKE."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from check_library import CLIB105, LEGACY, batch_scopes, compare_archive
from check_runtime_text import check_runtime_text
from check_storage import check_data, data_scopes
from verify import DEMO, report, require


UNITS = ('startgrp', 'levrest', 'levsave', 'proxupd', 'sprseq', 'plyrdist', 'statpan',
         'statadj', 'peffspn', 'melee', 'blast', 'sprmake')
# Ordered CODE digests, segment attributes, public layouts and symbolic OMF fields.
SIGNATURE = '6221f30f85678d7f32e6b8a2abf73e6384660291be7d1afc4f7138265cce8c5b'
DATA_SIGNATURE = '1e6c12ed391a6ce8932ccbcb1cabdd2d403418fe0e614e23a1b38cfd9e5db850'
START, SIZE, ABSOLUTE = 0x10010, 4497, 274
# Pinned CLIB3R -> linked image, native LE records and selected runtime members.
IMAGES = {
    CLIB105: ('179e276a47c22c0dbbaf5bceb248c9c4c267dc87b0a185af0c997295d4b2cd2c', 596, 98, 0x100),
    LEGACY: ('393df5c78499cb0cd3ef1eef00e912f6232a0b9b39dbabb3d3fdd4e979b4e7db', 524, 87, 0xb0),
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


def check_templates(code, addresses):
    reads = Counter()
    for match in code['inputs'][0]['matches']:
        for field in match['placements'][0]['bindings']:
            name = field['target'].get('external')
            if name in addresses:
                require(not field['relative'] and field['object'] == 2 and
                        field['inferred_base'] == addresses[name], f'Wrong DATA public for {name}')
                reads[name] += 1
    require(reads == {'_trigger_count': 3, '_moving_sprite_count': 3, '_sprite_templates': 21},
            'Changed interaction or sprite references')


def check_trap(rekit, clib, image, demo, link_map):
    """Prove the vendor prefix separately from the twelve source objects."""
    for exe, options in ((demo, ()), (image, ('--wlink-map', link_map, '--require-clean-map'))):
        scan = report(rekit, 'omf-candidates', exe, clib, '--segment', 'BEGTEXT', *options)
        match, = scan['inputs'][0]['matches']
        placement, = match['placements']
        segment = match['segment']
        publics = [(p['name'], p['offset']) for p in match['publics']
                   if p['segment'] == segment['segment'] and not p['local']]
        require(match['member']['name'] == 'cstrt386' and segment['class'] == 'CODE'
                and segment['size'] == match['literal_bytes'] == 16
                and publics == [('___begtext', 3)] and not placement['bindings']
                and placement['offset'] == 0 and placement['address'] == START - 16,
                'Wrong CRT trap, entry point or CODE prefix')
        if options:
            require(placement['wlink']['supported'] and scan['wlink_map']['supported_placements'] == 1,
                    'The startup map does not confirm the CRT trap')
    return dict(member='cstrt386', segment='BEGTEXT', bytes=16, address=START - 16)


def check_startup(stage, rekit, layouts, demo_layout, comparison, reference, demo, controls):
    image = stage / 'startup.exe'
    link_map = stage / 'startup.map'
    clib = stage / 'lib386/dos/clib3r.lib'
    library = sha256(clib.read_bytes()).hexdigest()
    require(library in IMAGES, 'Unknown startup runtime')
    digest, records, count, template_offset = IMAGES[library]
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
            (14, 52, 168), 'Incomplete startup map evidence')
    require(check_placements(result, layouts, linked=True) == demo_layout,
            'Startup layout or internal calls differ from the demo')
    data = {'sprdefs': (4112, template_offset, 0x2bdc)}
    scopes = data_scopes(stage, rekit, controls, data, DATA_SIGNATURE)
    check_templates(reference, check_data(stage, rekit, demo, scopes, True, data))
    check_templates(result, check_data(stage, rekit, image, scopes, False, data))
    _, ksqrt, host = result['inputs']
    require(comparison['equal'] and comparison['control_sha256'] == digest and
            (comparison['external_names'], comparison['providers'], len(comparison['shared'])) ==
            (167, 143, 18), 'Unexpected shared targets or target objects')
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
    return dict(sha256=digest, records=records, runtime_members=count, aliases=len(aliases),
                vendor_prefix=check_trap(rekit, clib, image, demo, link_map),
                vendor_text=check_runtime_text(rekit, clib, library, image, demo, link_map),
                initialized_bytes=4112, initialized_fields=27,
                external_names=comparison['external_names'], providers=comparison['providers'])


def verify(stage, rekit, *, demo=None, controls=None, startup=False):
    require(not startup or demo, 'The startup link check needs --reference for alias evidence')
    lib = stage / 'gamecore.lib'
    scopes = batch_scopes(rekit, lib, UNITS, controls, direct=('ksqrt',) if startup else ())
    layouts, counts = [], []
    fields = report(rekit, 'relocs', lib)
    # Preserve every symbolic field, including order, target, frame and addend.
    # Use physical ordinals so container timestamps and offsets do not enter the digest.
    for field in fields:
        field['member'] = field['member']['ordinal']
    for unit in UNITS:
        entry = {k: v for k, v in scopes[unit].items() if k not in ('symbols', 'fields')}
        layouts.append(entry)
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
                                              reference['provider_comparison'], reference, demo, controls)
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
        for unit in UNITS + (('ksqrt', 'sprdefs', 'gchost') if args.startup else ()):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        summary['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'gamecore.lib')
    print(json.dumps(summary, indent=2))
