"""Post-link checks shared by the WMAKE subsystem archives."""
from dataclasses import dataclass, field
import json
from pathlib import PureWindowsPath
import re
import subprocess
import sys

from verify import report, require


@dataclass(frozen=True)
class Archive:
    name: str
    units: dict  # physical order, with CODE size, public count, two binding counts and demo address
    crt: tuple
    support: dict  # loose object or single-member archive, CODE size and address
    coverage: tuple  # supported placements, public names and referenced names
    experimental: tuple = ()  # no exact-build counterpart
    control_paths: dict = field(default_factory=dict)  # overrides relative to controls


LEGACY = '8241274ed4fd62f81b1524025cf0207245690241a340ba7388624145518a3eca'
CLIB105 = '151fc7d895b171145466f77b1624d27952fa631971b0fc33d479e02eda3bbcc8'


def compare_code(rekit, obj, other, *options):
    result = report(rekit, 'diff', obj, other, '--segment', 'CODE', *options)
    require(result['bytes_equal'] and result['relocations_equal'], f'Changed CODE in {obj.name}')


def check_units(trial, rekit, stage, image, controls=None, *, demo=False, check_bindings=None):
    lib = stage / (trial.name + '.lib')
    members = report(rekit, 'relocs', lib, '--members')
    require(tuple(PureWindowsPath(m['name']).stem.lower() for m in members) == tuple(trial.units),
            f'{lib.name} archive contents')
    options = []
    if not demo:
        link_map = stage / (trial.name + '.map')
        selected = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', link_map.read_text('ascii'), re.I | re.M)
        require(tuple(selected) == trial.crt, 'Unexpected CRT providers')
        options = [stage / name for name in trial.support]
        options.extend(['--wlink-map', link_map, '--require-clean-map'])
    info = report(rekit, 'omf-candidates', image, lib, *options, '--segment', '_TEXT')
    if not demo:
        proof = info['wlink_map']
        require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
                (proof['supported_placements'], proof['public_names'], proof['referenced_names'])
                == trial.coverage, 'Incomplete map evidence')
        for data, (name, expected) in zip(info['inputs'][1:], trial.support.items(), strict=True):
            host, = data['matches']
            pos, = host['placements']
            require(pos['wlink']['supported'] and (host['segment']['size'], pos['address']) == expected,
                    f'{name} support placement')
            if name.endswith('.lib') and check_bindings:
                check_bindings(PureWindowsPath(host['member']['name']).stem.lower(), pos, False)
    positions = {}
    for match in info['inputs'][0]['matches']:
        member = match['member']
        unit = PureWindowsPath(member['name']).stem.lower()
        require(unit in trial.units and unit not in positions, f'Unexpected member {unit}')
        size, count, absolute, relative, address = trial.units[unit]
        pos, = match['placements']
        positions[unit] = pos['address']
        calls = [b for b in pos['bindings'] if b['relative']]
        require((match['segment']['size'], len(match['publics']), len(pos['bindings']), len(calls))
                == (size, count, absolute + relative, relative), f'{unit} changed layout or bindings')
        if check_bindings:
            check_bindings(unit, pos, demo)
        if demo:
            require(pos['address'] == address, f'{unit} demo address')
            continue
        require(pos['wlink']['supported'], f'{unit} map mismatch')
        obj = stage / (unit + '.obj')
        layout = report(rekit, 'omf-layout', obj, '--segment', 'CODE')['layout']
        require(layout['publics'] == [dict(name=p['name'], offset=p['offset']) for p in match['publics']],
                f'{unit} archive publics')
        compare_code(rekit, obj, lib, '--actual-member', str(member['ordinal']))
        if controls and unit not in trial.experimental:
            control = controls / trial.control_paths.get(unit, obj.name)
            check = report(rekit, 'omf-layout', control, '--segment', 'CODE')['layout']
            require(check == layout, f'{unit} exact build layout')
            compare_code(rekit, obj, control)
    require(tuple(positions) == tuple(trial.units), 'Missing or reordered archive members')
    return positions


def compare_archive(rekit, first, second, archive):
    """Keep the strict result visible, even if the whole difference is explained."""
    command = [sys.executable, rekit, 'lib-diff', first / archive, second / archive]
    run = subprocess.run(command, stdout=subprocess.PIPE)
    require(run.returncode in (0, 1), 'Archive comparison failed')
    diff = json.loads(run.stdout)
    require(diff['bytes_equal'] or diff.get('wlib_stamps_only'),
            'Unexplained archive change. Check lib-diff with matching-decomp 2.5.185 or newer.')
    return dict(bytes_equal=diff['bytes_equal'], strict_exit=run.returncode,
                changed_stamps=len(diff['wlib_stamp_changes']))
