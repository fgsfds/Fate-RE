"""Verify a linked palette trial with rekit. This script only reads completed stages."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import subprocess
import sys

from verify import DEMO, report, require


# Values in physical archive order. The executable uses WLINK's demand order.
# Each row holds length, public count, absolute and relative bindings, demo address.
UNITS = {
    'mouse': (90, 2, 2, 0, 0x5440e),
    'vgapal': (50, 2, 0, 0, 0x40b82),
    'palfade': (1605, 15, 91, 17, 0x36305),
    'presinp': (191, 2, 14, 3, 0x36246),
}
CRT = ('cstrt386', 'memmove', 'cmain386', 'inirt386', 'seg386', 'crwd386',
       '__stos', 'stack386', 'cinit', '___argc', 'exit', 'amblksiz')
LEGACY = '8241274ed4fd62f81b1524025cf0207245690241a340ba7388624145518a3eca'
CLIB105 = '151fc7d895b171145466f77b1624d27952fa631971b0fc33d479e02eda3bbcc8'
IMAGES = {
    LEGACY: (10832, 'e1738a7fe6b5988fec2a0be2d9da18ab08abaf5e0e4a17588eb2b42e4725e524'),
    CLIB105: (11392, 'bfa19ad9f07971bf791ac9bcb192d2f834fb19a7db8cb508f62ad3b45b8e4034'),
}


def compare_code(rekit, obj, other, *options):
    result = report(rekit, 'diff', obj, other, '--segment', 'CODE', *options)
    require(result['bytes_equal'] and result['relocations_equal'], f'Changed CODE in {obj.name}')


def check_units(rekit, stage, image, controls=None, *, demo=False):
    lib = stage / 'palette.lib'
    options = []
    if not demo:
        link_map = stage / 'palette.map'
        selected = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', link_map.read_text('ascii'), re.I | re.M)
        require(tuple(selected) == CRT, 'Unexpected CRT providers')
        options = [stage / 'palhost.obj', '--wlink-map', link_map, '--require-clean-map']
    info = report(rekit, 'omf-candidates', image, lib, *options, '--segment', '_TEXT')
    if not demo:
        proof = info['wlink_map']
        require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
                (proof['supported_placements'], proof['public_names'], proof['referenced_names'])
                == (5, 22, 35), 'Incomplete map evidence')
        host, = info['inputs'][1]['matches']
        pos, = host['placements']
        require(pos['wlink']['supported'] and host['segment']['size'] == 51 and
                pos['address'] == 0x10010, 'Link harness placement')
    positions = {}
    for match in info['inputs'][0]['matches']:
        member = match['member']
        unit = PureWindowsPath(member['name']).stem.lower()
        require(unit in UNITS and unit not in positions, f'Unexpected member {unit}')
        size, count, absolute, relative, address = UNITS[unit]
        pos, = match['placements']
        positions[unit] = pos['address']
        calls = [b for b in pos['bindings'] if b['relative']]
        require((match['segment']['size'], len(match['publics']), len(pos['bindings']), len(calls))
                == (size, count, absolute + relative, relative), f'{unit} changed layout or bindings')
        if demo:
            require(pos['address'] == address, f'{unit} demo address')
            continue
        require(pos['wlink']['supported'], f'{unit} map mismatch')
        obj = stage / (unit + '.obj')
        layout = report(rekit, 'omf-layout', obj, '--segment', 'CODE')['layout']
        require(layout['publics'] == [dict(name=p['name'], offset=p['offset']) for p in match['publics']],
                f'{unit} archive publics')
        compare_code(rekit, obj, lib, '--actual-member', str(member['ordinal']))
        if controls:
            control = controls / obj.name
            check = report(rekit, 'omf-layout', control, '--segment', 'CODE')['layout']
            require(check == layout, f'{unit} exact build layout')
            compare_code(rekit, obj, control)
    require(tuple(positions) == tuple(UNITS), 'Missing or reordered palette members')
    return positions


def check_crt(rekit, image, clib, legacy, *, demo=False):
    """Check three identifiable providers independently of the archive selection list."""
    expected = {'__stos': (163, 0x62de0 if demo else 0x10b90)}
    if legacy or not demo:
        expected['cstrt386'] = (727, 0x5ff08 if demo else 0x10688)
        expected['memmove'] = (76 if legacy else 77, 0x62d49 if demo else 0x1095f)
    found = {}
    info = report(rekit, 'omf-candidates', image, clib, '--segment', '_TEXT')
    for match in info['inputs'][0]['matches']:
        name = match['member']['name'].lower()
        if name in ('__stos', 'memmove', 'cstrt386'):
            require(name not in found, f'Duplicate {name}')
            pos, = match['placements']
            found[name] = (match['segment']['size'], pos['address'])
    require(found == expected, f'{image.name} CRT placements {found}')
    return found


def compare_archive(rekit, first, second):
    """Keep the strict result visible, even if the whole difference is explained."""
    command = [sys.executable, rekit, 'lib-diff', first / 'palette.lib', second / 'palette.lib']
    run = subprocess.run(command, stdout=subprocess.PIPE)
    require(run.returncode in (0, 1), 'Archive comparison failed')
    diff = json.loads(run.stdout)
    require(diff['bytes_equal'] or diff.get('wlib_stamps_only'),
            'Unexplained archive change. Check lib-diff with matching-decomp 2.5.185 or newer.')
    return dict(bytes_equal=diff['bytes_equal'], strict_exit=run.returncode,
                changed_stamps=len(diff['wlib_stamp_changes']))


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'palette.exe'
    clib = stage / 'lib386/dos/clib3r.lib'
    key = sha256(clib.read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown DOS runtime library')
    header, expected = IMAGES[key]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'])
            == (header, 2, 2, 161, 161), 'Unexpected palette executable or LE layout')
    members = report(rekit, 'relocs', stage / 'palette.lib', '--members')
    require(tuple(PureWindowsPath(m['name']).stem.lower() for m in members) == tuple(UNITS),
            'Archive contents')
    result = dict(sha256=expected, records=le['records'], header=header,
                  code=check_units(rekit, stage, image, controls),
                  crt=check_crt(rekit, image, clib, key == LEGACY))
    if reference is not None:
        original = reference.read_bytes()
        require(sha256(original).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_units(rekit, stage, reference, demo=True)
        result['demo_crt'] = check_crt(rekit, reference, clib, key == LEGACY, demo=True)
        if key == LEGACY:
            stub = report(rekit, 'diff', reference, image, '--mz-stub')
            require(stub['expected_size'] == 10830 and stub['bytes_equal'] and
                    stub['relocations_equal'] and stub['relocation_counts'] == [6, 6] and
                    original[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
            result['matching_prefix_bytes'] = header
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the four loose objects')
    parser.add_argument('--repeat', type=Path, help='Second clean palette build with the same toolchain')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*UNITS, 'palhost'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference, args.controls),
                'Changed repeat build')
        results['repeat_library'] = compare_archive(args.rekit, args.stage, args.repeat)
    print(json.dumps(results, indent=2))
