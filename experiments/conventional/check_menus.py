"""Check the menu unit, shared epilogues, WLIB member and WLINK fixups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


# Physical order, size, public count, absolute and relative fields, demo address.
UNITS = {'menuunit': (8101, 29, 434, 162, 0x383a0)}
# show_intro shares its OMF public span with the following renderer table.
# Exclude both that span and the private renderer from the independent totals.
PROVEN = {'trim_and_uppercase_': (1654, 9, 73, 34, 0x383a0),
          'reset_menu_animation_clock_': (4745, 18, 300, 102, 0x390bc)}
ENDS = {'trim_and_uppercase_': ('draw_animated_intro_', 51, 50),
        'reset_menu_animation_clock_': ('dispatch_main_menu_', 136, 136)}
CRT = ('strlen', 'strupr', 'strcpy', 'set386', 'sprintf', 'toupper', 'open', 'lseek', 'write', 'close', 'read',
       'accss', 'cstrt386', '__stos', 'prtf', 'isatt', 'seterrno', 'dosret', 'umaskval',
       'iomode', 'iob', 'stack386', 'stk386', '_clse', 'cmain386', 'inirt386', 'seg386',
       'crwd386', 'itoa', 'noefgfmt', 'ltoa', 'errno', 'stinit', 'xmsg', 'cinit', '___argc',
       'exit', 'initfile', 'ioexit', 'enterdb', 'amblksiz', 'nmalloc', 'allocfp', 'fclose',
       'memalloc', 'grownear', 'nmemneed', 'heapmod', 'nfree', 'gtpid', 'flush', 'ftell',
       'remove', 'minreal', 'heapen', 'sbrk386', 'qwrit', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 599, '4aa44ce9052ce2bb5ab56a2a3b63c7e82948a1af8f6db8b74de0c75861c209da'),
    CLIB105: (11392, 600, '915fc8980b13465a7ba591f12f83de957070e3abac15db94b783f5377182825b'),
}
SIGNATURES = {
    LEGACY: 'deb9764ff3deae962026d7d28d6238712610f942cfc351caa51bea815fadaf1d',
    CLIB105: 'e15036e9c5bebe37f1d4f9bc1cf42eb1b3bd15f1ca694c52605b831ad22f514f',
}
MENUS = Archive('menus', UNITS, CRT, {'menuhost.obj': (768, 0x11fb5)}, (2, 65, 190),
                aliases={'draw_menu_entries_': 'menu_shared_return_',
                         '_status_character_width': '_small_text_character_widths'})


def scope_digest(scopes):
    return sha256(json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def shared_returns(rekit, archive):
    # Direct jumps with no FIXUPP. Chained jumps through another cleanup
    # instruction are verified by the exact source binder separately.
    layout = report(rekit, 'omf-layout', archive, '--member', '1', '--x86-32-returns')
    scan = layout['shared_return_candidates']
    rows = scan['jumps']
    require(not scan['omitted'] and all(row['width'] == 4 for row in rows), 'Unexpected return scan')
    actual = Counter((row['caller'], row['mnemonic'], row['owner'], row['owner_offset'], row.get('eax_source'))
                     for row in rows)
    selection = 'update_menu_selection_'
    small = 'draw_small_tile_text_'
    expected = {
        ('draw_status_banner_', 'jmp', selection, 588, None): 1,
        ('draw_menu_text_', 'jmp', small, 217, None): 1,
        ('draw_intro_screen_', 'jmp', selection, 588, None): 1,
        ('menu_shared_return_', 'jmp', small, 217, None): 1,
        ('cache_menu_tiles_', 'jne', 'draw_menu_selection_marker_', 241, None): 1,
        ('draw_menu_frame_', 'jmp', small, 217, None): 1,
        ('render_save_slot_preview_', 'jmp', selection, 588, None): 1,
        ('read_save_slot_preview_', 'jne', selection, 589, None): 1,
        ('read_save_slot_preview_', 'jmp', selection, 589, None): 2,
        ('run_save_game_menu_', 'jmp', selection, 589, None): 1,
        ('dispatch_main_menu_', 'jmp', selection, 586, 'esi'): 1,
    }
    require(actual == expected, 'Changed menu return paths or result register')
    return len(rows)


def internal(pos, start=0):
    fields = {}
    for row in pos['bindings']:
        offset = row['offset'] + 0x10000 - pos['address'] + start
        if row['object'] == 1 and 0 <= offset < UNITS['menuunit'][0]:
            key = row['site'] + start, row['relative'], row['target'].get('external')
            require(key not in fields, 'Duplicate internal menu field')
            fields[key] = offset
    return fields


def check_demo(rekit, lib, reference, image, digest, linked):
    positions, fields = {}, {}
    for first, (size, publics, absolute, relative, address) in PROVEN.items():
        last, names, providers = ENDS[first]
        info = report(rekit, 'omf-candidates', reference, lib, '--segment', '_TEXT',
                      '--public', first, '--through-public', last, '--compare-providers', image)
        comparison = info['provider_comparison']
        require(comparison['equal'] and comparison['control_sha256'] == digest and
                (comparison['external_names'], comparison['providers']) == (names, providers),
                f'{first}: changed menu providers')
        archive, = info['inputs']
        match, = archive['matches']
        pos, = match['placements']
        scope = match['segment']['public_scope']
        start = address - UNITS['menuunit'][4]
        require((scope['start'], scope['end'], scope['segment_size']) ==
                (start, start + size, UNITS['menuunit'][0]), f'{first}: changed public range')
        require((pos['address'], len(match['publics']), len(pos['bindings']),
                 sum(row['relative'] for row in pos['bindings'])) ==
                (address, publics, absolute + relative, relative), f'{first}: changed demo fields')
        before = internal(pos, start)
        after = {k: v for k, v in linked.items() if start <= k[0] < start + size}
        require(before == after, f'{first}: changed internal targets')
        fields.update(before)
        positions[first] = pos['address']
    require(len(fields) == 52 and sum(k[1] for k in fields) == 30, 'Incomplete menu bindings')
    return positions, len(fields)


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
             le['cross_page_sites']) == (header, 2, 6, records, records, 0),
            'Unexpected menu image or LE layout')
    if key == LEGACY:
        require(demo[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    lib = stage / 'menus.lib'
    scopes = batch_scopes(rekit, lib, UNITS, controls if key == CLIB105 else None)
    signature = scope_digest(scopes)
    require(signature == SIGNATURES[key], 'Changed menu CODE, symbols or ordered OMF fields')
    if controls and key == LEGACY:
        # The exact-build object uses 10.5. Only the uncounted renderer can
        # have a different instruction stream and fields in the older member.
        control, = report(rekit, 'omf-layouts', controls / 'menuunit.obj', '--segment', '_TEXT')['inputs']
        module, = control['modules']
        baseline = module['scope']
        require(scope_digest({'menuunit': baseline}) == SIGNATURES[CLIB105], 'Changed 10.5 control')

        def visible(scope):
            return [f for f in scope['fields'] if not 1654 <= f['site'] < 3356]

        member = scopes['menuunit']
        require(baseline['symbols'] == member['symbols'] and visible(member) == visible(baseline),
                'Changed menu declarations or public fields')

    fields = {}

    def bindings(unit, pos, original):
        fields.update(internal(pos))

    linked = check_units(MENUS, rekit, stage, image, scopes=scopes, check_bindings=bindings)
    require(linked == {'menuunit': 0x10010}, 'Changed menu order or alignment')
    require(len(fields) == 69 and sum(k[1] for k in fields) == 39, 'Changed linked menu targets')
    original, matched = check_demo(rekit, lib, reference, image, digest, fields)
    return dict(sha256=digest, records=records, signature=signature,
                code=UNITS['menuunit'][0], publics=UNITS['menuunit'][1],
                absolute=UNITS['menuunit'][2], relative=UNITS['menuunit'][3],
                demo_code=sum(entry[0] for entry in PROVEN.values()), internal=matched,
                shared_exits=shared_returns(rekit, lib), runtime_members=len(CRT),
                linked=linked, demo=original)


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
