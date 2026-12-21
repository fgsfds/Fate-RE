"""Check a completed 10.0a movement and collision link and its split source controls."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, LEGACY, check_units, compare_archive
from check_unit import MOVEMENT, check
from verify import CRT, DEMO, report, require


UNITS = {
    'clipline': (225, 1, 0, 0, 0x4c1b2),
    'inside': (189, 1, 6, 0, 0x4c88f),
    'hit100': (6413, 4, 58, 6, 0x50f15),
    'clipadd': (65, 1, 7, 0, 0x53bed),
    'keepaway': (167, 1, 4, 1, 0x53c2e),
    'raytrace': (520, 1, 5, 0, 0x53cd5),
    'slphgt': (823, 3, 33, 5, 0x5de70),
}
SUPPORT = {'mvhost.obj': (69, 0x10010), 'returns.obj': (14, 0x10058),
           'keepret.obj': (8, 0x10068), 'movement.lib': (MOVEMENT.size, 0x10070)}
COLLIDE = Archive('collide', UNITS, CRT, SUPPORT, (11, 19, 38),
                  control_paths={'hit100': 'wat100a/hit100.obj'})
EXPECTED = '87c7c3097217052e4a64be48c587fcb894e8f89c44b2b80cb1ac840628427369'
LINKED = {'raytrace': 0x121ab, 'keepaway': 0x123b3, 'inside': 0x1245a, 'slphgt': 0x12517,
          'hit100': 0x1284e, 'clipadd': 0x1415b, 'clipline': 0x1419c}


def check_bindings(unit, position, demo):
    fields = position['bindings']
    require(all(f['object'] == (1 if f['relative'] else 2) for f in fields),
            f'{unit} code or data owner')
    # The demo shares exits with inside, drawline256 and ceilscan. Only
    # the trial provides stand-ins. All offsets below are relative to CODE.
    slope, combined, keep = (0x3c944, 0x448c8, 0x37f04) if demo else (0x58, 0x60, 0x68)
    bases = {k: (v[-1] if demo else LINKED[k]) - 0x10000 for k, v in UNITS.items()}
    targets = {
        'finish_slope_height_': slope, 'finish_combined_height_': combined, 'finish_keepaway_': keep,
        'inside_': bases['inside'], 'lintersect_': bases['hit100'] + 5896,
        'rintersect_': bases['hit100'] + 6167, 'getceilzofslope_': bases['slphgt'],
        'getflorzofslope_': bases['slphgt'] + 261, 'getzsofslope_': bases['slphgt'] + 522,
        'raytrace_': bases['raytrace'], 'keepaway_': bases['keepaway'],
        'addclipline_': bases['clipadd'], 'clipinsideboxline_': bases['clipline'],
        'getcliplines_': 0x70 + 873,
    }
    calls = [f for f in fields if f['relative']]
    require(all(f['offset'] == targets[f['target']['external']] for f in calls),
            f'{unit} branch target')
    if unit == MOVEMENT.unit:
        data = {f['target']['external'] for f in fields if not f['relative']}
        require(len(fields) == MOVEMENT.absolute + MOVEMENT.relative and len(data) == 23
                and Counter(f['target']['external'] for f in calls) == {
                    'getcliplines_': 1, 'addclipline_': 9, 'clipinsideboxline_': 6,
                    'getceilzofslope_': 3, 'getflorzofslope_': 3, 'inside_': 2,
                    'getzsofslope_': 2, 'raytrace_': 1, 'keepaway_': 1, 'rintersect_': 1,
                }, 'Movement peers or state changed')


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'collide.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == LEGACY,
            'Unknown collision runtime')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == EXPECTED and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'])
            == (10832, 2, 6, 325, 325), 'Unexpected collision LE image')
    movement = check(stage, rekit, controls, trial=MOVEMENT)
    code = check_units(COLLIDE, rekit, stage, image, controls, check_bindings=check_bindings)
    require(code == LINKED, 'Collision placement changed')
    result = dict(sha256=EXPECTED, records=le['records'], code=code, movement=movement)
    if reference:
        original = reference.read_bytes()
        require(sha256(original).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_units(COLLIDE, rekit, stage, reference, demo=True,
                                     check_bindings=check_bindings)
        header = le['header_offset']
        require(original[:header] == image.read_bytes()[:header], 'DOS stub or padding changed')
        result['matching_prefix_bytes'] = header
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build root with wat100a/hit100.obj')
    parser.add_argument('--repeat', type=Path, help='Second clean WMAKE stage')
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require(result['code'] == other['code'] and result['movement'] == other['movement'],
                'Collision or movement layout changed')
        result['archives'] = {lib: compare_archive(args.rekit, args.stage, args.repeat, lib)
                              for lib in (MOVEMENT.archive, 'collide.lib')}
    print(json.dumps(result, indent=2))
