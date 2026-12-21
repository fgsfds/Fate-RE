"""Verify the independent actor and sequence initializers after WLINK."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, check_units, compare_archive
from verify import DEMO, report, require


UNITS = {
    'actinit': (32303, 1, 2579, 0, 0x1e91a),
    'initseq': (18114, 1, 1956, 0, 0x3b609),
}
CRT = ('cstrt386', 'cmain386', 'inirt386', 'seg386', 'crwd386', 'stack386',
       'cinit', '___argc', 'exit', 'amblksiz')
DEFAULTS = Archive('defaults', UNITS, CRT, {'inithost.obj': (39, 0x10010)}, (3, 3, 16))
EXPECTED = '17e96dbabc6e4fa023a4aab4d1d67723aa9ded39a4571599757e53de02bb6bdb'
ACTOR_STRIDES = {
    '_startup_actor_destinations': 16, '_startup_saved_actor_positions': 12,
    '_startup_actor_waypoints': 4, '_startup_actor_tile_rows': 18,
    '_actor_z_offset': 4, '_actor_health': 2, '_saved_actor_lotag': 2,
    '_actor_enabled': 1, '_actor_board': 1, '_actor_mode': 1, '_actor_profile': 1,
    '_actor_sequence_initial': 1, '_actor_projectile_type': 1,
}


def check_bindings(unit, position, demo):
    fields = position['bindings']
    limits = ({name: 501 * stride for name, stride in ACTOR_STRIDES.items()}
              if unit == 'actinit' else {'_object_sequence_definitions': 74 * 120})
    bases = {}
    for field in fields:
        name = field['target'].get('external')
        require(name in limits and not field['relative'] and field['object'] == 2,
                f'{unit} must reference the declared DATA symbols')
        base = field['inferred_base']
        require(bases.setdefault(name, base) == base, f'{name} has inconsistent base addresses')
        require(0 <= field['addend'] < limits[name] and field['offset'] == base + field['addend'],
                f'{name} has an invalid field offset')
    require(bases.keys() == limits.keys(), f'{unit} missing startup symbols')
    if not demo:
        spans = sorted((base, base + limits[name]) for name, base in bases.items())
        require(all(end <= start for (_, end), (start, _) in zip(spans, spans[1:])),
                f'{unit} link harness arrays overlap')
    if unit == 'initseq':
        require({b['addend'] // 120 for b in fields} == set(range(1, 74)),
                'Expected sequence rows 1 through 73')


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'defaults.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == CLIB105,
            'Unknown defaults runtime')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == EXPECTED and
            (le['header_offset'], le['objects'], le['pages'], le['records'],
             le['unique_sites'], le['cross_page_sites']) == (11392, 2, 14, 4592, 4587, 5),
            'Unexpected initializer image or LE layout')
    code = check_units(DEFAULTS, rekit, stage, image, controls, check_bindings=check_bindings)
    require(code == {'actinit': 0x10037, 'initseq': 0x17e66}, 'Initializer order or alignment')
    result = dict(sha256=EXPECTED, records=le['records'], code=code)
    if reference is not None:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_units(DEFAULTS, rekit, stage, reference, demo=True,
                                     check_bindings=check_bindings)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build with both startup objects')
    parser.add_argument('--repeat', type=Path, help='Second clean WMAKE stage')
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require(result['code'] == other['code'], 'Initializer placement changed')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'defaults.lib')
    print(json.dumps(result, indent=2))
