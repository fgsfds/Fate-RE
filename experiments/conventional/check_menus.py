"""Check the menu unit, shared epilogues, WLIB member and WLINK fixups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from check_storage import data_scopes
from verify import DEMO, report, require


# Physical order, size, public count, absolute and relative fields, demo address.
UNITS = {'menuunit': (8101, 29, 434, 162, 0x383a0), 'keyunit': (889, 6, 56, 15, 0x3a345)}
# show_intro shares its OMF public span with the following renderer table.
# Exclude both that span and the private renderer from the independent totals.
PROVEN = {'trim_and_uppercase_': (1654, 9, 73, 34, 0x383a0),
          'reset_menu_animation_clock_': (4745, 18, 300, 102, 0x390bc)}
ENDS = {'trim_and_uppercase_': ('draw_animated_intro_', 51, 50),
        'reset_menu_animation_clock_': ('dispatch_main_menu_', 136, 136)}
CRT = ('sprintf', 'strlen', 'strupr', 'strcpy', 'set386', 'toupper', 'open', 'lseek', 'write', 'close', 'read',
       'accss', 'cstrt386', 'prtf', '__stos', 'isatt', 'seterrno', 'dosret', 'umaskval',
       'iomode', 'iob', 'stack386', 'stk386', '_clse', 'cmain386', 'inirt386', 'seg386',
       'crwd386', 'itoa', 'noefgfmt', 'ltoa', 'errno', 'stinit', 'xmsg', 'cinit', '___argc',
       'exit', 'initfile', 'ioexit', 'enterdb', 'amblksiz', 'nmalloc', 'allocfp', 'fclose',
       'memalloc', 'grownear', 'nmemneed', 'heapmod', 'nfree', 'gtpid', 'flush', 'ftell',
       'remove', 'minreal', 'heapen', 'sbrk386', 'qwrit', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 961, 'c2a4177019d62c136457ad6bcba5a75d8844e57578f392225cd956a115ed4727'),
    CLIB105: (11392, 962, '3c433b81ccf4585718935408062d5156b3f3f144ae98634fa81e43f53ab23b63'),
}
SIGNATURES = {
    LEGACY: 'deb9764ff3deae962026d7d28d6238712610f942cfc351caa51bea815fadaf1d',
    CLIB105: 'e15036e9c5bebe37f1d4f9bc1cf42eb1b3bd15f1ca694c52605b831ad22f514f',
}
MENUS = Archive('menus', UNITS, CRT, {'menuhost.obj': (726, 0x1232e)}, (3, 69, 214),
                aliases={'draw_menu_entries_': 'menu_shared_return_',
                         '_status_character_width': '_small_text_character_widths',
                         'format_string_': 'sprintf_'})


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


def keyboard(stage, rekit, reference, image, digest, controls):
    """Prove the second archive member in the native link and at the original addresses."""
    lib = stage / 'menus.lib'
    obj = stage / 'keyunit.obj'
    for section in ('CONST', '_DATA'):
        result = report(rekit, 'diff', obj, lib, '--segment', section, '--actual-member', '2')
        require(result['bytes_equal'] and result['relocations_equal'], f'Changed archived {section}')
    scope, = data_scopes(stage, rekit, controls, ('keyunit',),
                         'e7f84ec504f3912b784c118a8bc3d4e0d6afc48330278865d159a1003e7486ff')
    require(scope['relocations'] == 306, 'Changed keyboard table fields')
    for demo, exe, source in ((False, image, lib), (True, reference, obj)):
        opts = (['--compare-providers', image] if demo else
                ['--wlink-map', stage / 'menus.map', '--wlink-aliases', stage / 'menus.rsp', '--require-clean-map'])
        result = report(rekit, 'omf-candidates', exe, source, '--segment', '_TEXT',
                        '--with-data', '2', source, '--peer-companions', *opts)
        if demo:
            peers = result['provider_comparison']
            require(peers['equal'] and peers['control_sha256'] == digest and
                    (peers['external_names'], peers['providers']) == (29, 29), 'Keyboard providers')
        else:
            proof = result['wlink_map']
            require((proof['supported_placements'], proof['public_names'], proof['referenced_names']) ==
                    (3, 41, 214) and not proof['unsupported_inputs'], 'Keyboard map evidence')
        code, data = result['inputs']
        member = None if demo else 2
        positions = []
        for unit, size, offset, peer in ((code, 889, 0x2a345 if demo else 0x1fb5, 2),
                                         (data, 1807, 0x13154 if demo else 0x328, 1)):
            match, = [m for m in unit['matches'] if m['member'].get('ordinal') == member]
            pos, = match['placements']
            require((match['segment']['size'], pos['offset']) == (size, offset), 'Keyboard segment position')
            pool, = [c for c in pos['companions'] if c['segment']['name'] == 'CONST']
            require((pool['status'], pool['object'], pool['offset'], pool['segment']['size'], pool['sha256']) ==
                    ('bytes_equal', 2, 0xd84 if demo else 4, 719,
                     'fea625473aa529ccb41f9921a8306c894c24d67679484e3a2572871a52d7e7f6'),
                    'Keyboard string pool')
            require([c['input'] for c in pos['companions'] if c['status'] == 'matched_segment'] == [peer],
                    'Missing independent keyboard segment match')
            positions.append(pos)
        text, table = positions
        links = result['correlations']
        require(not links['conflicts'] and not links['competing_starts'] and
                {r['symbol'] for r in links['data_links']} ==
                {'_active_key_bindings', '_default_key_bindings', '_key_actions', '_key_records', '_key_scan_names'},
                'Changed keyboard data consumers')
        require(len(text['bindings']) == 71 and len(table['bindings']) == 306 and
                [b['addend'] for b in text['bindings'] if b['target'].get('external') == '_key_actions'] == [4]*4,
                'Keyboard field counts or action labels')
        menu_base = 0x283a0 if demo else 0x10
        calls = Counter((b['target']['external'], b['offset'] - menu_base)
                        for b in text['bindings'] if b['relative'] and menu_base <= b['offset'] < text['offset'])
        require(calls == {('run_menu_loop_', 4763): 3, ('draw_menu_frame_', 4465): 2},
                'Keyboard dialog calls')
    return dict(code=889, constants=719, tables=1807, data_sites=306, providers=29)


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
    signature = scope_digest({'menuunit': scopes['menuunit']})
    require(scope_digest({'keyunit': scopes['keyunit']}) ==
            'a459b923396f133f26e7a9aff8ec9f6c77ff09109fb5e323d8dfaaffee6fb315', 'Keyboard CODE or fixups')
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
        if unit == 'menuunit':
            fields.update(internal(pos))
            calls = [(r['site'], r['target']['external'], r['offset'] - 0x1fb5)
                     for r in pos['bindings'] if r['relative'] and 0x1fb5 <= r['offset'] < 0x232e]
            require(calls == [(204, 'initialize_key_menu_', 0), (5090, 'run_keyboard_settings_', 791)],
                    'Missing keyboard menu providers')

    linked = check_units(MENUS, rekit, stage, image, scopes=scopes, check_bindings=bindings)
    require(linked == {'menuunit': 0x10010, 'keyunit': 0x11fb5}, 'Changed menu order or alignment')
    require(len(fields) == 69 and sum(k[1] for k in fields) == 39, 'Changed linked menu targets')
    original, matched = check_demo(rekit, stage / 'menuunit.obj', reference, image, digest, fields)
    keys = keyboard(stage, rekit, reference, image, digest, controls)
    return dict(sha256=digest, records=records, signature=signature,
                code=sum(s[0] for s in UNITS.values()), publics=sum(s[1] for s in UNITS.values()),
                absolute=sum(s[2] for s in UNITS.values()), relative=sum(s[3] for s in UNITS.values()),
                demo_code=sum(entry[0] for entry in PROVEN.values()) + keys['code'], internal=matched, keyboard=keys,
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
