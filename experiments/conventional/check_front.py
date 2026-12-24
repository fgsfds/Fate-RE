"""Check the front-end WLIB archive, native LE image and demo symbol bindings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


# Physical order, size, public count, absolute and relative fields, demo address.
UNITS = {
    'interp': (200, 3, 20, 0, 0x344e4),
    'intdraw': (129, 2, 10, 0, 0x345ac),
    'sttext': (197, 1, 0, 2, 0x3462d),
    'viewbdf': (201, 1, 2, 1, 0x346f2),
    'presgrp': (3657, 23, 214, 85, 0x347bb),
    'dispatch': (127, 2, 4, 6, 0x35604),
    'audset': (175, 8, 16, 0, 0x35683),
    'cfgunit': (2836, 20, 5, 52, 0x35732),
    'presinp': (191, 2, 14, 3, 0x36246),
    'palfade': (1605, 15, 91, 17, 0x36305),
    'vidcfg': (376, 3, 20, 14, 0x3694a),
}
DIRECT = {
    'ksqrt': (54, 1, 2, 0, 0x4ca38),
    'getangle': (236, 1, 2, 0, 0x4c94c),
    'mouse': (90, 2, 2, 0, 0x5440e),
    'vgapal': (50, 2, 0, 0, 0x40b82),
}
CRT = ('outp', 'nmalloc', 'set386', 'open', 'lseek', 'read', 'nfree', 'close', 'sprintf',
       'labs', 'strcpy', 'write', 'atoi', 'ltoa', 'strlen', 'memmove', 'stricmp', 'toupper',
       '__stos', 'flushall', 'cstrt386', 'memalloc', 'grownear', 'nmemneed', 'heapmod',
       'isatt', 'seterrno', 'dosret', 'umaskval', 'iomode', 'iob', '_clse', 'prtf',
       'stack386', 'stk386', 'istable', 'stinit', 'flush', 'cmain386', 'inirt386', 'seg386',
       'crwd386', 'minreal', 'heapen', 'sbrk386', 'amblksiz', 'errno', 'itoa', 'noefgfmt',
       'xmsg', 'initfile', 'ioexit', 'qwrit', 'cinit', '___argc', 'exit', 'enterdb',
       'allocfp', 'fclose', 'gtpid', 'ftell', 'remove', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 575, 'abc18fb55b7158eed3a8765d36a41e2b9a2eb5b27a21f4a23058074f0a322bfa'),
    CLIB105: (11392, 576, '6149506d91d5740e85d68328f8ccbaf96a2c56b2d093302eac7aec393564b11b'),
}
SIGNATURE = 'ffe91ccefcce81bf7c1cb2a22db8817b9a625c4a101073f2b6d00b81ffb08417'
ALIASES = {'report_audio_config_error_': 'report_game_error_', 'report_timer_error_': 'report_game_error_'}
FRONT = Archive('front', UNITS, CRT, {'fronthst.obj': (491, 0x1279c)}, (16, 106, 190),
                direct=DIRECT, aliases=ALIASES)


def verify(stage, rekit, reference, controls=None):
    require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown demo')
    image = stage / 'front.exe'
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, records, digest = IMAGES[key]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 7, records, records - 1, 1),
            'Unexpected front-end image or LE layout')
    if key == LEGACY:
        require(reference.read_bytes()[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    scopes = batch_scopes(rekit, stage / 'front.lib', UNITS, controls, direct=DIRECT)
    signature = sha256(json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(signature == SIGNATURE, 'Changed front-end CODE, symbols or ordered OMF fields')

    def providers(comparison):
        require(comparison['equal'] and comparison['control_sha256'] == digest and
                (comparison['external_names'], comparison['providers']) == (189, 187),
                'Changed provider identities or target objects')
        shared, = comparison['shared']
        require(shared['object'] == 1 and set(shared['references']) == {*ALIASES, *ALIASES.values()},
                'Unexpected error aliases')

    def bindings(unit, pos, demo):
        if unit not in UNITS:
            return
        base = 0x344e4 if demo else 0x10010
        for field in pos['bindings']:
            if field['object'] != 1:
                continue
            dest = field['offset'] + 0x10000 - base
            if 0 <= dest < 9694:
                targets[demo].append((unit, field['site'], field['relative'], dest))

    targets = {True: [], False: []}
    original = check_units(FRONT, rekit, stage, reference, demo=True, scopes=scopes,
                           check_bindings=bindings, compare_providers=providers)
    linked = check_units(FRONT, rekit, stage, image, scopes=scopes, check_bindings=bindings)
    for name in UNITS:
        require(linked[name] - 0x10010 == original[name] - 0x344e4, f'{name} relative placement changed')
    require(targets[True] == targets[False] and len(targets[True]) == 64
            and sum(row[2] for row in targets[True]) == 58, 'Internal calls or callback targets changed')
    return dict(sha256=digest, records=records, unique_sites=records - 1, signature=signature,
                code=sum(x[0] for x in UNITS.values()), publics=sum(x[1] for x in UNITS.values()),
                absolute=sum(x[2] for x in UNITS.values()), relative=sum(x[3] for x in UNITS.values()),
                runtime_members=len(CRT), linked=linked, demo=original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the 15 loose objects')
    parser.add_argument('--repeat', type=Path, help='A second clean stage made with the same compiler')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*UNITS, *DIRECT, 'fronthst'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed front-end build')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'front.lib')
    print(json.dumps(results, indent=2))
