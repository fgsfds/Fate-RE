"""Verify linked slope objects and their independent historical controls after WMAKE."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, check_units, compare_archive
from check_unit import ENGINE_SHA, compare
from verify import CRT, DEMO, report, require


SLOPES = Archive('slopes', {
    'slphgt': (823, 3, 33, 5, 0x5de70),
    'animate': (139, 1, 4, 0, 0x50758),
    'pallook': (46, 1, 1, 0, 0x5fed7),
    'grouscan': (3295, 1, 249, 9, 0x5f1f8),
}, CRT, {'slhost.obj': (23, 0x10010), 'returns.obj': (14, 0x10028)}, (6, 13, 67), ('grouscan',))
IMAGES = {
    LEGACY: (10832, '9bf463adfdc11e5c0936088465c4617bca74d8b51e696cfd48e7446dd5a5cdd7'),
    CLIB105: (11392, 'e41881cc74a5d105ebce13fa192ffd578594b59186b19b5bfa205cabd575fe22'),
}
ROOT_SITES = [445, 468, 1028, 1051]


def check_bindings(unit, position, demo):
    if unit != 'grouscan':
        return
    fields = position['bindings']
    root = [b for b in fields if b['target'].get('external') == '_sqrtable']
    expected = 0x1dfa60 if demo else 0x60
    require([b['site'] for b in root] == ROOT_SITES and all(
        b['object'] == 2 and b['offset'] == expected and not b['relative'] for b in root),
        'Square-root table locations or data owner')
    # Both calls to the same palette routine must resolve to the start of
    # its member. The two height queries share one member.
    calls = [(b['target']['external'], b['offset']) for b in fields if b['relative']]
    height, animation, palette = (0x4de70, 0x40758, 0x4fed7) if demo else (0xfef, 0x1326, 0x13b1)
    peers = {'getceilzofslope_': height, 'getflorzofslope_': height + 261,
             'animateoffs_': animation, 'getpalookup_': palette}
    require([name for name, _ in calls] == [
        'getceilzofslope_', 'getflorzofslope_', 'animateoffs_', 'loadtile_', 'setupslopevlin_',
        'getpalookup_', 'getpalookup_', 'slopevlin_', 'faketimerhandler_']
        and all(offset == peers[name] for name, offset in calls if name in peers), 'Slope call bindings')


def historical_diff(rekit, original, obj):
    require(sha256(original.read_bytes()).hexdigest() == ENGINE_SHA, 'Unknown historical object')
    diff = compare(rekit, original, obj, '--public', 'grouscan_', different=True)
    fields = diff['relocation_differences']
    require(diff['bytes_equal'] and diff['actual_size'] == 3295 and diff['relocation_counts'] == [258, 258]
            and diff['public_bindings']['counts']['equal'] == 254
            and [before['site'] for _, before, _ in fields] == ROOT_SITES, 'Historical slope comparison')
    for _, before, after in fields:
        require(before['target'] == dict(external='_sqrtable', local=True)
                and after == dict(before, target=dict(external='_sqrtable', local=False)),
                'Only the original private table may change visibility')
    return dict(code=3295, identical_fields=254, visibility_only=len(fields))


def verify(stage, rekit, reference=None, controls=None, historical=None):
    image = stage / 'slopes.exe'
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown DOS runtime')
    header, expected = IMAGES[runtime]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'])
            == (header, 2, 3, 337, 337), 'Unexpected slope LE image')
    result = dict(sha256=expected, records=le['records'], header=header,
                  code=check_units(SLOPES, rekit, stage, image, controls, check_bindings=check_bindings))
    if reference:
        original = reference.read_bytes()
        require(sha256(original).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_units(SLOPES, rekit, stage, reference, demo=True, check_bindings=check_bindings)
        if runtime == LEGACY:
            require(original[:header] == image.read_bytes()[:header], 'DOS stub or padding changed')
            result['matching_prefix_bytes'] = header
    if historical:
        result['historical'] = historical_diff(rekit, historical, stage / 'grouscan.obj')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--historical', type=Path, help='October 1995 ENGINE.OBJ')
    parser.add_argument('--controls', type=Path, help='Exact build directory for slphgt, animate and pallook')
    parser.add_argument('--repeat', type=Path, help='Second clean slopes build with the same toolchain')
    args = parser.parse_args()
    checks = args.rekit, args.reference, args.controls, args.historical
    results = verify(args.stage, *checks)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        names = [unit + '.obj' for unit in SLOPES.units] + list(SLOPES.support)
        for name in names:
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, *checks), 'Changed repeat build')
        results['repeat_library'] = compare_archive(args.rekit, args.stage, args.repeat, 'slopes.lib')
    print(json.dumps(results, indent=2))
