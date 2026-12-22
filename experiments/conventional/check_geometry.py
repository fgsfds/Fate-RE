"""Verify geometry order, shared data and native WLINK fixups after the DOS build."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, check_units, compare_archive
from check_slopes import SLOPES, historical_diff
from verify import CRT, DEMO, report, require


# The six contiguous objects must appear in this order in both images.
BLOCK = {
    'cmpmir': (1192, 1, 56, 6, 0x5d91e),
    'sectwall': (170, 1, 8, 0, 0x5ddc6),
    'slphgt': SLOPES.units['slphgt'],
    'align': (425, 2, 26, 0, 0x5e1a7),
    'wallproj': (3752, 2, 152, 1, 0x5e350),
    'grouscan': SLOPES.units['grouscan'],
}
ALIASES = {
    '_camera_x': '_globalposx', '_camera_y': '_globalposy', '_camera_z': '_globalposz',
    '_view_ray_x': '_cosglobalang', '_view_ray_y': '_singlobalang',
}
GEOMETRY = Archive(
    'geometry', {key: SLOPES.units[key] for key in ('animate', 'pallook')}, CRT,
    {'geohost.obj': (23, 0x10010), 'returns.obj': (14, 0x10028),
     'mirret.obj': (10, 0x10038)}, (11, 20, 93),
    experimental=('grouscan',), control_paths={'align': 'slopes.obj'}, direct=BLOCK, aliases=ALIASES)
IMAGES = {
    CLIB105: (11392, '7d48bde00e9aa42a5f6afa1f47d8e5c8a48bf722559042f5ec44b11b22ab2be5'),
    LEGACY: (10832, 'cfd4aa339150a5e18e9a718848f9e5d74b54450201588bd69a938a6b565fa1c6'),
}


def check_block(positions, fields, demo):
    start = cursor = positions['cmpmir']
    absolute = relative = 0
    data = {}
    for name, (size, _, _, _, _) in BLOCK.items():
        require(positions[name] == cursor, f'Unexpected gap or reordering before {name}')
        cursor += size
        for binding in fields[name]:
            symbol = binding['target']['external']
            if binding['relative']:
                require(binding['object'] == 1, f'{name} call outside CODE')
                relative += 1
                continue
            require(binding['object'] == 2, f'{name} pointer outside DATA')
            base = binding['inferred_base']
            require(data.setdefault(symbol, base) == base, f'Conflicting bases for {symbol}')
            absolute += 1
    require((cursor - start, absolute, relative) == (9657, 524, 21), 'Geometry span or fixup totals')
    for alias, provider in ALIASES.items():
        require(data[alias] == data[provider], f'{alias} does not share {provider}')
    require(len({data[k] for k in ALIASES}) == len(ALIASES), 'Camera state aliases overlap')
    # The demo shares transcol's epilogue. The trial uses a separate assembly exit.
    restore, timer = (0x4abbb, 0x31ec4) if demo else (0x10038, 0x10010)
    for symbol, address, count in (('completemirror_restore_', restore, 4),
                                   ('faketimerhandler_', timer, 2)):
        calls = [b for b in fields['cmpmir'] if b['target']['external'] == symbol]
        require(len(calls) == count and all(b['relative'] and b['offset'] + 0x10000 == address
                                            for b in calls), f'Unexpected mirror target {symbol}')
    # The renderer tests the same animation flags that the archive helper reads.
    for unit in ('grouscan', 'animate'):
        flags = [b for b in fields[unit] if b['target'].get('external') == '_picanm']
        require(flags and all(not b['relative'] and b['object'] == 2
                              and b['inferred_base'] == data['_picanm'] for b in flags),
                f'{unit} does not share the animation table')
    # The floor query is the second public in the slope-height object.
    for name, target, entry in (('wallproj', 'owallmost_', 0), ('slphgt', 'getceilzofslope_', 0),
                                ('slphgt', 'getflorzofslope_', 261), ('animate', 'animateoffs_', 0),
                                ('pallook', 'getpalookup_', 0)):
        sites = [b for unit in BLOCK for b in fields[unit] if b['target']['external'] == target]
        require(sites and all(b['relative'] and b['offset'] + 0x10000 == positions[name] + entry
                              for b in sites), f'Unexpected destination for {target}')
    return dict(start=start, bytes=cursor-start, absolute=absolute, relative=relative, aliases=len(ALIASES))


def verify(stage, rekit, reference=None, controls=None, historical=None):
    image = stage / 'geometry.exe'
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown runtime')
    header, expected = IMAGES[runtime]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and le['header_offset'] == header
            and (le['objects'], le['pages'], le['records'], le['unique_sites'], le['cross_page_sites'])
            == (2, 4, 579, 579, 0), 'Unexpected LE image')

    def inspect(path, demo=False):
        fields = {}

        def collect(name, pos, _demo):
            fields[name] = pos['bindings']

        positions = check_units(GEOMETRY, rekit, stage, path, controls, demo=demo, check_bindings=collect)
        return check_block(positions, fields, demo)

    result = dict(sha256=expected, records=le['records'], header=header, geometry=inspect(image))
    if reference:
        original = reference.read_bytes()
        require(sha256(original).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = inspect(reference, True)
        if runtime == LEGACY:
            require(original[:header] == image.read_bytes()[:header], 'Changed DOS prefix')
            result['matching_prefix_bytes'] = header
    if historical:
        result['historical'] = historical_diff(rekit, historical, stage / 'grouscan.obj')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Ordinary exact C build directory')
    parser.add_argument('--historical', type=Path, help='October 1995 ENGINE.OBJ')
    parser.add_argument('--repeat', type=Path, help='Second clean geometry stage with the same toolchain')
    args = parser.parse_args()
    checks = args.rekit, args.reference, args.controls, args.historical
    result = verify(args.stage, *checks)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Need two distinct stages')
        require(verify(args.repeat, *checks) == result, 'Link results differ')
        for obj in (*GEOMETRY.support, *(k + '.obj' for k in (*BLOCK, *GEOMETRY.units)), 'geometry.exe'):
            require((args.stage / obj).read_bytes() == (args.repeat / obj).read_bytes(), f'{obj} changed')
        result['library'] = compare_archive(args.rekit, args.stage, args.repeat, 'geometry.lib')
    print(json.dumps(result, indent=2))
