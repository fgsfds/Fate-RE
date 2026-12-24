"""Check the menu WLIB members, native LE fixups and the remaining layout differences."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


# Physical order, size, public count, absolute and relative fields, demo address.
UNITS = {
    'menuanim': (124, 1, 12, 1, 0x390c7),
    'mkrdraw': (242, 1, 9, 2, 0x39143),
    'menusel': (595, 1, 35, 2, 0x39235),
    'ctile': (137, 1, 7, 8, 0x39488),
    'mnuframe': (298, 1, 8, 7, 0x39511),
    'menuloop': (283, 1, 19, 5, 0x3963b),
    'setmenu': (312, 2, 29, 9, 0x39758),
    'savename': (370, 1, 17, 12, 0x39890),
    'svprev': (915, 4, 64, 22, 0x39a02),
    'savmenu': (825, 2, 57, 24, 0x39d95),
    'cfmact': (89, 1, 4, 1, 0x3a0ce),
    'mainmenu': (541, 1, 38, 18, 0x3a128),
}
CRT = ('strcpy', 'set386', 'sprintf', 'toupper', 'open', 'lseek', 'write', 'close', 'read',
       'accss', 'cstrt386', '__stos', 'prtf', 'isatt', 'seterrno', 'dosret', 'umaskval',
       'iomode', 'iob', 'stack386', 'stk386', '_clse', 'cmain386', 'inirt386', 'seg386',
       'crwd386', 'itoa', 'noefgfmt', 'ltoa', 'errno', 'stinit', 'xmsg', 'cinit', '___argc',
       'exit', 'initfile', 'ioexit', 'enterdb', 'amblksiz', 'nmalloc', 'allocfp', 'fclose',
       'memalloc', 'grownear', 'nmemneed', 'heapmod', 'nfree', 'gtpid', 'flush', 'ftell',
       'remove', 'minreal', 'heapen', 'sbrk386', 'qwrit', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 464, 'aec6a22da41119ed0bbaaa6aa8db684645d77693113a4afc882e99ed3f5f10fd'),
    CLIB105: (11392, 465, '6a383a37bb285458b77a8ca448fcac712355e9fc0139380079dd98b997a1c2bd'),
}
SIGNATURE = 'd2df8d08fdc2443a8ab151e40a0427eb15140a65195643552ebc6af1a85ff927'
MENUS = Archive('menus', UNITS, CRT, {'menuhost.obj': (726, 0x1128b)}, (13, 51, 141))

# The demo branches into two earlier functions. These symbols still go to
# the harness in the isolated link. Count those branches separately.
EXITS = {
    'menu_return_': ('mkrdraw', 241),
    'restore_saved_registers_': ('menusel', 588),
    'menu_restore_without_ebp_': ('menusel', 589),
    'menu_selection_return_': ('menusel', 586),
}


def internal_targets(positions, fields):
    """Identify destinations by owning member and offset, ignoring inter-object gaps."""
    matches = {}
    for unit, site, relative, symbol, address in fields:
        for dest, base in positions.items():
            if base <= address < base + UNITS[dest][0]:
                key = (unit, site, relative, symbol)
                require(key not in matches, 'Duplicate menu CODE field')
                matches[key] = (dest, address - base)
                break
    return matches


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
                (comparison['external_names'], comparison['providers']) == (141, 141),
                'Changed menu provider identities or target objects')

    fields = {True: [], False: []}

    def bindings(unit, pos, original):
        for row in pos['bindings']:
            if row['object'] == 1:
                fields[original].append((unit, row['site'], row['relative'],
                                         row['target'].get('external'), row['offset'] + 0x10000))

    original = check_units(MENUS, rekit, stage, reference, demo=True, scopes=scopes,
                           check_bindings=bindings, compare_providers=providers)
    linked = check_units(MENUS, rekit, stage, image, scopes=scopes, check_bindings=bindings)
    cursor, demo_cursor, gaps = 0x10010, 0x390c7, {}
    for unit, (size, _, _, _, _) in UNITS.items():
        require(linked[unit] == cursor, f'{unit} changed link order or alignment')
        gap = original[unit] - demo_cursor
        if gap:
            gaps[unit] = gap
        cursor += size
        demo_cursor = original[unit] + size
    require(gaps == {'setmenu': 2, 'mainmenu': 1}, 'Unexpected demo alignment differences')
    before = internal_targets(original, fields[True])
    after = internal_targets(linked, fields[False])
    exits = {k: v for k, v in before.items() if k[3] in EXITS}
    require(len(exits) == 7 and {k[3] for k in exits} == EXITS.keys() and
            all(k[2] and v == EXITS[k[3]] for k, v in exits.items()), 'Unexpected shared returns')
    require(after == {k: v for k, v in before.items() if k not in exits} and
            len(after) == 47 and sum(k[2] for k in after) == 25, 'Changed internal menu targets')
    return dict(sha256=digest, records=records, signature=signature, demo_gaps=gaps,
                code=sum(x[0] for x in UNITS.values()), publics=sum(x[1] for x in UNITS.values()),
                absolute=sum(x[2] for x in UNITS.values()), relative=sum(x[3] for x in UNITS.values()),
                internal=len(after), shared_exits=len(exits), runtime_members=len(CRT),
                linked=linked, demo=original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the 12 loose objects')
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
