"""Check the menu unit, shared epilogues, WLIB member and WLINK fixups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


# Physical order, size, public count, absolute and relative fields, demo address.
UNITS = {'menuunit': (4745, 18, 300, 105, 0x390bc)}
CRT = ('strcpy', 'set386', 'sprintf', 'toupper', 'open', 'lseek', 'write', 'close', 'read',
       'accss', 'cstrt386', '__stos', 'prtf', 'isatt', 'seterrno', 'dosret', 'umaskval',
       'iomode', 'iob', 'stack386', 'stk386', '_clse', 'cmain386', 'inirt386', 'seg386',
       'crwd386', 'itoa', 'noefgfmt', 'ltoa', 'errno', 'stinit', 'xmsg', 'cinit', '___argc',
       'exit', 'initfile', 'ioexit', 'enterdb', 'amblksiz', 'nmalloc', 'allocfp', 'fclose',
       'memalloc', 'grownear', 'nmemneed', 'heapmod', 'nfree', 'gtpid', 'flush', 'ftell',
       'remove', 'minreal', 'heapen', 'sbrk386', 'qwrit', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 465, 'cd18ad62dcc9ba4b189d033be225a9e34096b7fe318b17fb3d971c2b30f31911'),
    CLIB105: (11392, 466, '0915080510f5c3ea3b79af28dec1af312e82f4f7d018f2c0a83d5cdfaef6a7db'),
}
SIGNATURE = '1f5df8ca0d0a4394a940ca17f4d75789e492adb370c92ed2222f1365e6426d2d'
MENUS = Archive('menus', UNITS, CRT, {'menuhost.obj': (642, 0x11299)}, (2, 48, 138))


def shared_returns(rekit, archive):
    # These six jumps have no FIXUPP. The complete archived bytes are checked
    # against both images separately, including the three switch prefixes.
    layout = report(rekit, 'omf-layout', archive, '--member', '1', '--x86-32-returns')
    scan = layout['shared_return_candidates']
    rows = scan['jumps']
    require(not scan['omitted'] and all(row['owner'] == 'update_menu_selection_' and row['width'] == 4
                                        for row in rows), 'Unexpected menu return owner or width')
    actual = Counter((row['caller'], row['mnemonic'], row['owner_offset'], row.get('eax_source'))
                     for row in rows)
    expected = {
        ('render_save_slot_preview_', 'jmp', 588, None): 1,
        ('read_save_slot_preview_', 'jne', 589, None): 1,
        ('read_save_slot_preview_', 'jmp', 589, None): 2,
        ('run_save_game_menu_', 'jmp', 589, None): 1,
        ('dispatch_main_menu_', 'jmp', 586, 'esi'): 1,
    }
    require(actual == expected, 'Changed menu return paths or result register')
    return len(rows)


def verify(stage, rekit, reference, controls=None):
    demo = reference.read_bytes()
    require(sha256(demo).hexdigest() == DEMO, 'Unknown demo')
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, records, digest = IMAGES[key]
    image = stage / 'menus.exe'
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 5, records, records, 0),
            'Unexpected menu image or LE layout')
    if key == LEGACY:
        require(demo[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    scopes = batch_scopes(rekit, stage / 'menus.lib', UNITS, controls)
    signature = sha256(json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(signature == SIGNATURE, 'Changed menu CODE, symbols or ordered OMF fields')

    def providers(comparison):
        require(comparison['equal'] and comparison['control_sha256'] == digest and
                (comparison['external_names'], comparison['providers']) == (138, 138),
                'Changed menu provider identities or target objects')

    fields = {True: {}, False: {}}

    def bindings(unit, pos, original):
        start = pos['address']
        for row in pos['bindings']:
            offset = row['offset'] + 0x10000 - start
            if row['object'] == 1 and 0 <= offset < UNITS[unit][0]:
                key = row['site'], row['relative'], row['target'].get('external')
                require(key not in fields[original], 'Duplicate internal menu field')
                fields[original][key] = offset

    original = check_units(MENUS, rekit, stage, reference, demo=True, scopes=scopes,
                           check_bindings=bindings, compare_providers=providers)
    linked = check_units(MENUS, rekit, stage, image, scopes=scopes, check_bindings=bindings)
    require(linked == {'menuunit': 0x10010}, 'Changed menu order or alignment')
    before, after = fields[True], fields[False]
    # The tile cache still exits via the marker's last RET in the demo.
    # The host supplies this one symbol in the trial.
    missing = {k: v for k, v in before.items() if k not in after}
    require(len(missing) == 1 and all(k[1:] == (True, 'menu_return_') and v == 376
                                    for k, v in missing.items()), 'Unexpected external menu exit')
    require(before == after | missing and len(after) == 48 and sum(k[1] for k in after) == 26,
            'Changed internal menu targets')
    return dict(sha256=digest, records=records, signature=signature,
                code=UNITS['menuunit'][0], publics=UNITS['menuunit'][1],
                absolute=UNITS['menuunit'][2], relative=UNITS['menuunit'][3],
                internal=len(after), shared_exits=shared_returns(rekit, stage / 'menus.lib'),
                external_exits=len(missing), runtime_members=len(CRT), linked=linked, demo=original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the loose menu object')
    parser.add_argument('--repeat', type=Path, help='A second clean stage made with the same compiler')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*UNITS, 'menuhost'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed menu build')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'menus.lib')
    print(json.dumps(results, indent=2))
