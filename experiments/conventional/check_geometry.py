"""Verify geometry order, shared data and native WLINK fixups after the DOS build."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, check_units, compare_archive
from check_slopes import SLOPES, historical_diff
from verify import CRT, DEMO, report, require


# The five contiguous objects must appear in this order in both images.
BLOCK = {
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
    {'geohost.obj': (23, 0x10010), 'returns.obj': (14, 0x10028)}, (9, 18, 83),
    experimental=('grouscan',), control_paths={'align': 'slopes.obj'}, direct=BLOCK, aliases=ALIASES)
IMAGES = {
    CLIB105: (11392, '721ef0846e9e5b997c76064b312bf6d4ab6ff45970383e2a52abcad39402fa57'),
    LEGACY: (10832, '298963f719935b66addae50538e71f0c2a6fc8067d4a3915848593c00f4b96ac'),
}


def check_block(positions, fields):
    start = cursor = positions['sectwall']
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
    require((cursor - start, absolute, relative) == (8465, 468, 15), 'Geometry span or fixup totals')
    for alias, provider in ALIASES.items():
        require(data[alias] == data[provider], f'{alias} does not share {provider}')
    require(len({data[k] for k in ALIASES}) == len(ALIASES), 'Camera state aliases overlap')
    for name, target in (('wallproj', 'owallmost_'), ('slphgt', 'getceilzofslope_'),
                         ('animate', 'animateoffs_'), ('pallook', 'getpalookup_')):
        sites = [b for unit in BLOCK for b in fields[unit] if b['target']['external'] == target]
        require(sites and all(b['relative'] and b['offset'] + 0x10000 == positions[name] for b in sites),
                f'Unexpected destination for {target}')
    return dict(start=start, bytes=cursor-start, absolute=absolute, relative=relative, aliases=len(ALIASES))


def verify(stage, rekit, reference=None, controls=None, historical=None):
    image = stage / 'geometry.exe'
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown runtime')
    header, expected = IMAGES[runtime]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and le['header_offset'] == header
            and (le['objects'], le['pages'], le['records'], le['unique_sites'], le['cross_page_sites'])
            == (2, 4, 524, 523, 1), 'Unexpected LE image')

    def inspect(path, demo=False):
        fields = {}

        def collect(name, pos, _demo):
            fields[name] = pos['bindings']

        positions = check_units(GEOMETRY, rekit, stage, path, controls, demo=demo, check_bindings=collect)
        return check_block(positions, fields)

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
