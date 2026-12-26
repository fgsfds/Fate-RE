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
    direct: dict = field(default_factory=dict)  # ordered loose game objects, same shape as units
    aliases: dict = field(default_factory=dict)  # external spelling to mapped provider
    library: str = ''  # defaults to <trial>.lib
    alias_files: tuple = ()  # explicit files read by WLINK, defaults to <trial>.rsp


LEGACY = '8241274ed4fd62f81b1524025cf0207245690241a340ba7388624145518a3eca'
CLIB105 = '151fc7d895b171145466f77b1624d27952fa631971b0fc33d479e02eda3bbcc8'


def compare_code(rekit, obj, other, *options):
    result = report(rekit, 'diff', obj, other, '--segment', 'CODE', *options)
    require(result['bytes_equal'] and result['relocations_equal'], f'Changed CODE in {obj.name}')


def batch_scopes(rekit, lib, units, controls=None, *, direct=(), segment='_TEXT',
                 experimental=(), control_paths=None):
    """Compare the same segment across all physical members, loose objects and controls."""
    names = [*units, *direct]
    require(len(names) == len(set(names)), 'Repeated object name')
    require(set(experimental) <= set(direct), 'Expected separate checks for loose objects')
    files = [lib.parent / (name + '.obj') for name in names]
    compared = [name for name in names if controls and name not in experimental]
    paths = control_paths or {}
    require(paths.keys() <= set(compared), 'Unused control path')
    files.extend(controls / paths.get(name, name + '.obj') for name in compared)
    archive, *loose = report(rekit, 'omf-layouts', lib, *files, '--segment', segment)['inputs']
    require(len(loose) == len(files), 'Missing loose objects')
    scopes = {}
    for name, data in zip(names + compared, loose, strict=True):
        obj, = data['modules']
        require(obj['member'] is None, f'Expected loose object for {name}')
        require(scopes.setdefault(name, obj['scope']) == obj['scope'], f'{name} exact build segment')
    for ordinal, (name, module) in enumerate(zip(units, archive['modules'], strict=True), 1):
        info = module['member']
        require(info and info['ordinal'] == ordinal and PureWindowsPath(info['name']).stem.lower() == name,
                f'{lib.name} expected {name} at ordinal {ordinal}')
        require(module['scope'] == scopes[name], f'{name} archive bytes, symbols or fixups')
    return scopes


def check_units(trial, rekit, stage, image, controls=None, *, demo=False, check_bindings=None,
                scopes=None, compare_providers=None, peer_code=None, data_inputs=None, data_segment=None):
    lib = stage / (trial.library or (trial.name + '.lib'))
    if scopes is None:
        members = report(rekit, 'relocs', lib, '--members')
        require(tuple(PureWindowsPath(m['name']).stem.lower() for m in members) == tuple(trial.units),
                f'{lib.name} archive contents')
    else:
        require(controls is None and tuple(scopes) == (*trial.units, *trial.direct),
                'Check loose controls in the batch before comparing placements')
    require(not (trial.units.keys() & trial.direct.keys()), 'Duplicate game unit')
    options = [stage / (unit + '.obj') for unit in trial.direct]
    if compare_providers:
        require(demo, 'Compare providers against the demo')
        options.extend(['--compare-providers', stage / (trial.name + '.exe')])
    if not demo:
        link_map = stage / (trial.name + '.map')
        selected = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', link_map.read_text('ascii'), re.I | re.M)
        require(tuple(selected) == trial.crt, 'Unexpected CRT providers')
        options.extend(stage / name for name in trial.support)
        if trial.direct:
            options.append('--require-all-members')
        if trial.aliases:
            for response in trial.alias_files or (trial.name + '.rsp',):
                options.extend(['--wlink-aliases', stage / response])
        options.extend(['--wlink-map', link_map, '--require-clean-map'])
    if peer_code:
        minimum, check_evidence = peer_code
        options.extend(['--peer-code', '--min-literal-bytes', str(minimum)])
    if data_inputs:
        names, check_data = data_inputs
        require(names and len(set(names)) == len(names), 'Expected distinct DATA objects')
        if data_segment:
            options.extend(['--data-segment', data_segment, '--unique-nonempty'])
        else:
            options.append('--peer-companions')
        for name in names:
            options.extend(['--with-data', '2', stage / (name + '.obj')])
    info = report(rekit, 'omf-candidates', image, lib, *options, '--segment', '_TEXT')
    if peer_code:
        check_evidence(info, demo)
    if compare_providers:
        compare_providers(info['provider_comparison'])
    archive, *others = info['inputs']
    if data_inputs:
        # --with-data contributions follow the archive and all loose CODE.
        data = others[-len(names):]
        require([PureWindowsPath(o['path']).stem.lower() for o in data] == list(names),
                'Missing or reordered DATA objects')
        check_data(info, demo)
        del others[-len(names):]
    loose, support = others[:len(trial.direct)], others[len(trial.direct):]
    if not demo:
        proof = info['wlink_map']
        require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
                (proof['supported_placements'], proof['public_names'], proof['referenced_names'])
                == trial.coverage, 'Incomplete map evidence')
        if trial.aliases:
            aliases = {a['alias']: a['target']['symbol'] for a in proof['aliases'] if a['verified']}
            require(len(proof['aliases']) == len(aliases) and aliases == trial.aliases,
                    'Unverified or unexpected response aliases')
        for data, (name, expected) in zip(support, trial.support.items(), strict=True):
            host, = data['matches']
            pos, = host['placements']
            require(pos['wlink']['supported'] and (host['segment']['size'], pos['address']) == expected,
                    f'{name} support placement')
            if name.endswith('.lib') and check_bindings:
                check_bindings(PureWindowsPath(host['member']['name']).stem.lower(), pos, False)
    positions = {}
    units = {**trial.units, **trial.direct}
    matches = [(PureWindowsPath(m['member']['name']).stem.lower(), m) for m in archive['matches']]
    for unit, data in zip(trial.direct, loose, strict=True):
        match, = data['matches']
        matches.append((unit, match))
    for unit, match in matches:
        member = match['member']
        require(unit in units and unit not in positions and bool(member) == (unit in trial.units),
                f'Unexpected unit {unit}')
        size, count, absolute, relative, address = units[unit]
        # Some units export DATA and BSS in addition to the selected CODE.
        publics = [p for p in match['publics'] if p['segment'] == match['segment']['segment']]
        pos, = match['placements']
        positions[unit] = pos['address']
        calls = [b for b in pos['bindings'] if b['relative']]
        require((match['segment']['size'], len(publics), len(pos['bindings']), len(calls))
                == (size, count, absolute + relative, relative), f'{unit} changed layout or bindings')
        if check_bindings:
            check_bindings(unit, pos, demo)
        if demo:
            require(pos['address'] == address, f'{unit} demo address')
            continue
        require(pos['wlink']['supported'], f'{unit} map mismatch')
        if scopes is not None:
            scope = scopes[unit]
            require(scope['layout']['size'] == size and scope['relocations'] == len(pos['bindings'])
                    and scope['symbols'] == publics, f'{unit} archived layout or symbols')
            continue
        obj = stage / (unit + '.obj')
        layout = report(rekit, 'omf-layout', obj, '--segment', 'CODE')['layout']
        require(layout['publics'] == [dict(name=p['name'], offset=p['offset']) for p in publics],
                f'{unit} archive publics')
        if member:
            compare_code(rekit, obj, lib, '--actual-member', str(member['ordinal']))
        if controls and unit not in trial.experimental:
            control = controls / trial.control_paths.get(unit, obj.name)
            check = report(rekit, 'omf-layout', control, '--segment', 'CODE')['layout']
            require(check == layout, f'{unit} exact build layout')
            compare_code(rekit, obj, control)
    require(tuple(positions) == tuple(units), 'Missing or reordered units')
    return positions


def check_sections(stage, rekit, library, members, ordinals=None):
    """WLIB adds a timestamp comment. Compare every initialized segment."""
    if ordinals is None:
        ordinals = range(1, len(members) + 1)
    for ordinal, (name, sections) in zip(ordinals, members, strict=True):
        for section, size, fields in sections:
            part = report(rekit, 'diff', stage / (name + '.obj'), library,
                          '--actual-member', str(ordinal), '--segment', section)
            a, b = part['segments']
            require(a == b and part['expected_size'] == size and part['bytes_equal']
                    and part['relocations_equal'] and part['relocation_counts'] == [fields, fields],
                    f'Different archive section {name}/{section}')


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
