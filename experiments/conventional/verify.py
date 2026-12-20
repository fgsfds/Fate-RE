"""Optional post-build checks for an all-target Watcom trial. Never modify the stage."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import subprocess
import sys


GAME = ('interp', 'intdraw')
ENGINE = ('ksqrt', 'krand', 'slphgt')
SELECTED = ('krand', 'ksqrt', 'slphgt')
CRT = ('cstrt386', 'cmain386', 'inirt386', 'seg386', 'crwd386',
       'stack386', 'cinit', '___argc', 'exit', 'amblksiz')
DIRECT = '39aa776cb1b6b2be496f650c3299289cdbed5e42632571b40448b59631f6ccce'
ARCHIVE = 'b42a128632cd51e4c1169e965951c5a0b83aee4d815459a5d00693846283c4dc'
DEMO = '61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def report(rekit, *args):
    return json.loads(subprocess.check_output([sys.executable, rekit, *args]))


def scan(rekit, stage, exe, order, *, archive=False):
    files = [stage / (name + '.obj') for name in GAME]
    if archive:
        files.append(stage / 'engine.lib')
    else:
        files.extend(stage / (name + '.obj') for name in ENGINE)
    options = []
    if order:
        link_map = exe.with_suffix('.map')
        options = ['--wlink-map', link_map, '--require-clean-map']
        text = link_map.read_text(encoding='ascii')
        crt = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', text, re.I | re.M)
        require(tuple(crt) == CRT, f'{exe.name} CRT providers')
    info = report(rekit, 'omf-candidates', exe, *files, '--segment', '_TEXT', *options)
    if order:
        proof = info['wlink_map']
        require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
                (proof['supported_placements'], proof['public_names'], proof['referenced_names'])
                == (5, 10, 12), f'{exe.name} map coverage')

    positions = {}
    size = absolute = relative = 0
    for source in info['inputs']:
        for match in source['matches']:
            filename = match['member'].get('name', source['path'])
            unit = PureWindowsPath(filename).stem.lower()
            require(unit in GAME + ENGINE and unit not in positions, f'Unexpected unit {unit}')
            require(len(match['placements']) == 1, f'Ambiguous placement for {unit}')
            pos = match['placements'][0]
            if order:
                require(pos['wlink']['supported'], f'Map disagrees for {unit}')
            positions[unit] = pos['offset']
            size += match['segment']['size']
            for binding in pos['bindings']:
                if binding['relative']:
                    relative += 1
                else:
                    absolute += 1
    require(set(positions) == set(GAME + ENGINE), f'{exe.name} incomplete units')
    require((size, absolute, relative) == (1226, 67, 5), f'{exe.name} CODE or fixup counts')
    observed = tuple(sorted(positions, key=positions.get))
    require(observed == GAME + (order or ENGINE), f'{exe.name} physical order {observed}')
    return positions


def verify(stage, rekit, reference=None):
    for name in ('direct', 'archive', 'replay'):
        for file in ('trial.map', 'trial.exe'):
            require((stage / name / file).is_file(), f'Missing {name}/{file}. Build the all target first.')
    members = report(rekit, 'relocs', stage / 'engine.lib', '--members')
    physical = tuple(PureWindowsPath(m['name']).stem.lower() for m in members)
    require(physical == ENGINE[::-1], 'Unexpected physical archive order')
    result = {}
    for name, order in (('direct', ENGINE), ('archive', SELECTED), ('replay', SELECTED)):
        exe = stage / name / 'trial.exe'
        le = report(rekit, 'le-summary', exe)
        require(not le['issues'] and (le['header_offset'], le['pages'], le['objects'],
                le['records'], le['unique_sites']) == (11392, 2, 2, 117, 117), f'{name} LE layout')
        positions = scan(rekit, stage, exe, order, archive=name == 'archive')
        expected = DIRECT if name == 'direct' else ARCHIVE
        require(le['sha256'] == expected, f'{name} unexpected image digest')
        result[name] = dict(sha256=le['sha256'], records=le['records'], code=positions)
    require(result['archive'] == result['replay'], 'Explicit selection order did not reproduce the archive')
    if reference is not None:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = scan(rekit, stage, reference, None)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--repeat', type=Path, help='Check another independent all-target stage')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed repeated build')
    print(json.dumps(results, indent=2))
