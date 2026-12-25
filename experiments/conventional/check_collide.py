"""Check a completed 10.0a movement and collision link and its split source controls."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, LEGACY, batch_scopes, check_units, compare_archive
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
    'clbox': (235, 1, 2, 0, 0x4c0c7),
    'updsect': (184, 1, 5, 3, 0x542c4),
    'getangle': (236, 1, 2, 0, 0x4c94c),
}
SUPPORT = {'mvhost.obj': (70, 0x10010), 'returns.obj': (14, 0x10058),
           'keepret.obj': (8, 0x10068), 'movement.lib': (MOVEMENT.size, 0x10070)}
COLLIDE = Archive('collide', UNITS, CRT, SUPPORT, (14, 27, 56),
                  control_paths={'hit100': 'wat100a/hit100.obj'})
EXPECTED = '45f5d2f0e3af1965020969bbd098de094b4d40e289298a0e1a3c5c365531f46d'
SIGNATURE = 'b47b4693d358a4fc281c2ff0dcdf3900186dd0b4a2f1ed9198f4e7452fb03a9f'
LINKED = {'hit100': 0x12b8f, 'slphgt': 0x1449c, 'raytrace': 0x147d3, 'keepaway': 0x149db,
          'inside': 0x14a82, 'clipadd': 0x14b3f, 'clipline': 0x14b80, 'clbox': 0x14c61,
          'getangle': 0x14d4c, 'updsect': 0x14e38}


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
        'getcliplines_': 0x70 + 1691, 'loadtile_': 0x10, 'getangle_': bases['getangle'],
        'clipinsidebox_': bases['clbox'], 'updatesector_': bases['updsect'],
    }
    calls = [f for f in fields if f['relative']]
    require(all(f['offset'] == targets[f['target']['external']] for f in calls),
            f'{unit} branch target')
    queue = [f for f in fields if f['target'].get('external') == '_clipsectorlist']
    if unit in (MOVEMENT.unit, 'hit100'):
        require(len(queue) == (25 if unit == MOVEMENT.unit else 8) and
                all(f['inferred_base'] == (0x195f50 if demo else 0x35a70) for f in queue),
                f'{unit} sector queue references')
    if unit == MOVEMENT.unit:
        # Check the same provider in visibility, sliding, line building, pushing and heights.
        ends = (818, 1691, 5632, 6631, 9597)
        require(Counter(next(end for end in ends if b['site'] < end) for b in queue) ==
                {818: 5, 1691: 2, 5632: 7, 6631: 6, 9597: 5}, 'Sector queue callers changed')
        data = {f['target']['external'] for f in fields if not f['relative']}
        require(len(fields) == MOVEMENT.absolute + MOVEMENT.relative and len(data) == 36
                and Counter(f['target']['external'] for f in calls) == {
                    'getcliplines_': 1, 'addclipline_': 9, 'clipinsideboxline_': 6,
                    'getceilzofslope_': 5, 'getflorzofslope_': 5, 'inside_': 2,
                    'getzsofslope_': 4, 'raytrace_': 1, 'keepaway_': 1, 'rintersect_': 1,
                    'loadtile_': 2, 'clipinsidebox_': 2, 'getangle_': 2, 'lintersect_': 1,
                    'updatesector_': 1,
                }, 'Movement peers or state changed')


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'collide.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == LEGACY,
            'Unknown collision runtime')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == EXPECTED and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'])
            == (10832, 2, 7, 408, 407) and le['cross_page_sites'] == 1, 'Unexpected collision LE image')
    movement = check(stage, rekit, controls, trial=MOVEMENT)
    scopes = batch_scopes(rekit, stage / 'collide.lib', UNITS, controls,
                          control_paths=COLLIDE.control_paths if controls else None)
    signature = json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()
    require(sha256(signature).hexdigest() == SIGNATURE, 'Changed collision objects or ordered fixups')
    code = check_units(COLLIDE, rekit, stage, image, scopes=scopes, check_bindings=check_bindings)
    require(code == LINKED, 'Collision placement changed')
    result = dict(sha256=EXPECTED, records=le['records'], code=code, movement=movement)
    if reference:
        original = reference.read_bytes()
        require(sha256(original).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_units(COLLIDE, rekit, stage, reference, demo=True, scopes=scopes,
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
