"""Check menu code, data, shared epilogues, WLIB members and WLINK fixups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from check_storage import data_scopes
from verify import DEMO, report, require


# Physical order, size, public count, absolute and relative fields, demo address.
UNITS = {
    'menuunit': (8101, 29, 434, 162, 0x383a0),
    'keyunit': (889, 6, 56, 15, 0x3a345),
    'demomenu': (42, 2, 2, 0, 0x3a6be),
    'helpmenu': (568, 6, 33, 8, 0x3a6e8),
    'mouseui': (1316, 8, 83, 16, 0x3a920),
    'diffmenu': (192, 2, 14, 1, 0x3ae44),
    'audmenu': (304, 2, 24, 9, 0x3af04),
    'ctlmenu': (279, 2, 20, 1, 0x3b034),
}
DIRECT = {
    'itemsel': (334, 3, 24, 8, 0x3803e),
    'gamecfg': (532, 2, 20, 29, 0x3818c),
    'audset': (175, 8, 16, 0, 0x35683),
}
# All contributions in physical WLINK order. The audio settings have
# independent placement in the demo and already count in the front end.
CHAIN = {'itemsel': DIRECT['itemsel'], 'gamecfg': DIRECT['gamecfg'], **UNITS}
TABLES = {'capmain': (828, 29), 'keyunit': (1912, 311), 'cfgmenu': (452, 24), 'dlgstate': (280, 12)}
STRINGS = {'itemsel': 76, 'capmain': 380, 'keyunit': 852, 'cfgmenu': 404, 'dlgstate': 176}
# show_intro shares its OMF public span with the following renderer table.
# Exclude both that span and the private renderer from the independent totals.
PROVEN = {'trim_and_uppercase_': (1654, 9, 73, 34, 0x383a0),
          'reset_menu_animation_clock_': (4745, 18, 300, 102, 0x390bc)}
ENDS = {'trim_and_uppercase_': ('draw_animated_intro_', 51, 50),
        'reset_menu_animation_clock_': ('dispatch_main_menu_', 136, 136)}
CRT = tuple("""sprintf open read close lseek write flushall strlen strupr strcpy set386 toupper
accss _8087386 cstrt386 prtf isatt seterrno dosret umaskval iomode iob _clse stack386 stk386
stinit flush __stos chk8087 crwd386 cmain386 inirt386 seg386 itoa noefgfmt ltoa errno xmsg
initfile ioexit qwrit hook387 8087cw save8087 ini87386 cinit ___argc exit enterdb nmalloc
allocfp fclose d_setvec amblksiz memalloc grownear nmemneed heapmod nfree gtpid ftell remove
minreal heapen sbrk386 tell unlnk""".split())
IMAGES = {
    LEGACY: (10832, 1730, 'abd08d9a87803ccc5d40990560e8c0c9715ec74e3088360d1bc56b19956af582'),
    CLIB105: (11392, 1731, 'd23a9d0b21381e82a32478769c706f17aa4cf29dd4e5d7e7c1386617b84a25d1'),
}
SIGNATURES = {
    LEGACY: 'deb9764ff3deae962026d7d28d6238712610f942cfc351caa51bea815fadaf1d',
    CLIB105: 'e15036e9c5bebe37f1d4f9bc1cf42eb1b3bd15f1ca694c52605b831ad22f514f',
}
MENUS = Archive('menus', UNITS, CRT, {'menuhost.obj': (432, 0x131cc)}, (12, 90, 285), direct=DIRECT,
                aliases={'draw_menu_entries_': 'menu_shared_return_',
                         '_status_character_width': '_small_text_character_widths',
                         'format_string_': 'sprintf_', '_mouse_scales': '_mouse_x_scale',
                         '_movement_limits': '_strafe_limit'})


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


def local_fields(positions, origins):
    """Normalize the complete menu CODE, two DATA spans and audio settings."""
    fields = {}
    for name, pos in positions.items():
        for field in pos['bindings']:
            for kind, (obj, base, size) in origins.items():
                distance = field['offset'] - base
                if field['object'] == obj and 0 <= distance < size:
                    key = name, field['site'], field['relative']
                    require(key not in fields, f'Duplicate {name} relocation or call')
                    fields[key] = kind, distance
    return fields


def initialized_data(stage, rekit, controls):
    lib, obj = stage / 'menus.lib', stage / 'keyunit.obj'
    for section in ('CONST', '_DATA'):
        result = report(rekit, 'diff', obj, lib, '--segment', section, '--actual-member', '2')
        require(result['bytes_equal'] and result['relocations_equal'], f'Changed archived {section}')
    order = ('keyunit', 'capmain', 'cfgmenu', 'dlgstate')
    tables = data_scopes(stage, rekit, controls, order,
                         '65b2bcf2c5c34f84e6ea0aa4e59cd749af49a2c574799163d3d59d072fbae200')
    require([(t['layout']['size'], t['relocations']) for t in tables] == [TABLES[n] for n in order],
            'Changed dialog tables or pointer counts')
    # Watcom creates an empty CONST before the named segment for explicit
    # arrays. Refer to that segment by index to distinguish it from literals.
    data_scopes(stage, rekit, controls, ('itemsel', 'capmain', 'cfgmenu', 'dlgstate'),
                '71b9732b35a72b4a72fcea0d15b61ecc5156d8d4a8df4add2d0fca07e9cd0bba', segment='6')
    data_scopes(stage, rekit, controls, ('keyunit',),
                '3855d7ebe16c4290ded5613d8d8ef5d3f7c3ae753086be1dd3f587618e228c91', segment='2')


def dialogs(stage, rekit, image, reference, digest):
    """Require the same relative layout and consumers across complete modules."""
    controls = {}
    for demo, exe in ((False, image), (True, reference)):
        # The private renderer differs. Compare the complete members as
        # loose objects against the demo and verify their archive copies separately.
        code = [n for n in UNITS if n != 'menuunit'] if demo else ['menus']
        sources = [stage / (n + ('.lib' if n == 'menus' else '.obj')) for n in [*code, *DIRECT]]
        data = [sources[0], *(stage / (n + '.obj') for n in TABLES if n != 'keyunit')]
        options = [arg for path in data for arg in ('--with-data', '2', path)]
        options.extend(['--compare-providers', image] if demo else
                       ['--wlink-map', stage / 'menus.map', '--wlink-aliases', stage / 'menus.rsp',
                        '--require-clean-map'])
        result = report(rekit, 'omf-candidates', exe, *sources, '--segment', '_TEXT',
                        '--peer-companions', *options)
        if demo:
            peers = result['provider_comparison']
            require(peers['equal'] and peers['control_sha256'] == digest and
                    (peers['external_names'], peers['providers']) == (170, 168), 'Changed menu providers')
        else:
            proof = result['wlink_map']
            require((proof['supported_placements'], proof['public_names'], proof['referenced_names']) ==
                    (15, 190, 333) and not proof['unsupported_inputs'], 'Incomplete dialog map evidence')
        links = result['correlations']
        require(not links['conflicts'] and not links['competing_starts'] and
                len(links['data_links']) == (41 if demo else 67) and
                {a['symbol']: (a['provider']['spelling'], a['delta']) for a in links['data_aliases']} ==
                {'_mouse_scales': ('_mouse_x_scale', 0), '_movement_limits': ('_strafe_limit', 0)},
                'Changed menu data providers')

        positions = {}
        for source in result['inputs']:
            for match in source['matches']:
                member = match['member']
                name = PureWindowsPath(member['name'] if member else source['path']).stem.lower()
                pos, = match['placements']
                segment = match['segment']['name']
                require((name, segment) not in positions, f'Duplicate segment for {name}')
                positions[name, segment] = pos
        full = {**UNITS, **DIRECT}
        if demo:
            full.pop('menuunit')
        require(set(positions) == ({(n, '_TEXT') for n in full} | {(n, '_DATA') for n in TABLES}),
                'Missing menu module or segment')
        for n, (size, count, absolute, relative, address) in full.items():
            pos = positions[n, '_TEXT']
            require(len(pos['bindings']) == absolute + relative and
                    sum(b['relative'] for b in pos['bindings']) == relative, f'{n} menu bindings')
            if demo:
                require(pos['address'] == address, f'{n} demo placement')

        # The expected bases are verification inputs only. No padding can
        # appear between contributions within either initialized range.
        pool, tables = (0xbbc, 0x12e18) if demo else (4, 0x7c8)
        start = pool
        for name, size in STRINGS.items():
            source = positions[name, '_TEXT' if name == 'itemsel' else '_DATA']
            segment, = [c for c in source['companions'] if c['segment']['name'] == 'CONST']
            require((segment['status'], segment['object'], segment['offset'], segment['segment']['size']) ==
                    ('bytes_equal', 2, start, size), f'{name} string pool or alignment')
            start += size
        start = tables
        for name, (size, sites) in TABLES.items():
            pos = positions[name, '_DATA']
            require(pos['offset'] == start and len(pos['bindings']) == sites, f'{name} table layout')
            start += size

        text, table = positions['keyunit', '_TEXT'], positions['keyunit', '_DATA']
        for pos, partner in ((text, table), (table, text)):
            peer, = [c for c in pos['companions'] if c['status'] == 'matched_segment']
            require(peer['offset'] == partner['offset'], 'Unverified keyboard companion')
        require([b['addend'] for b in text['bindings'] if b['target'].get('external') == '_key_actions'] ==
                [4] * 4, 'Keyboard action labels')
        menu_base = (0x283a0 if demo else 0x372)
        calls = Counter((b['target']['external'], b['offset'] - menu_base)
                        for b in text['bindings'] if b['relative'] and menu_base <= b['offset'] < text['offset'])
        require(calls == {('run_menu_loop_', 4763): 3, ('draw_menu_frame_', 4465): 2},
                'Keyboard dialog calls')
        positions.pop(('menuunit', '_TEXT'), None)
        origins = dict(menu=(1, positions['itemsel', '_TEXT']['offset'], 12557),
                       audio=(1, positions['audset', '_TEXT']['offset'], 175),
                       tables=(2, tables, 3472), pool=(2, pool, 1888))
        controls[demo] = local_fields(positions, origins)
    fields = controls[True]
    require(fields == controls[False] and len(fields) == 520 and sum(k[2] for k in fields) == 42,
            'Changed internal calls or data references')
    return dict(constants=1888, tables=3472, data_sites=376, providers=168, internal=len(fields))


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
             le['cross_page_sites']) == (header, 2, 12, records, records - 1, 1),
            'Unexpected menu image or LE layout')
    if key == LEGACY:
        require(demo[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    lib = stage / 'menus.lib'
    scopes = batch_scopes(rekit, lib, UNITS, controls if key == CLIB105 else None, direct=DIRECT)
    signature = scope_digest({'menuunit': scopes['menuunit']})
    require(scope_digest({k: v for k, v in scopes.items() if k != 'menuunit'}) ==
            'd2063cca038e45cf5b70a5db582e9fa0c6c306097c21299b49a977f719b2c06e',
            'Changed menu code, publics or fixups')
    initialized_data(stage, rekit, controls)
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
            calls = [(r['site'], r['target']['external'], r['offset'] - 0x2317)
                     for r in pos['bindings'] if r['relative'] and 0x2317 <= r['offset'] < 0x2690]
            require(calls == [(204, 'initialize_key_menu_', 0), (5090, 'run_keyboard_settings_', 791)],
                    'Missing keyboard menu providers')

    linked = check_units(MENUS, rekit, stage, image, scopes=scopes, check_bindings=bindings)
    start = 0x10010
    for name, (size, *_) in CHAIN.items():
        require(linked[name] == start, f'Unexpected {name} order or padding')
        start += size
    require(linked['audset'] == start, 'Missing audio settings provider')
    require(len(fields) == 69 and sum(k[1] for k in fields) == 39, 'Changed linked menu targets')
    original, matched = check_demo(rekit, stage / 'menuunit.obj', reference, image, digest, fields)
    storage = dialogs(stage, rekit, image, reference, digest)
    units = {**UNITS, **DIRECT}
    original.update({n: row[4] for n, row in units.items() if n != 'menuunit'})
    demo_code = sum(s[0] for s in PROVEN.values()) + sum(s[0] for n, s in CHAIN.items() if n != 'menuunit')
    return dict(sha256=digest, records=records, signature=signature,
                code=sum(s[0] for s in units.values()), publics=sum(s[1] for s in units.values()),
                absolute=sum(s[2] for s in units.values()), relative=sum(s[3] for s in units.values()),
                demo_code=demo_code, internal=matched, data=storage,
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
        for unit in (*UNITS, *DIRECT, 'capmain', 'cfgmenu', 'dlgstate', 'menuhost'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed menu build')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'menus.lib')
    print(json.dumps(results, indent=2))
