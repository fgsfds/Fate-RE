"""Check menu code, data, shared epilogues, WLIB members and WLINK fixups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

import check_emulator
import check_runtime_assembly
import check_runtime_startup
from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from check_storage import data_scopes, local_fields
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
    'gameinit': (514, 2, 25, 24, 0x3b14b),
    'frameprf': (700, 3, 60, 21, 0x3b34d),
    'audset': (175, 8, 16, 0, 0x35683),
}
# All contributions in physical WLINK order. The audio settings have
# independent placement in the demo and already count in the front end.
CHAIN = {'itemsel': DIRECT['itemsel'], 'gamecfg': DIRECT['gamecfg'], **UNITS,
         'gameinit': DIRECT['gameinit'], 'frameprf': DIRECT['frameprf']}
# WLINK aligns every _DATA contribution to a dword. The 13-byte animation
# and 62-byte archive blocks account for three and two bytes of alignment.
DEFAULTS = {'animdefs': 13, 'arcdefs': 62, 'menudefs': 68}
TABLES = {'capmain': (828, 29), 'keyunit': (1912, 311), 'cfgmenu': (452, 24), 'dlgstate': (280, 12)}
STRINGS = {'itemsel': 76, 'capmain': 380, 'keyunit': 852, 'cfgmenu': 404, 'dlgstate': 176,
           'gameinit': 42, 'shutstat': 17, 'frameprf': 10}
# show_intro shares its OMF public span with the following renderer table.
# Exclude both that span and the private renderer from the independent totals.
PROVEN = {'trim_and_uppercase_': (1654, 9, 73, 34, 0x383a0),
          'reset_menu_animation_clock_': (4745, 18, 300, 102, 0x390bc)}
ENDS = {'trim_and_uppercase_': ('draw_animated_intro_', 51, 50),
        'reset_menu_animation_clock_': ('dispatch_main_menu_', 136, 136)}
CRT = tuple("""sprintf open read close lseek write flushall strlen strupr strcpy set386 toupper
accss _8087386 printf stricmp strcat cstrt386 prtf isatt seterrno dosret umaskval iomode iob _clse stack386
stinit flush crwd386 fprtf cmain386 inirt386 seg386 itoa noefgfmt ltoa errno xmsg
initfile ioexit qwrit 8087cw save8087 fputc ioalloc cinit ___argc exit enterdb nmalloc
allocfp fclose d_setvec chktty amblksiz memalloc grownear nmemneed heapmod nfree gtpid ftell remove
minreal heapen sbrk386 tell unlnk""".split())
IMAGES = {
    LEGACY: (10832, 1817, 1, 'ed8962717dd0666c33ccdd368e489b2c77fabff73a800dc9c88fdbd749084e13'),
    CLIB105: (11392, 1818, 1, '862a5ecfc06da996596b82b7993088fc1d399b9fa925b52b66f568e99212578d'),
}
SIGNATURES = {
    LEGACY: '3d63653cfa64675e088e42fabe77eaf1ec027e35d4cf42992fa54b5dd2da5b88',
    CLIB105: '725f6c770955ff263b029d7565374fd35fb94d992dd437d860e6d55d7b941fa9',
}
MENUS = Archive('menus', UNITS, CRT, {'menuhost.obj': (1020, 0x1368a)}, (14, 123, 354), direct=DIRECT,
                aliases={'draw_menu_entries_': 'menu_shared_return_',
                         '_status_character_width': '_small_text_character_widths',
                         '_settings_entries': '_controller_entries', '_viewed_player': '_listener_index',
                         **{'_player_' + field: '_preview_' + field
                            for field in ('sector', 'angle', 'x', 'y', 'z', 'horizon')},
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


def add_providers(targets, pos, *, skip_renderer=False):
    # The partial public selections and the complete modules are found in
    # separate searches. Preserve identity even across search boundaries.
    for field in pos['bindings']:
        if skip_renderer and 1654 <= field['site'] < 3356:
            continue
        name = field['target'].get('external')
        if name:
            address = field['object'], field['inferred_base']
            require(targets.setdefault(name, address) == address, f'Conflicting targets for {name}')


def provider_groups(targets):
    groups = {}
    for symbol, address in targets.items():
        groups.setdefault(address, set()).add(symbol)
    return {frozenset(group) for group in groups.values()}


def check_demo(rekit, lib, reference, image, digest, linked, targets):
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
        add_providers(targets, pos)
        before = internal(pos, start)
        after = {k: v for k, v in linked.items() if start <= k[0] < start + size}
        require(before == after, f'{first}: changed internal targets')
        fields.update(before)
        positions[first] = pos['address']
    require(len(fields) == 52 and sum(k[1] for k in fields) == 30, 'Incomplete menu bindings')
    return positions, len(fields)


def initialized_data(stage, rekit, controls):
    lib, obj = stage / 'menus.lib', stage / 'keyunit.obj'
    for section in ('CONST', '_DATA'):
        result = report(rekit, 'diff', obj, lib, '--segment', section, '--actual-member', '2')
        require(result['bytes_equal'] and result['relocations_equal'], f'Changed archived {section}')
    defaults = data_scopes(stage, rekit, controls, tuple(DEFAULTS),
                           '6204a73c61d9099b203384cdecd4dd1b422a91a03021b32df00ec83fcaf13ca5')
    require([(v['layout']['size'], v['relocations']) for v in defaults] ==
            [(size, 0) for size in DEFAULTS.values()], 'Changed animation, text or menu defaults')
    order = ('keyunit', 'capmain', 'cfgmenu', 'dlgstate')
    tables = data_scopes(stage, rekit, controls, order,
                         '65b2bcf2c5c34f84e6ea0aa4e59cd749af49a2c574799163d3d59d072fbae200')
    require([(t['layout']['size'], t['relocations']) for t in tables] == [TABLES[n] for n in order],
            'Changed dialog tables or pointer counts')
    state = data_scopes(stage, rekit, controls, ('shutstat', 'lvldefs'),
                        '84da45882c624824b4dac9607d7f2cf8d3d62f4bb3a4e6b2e6f1f99386ce7faa')
    require([(s['layout']['size'], s['relocations']) for s in state] == [(8, 0), (561, 0)],
            'Changed shutdown flags or level names')
    data_scopes(stage, rekit, controls, tuple(STRINGS),
                'f10b26efb8bcc92974aff0da1c4c9f13d300fa906447ddb6d316b11ce8675901',
                segment='CONST', unique_nonempty=True)


def dialogs(stage, rekit, image, reference, digest, targets):
    """Require the same relative layout and consumers across complete modules."""
    controls = {}
    # The aggregate comparison also covers both alignment gaps between
    # individually matched modules. In the demo DATA starts at file 0x9b600.
    block = reference.read_bytes()[0xae384:0xae418]
    require(len(block) == 148 and image.read_bytes().count(block) == 1, 'Changed menu defaults or alignment')
    tail = reference.read_bytes()[0x9c91c:0x9c966]
    require(len(tail) == 74 and image.read_bytes().count(tail) == 1, 'Changed lifecycle strings or padding')
    for demo, exe in ((False, image), (True, reference)):
        # The private renderer differs. Compare the complete members as
        # loose objects against the demo and verify their archive copies separately.
        code = [n for n in UNITS if n != 'menuunit'] if demo else ['menus']
        sources = [stage / (n + ('.lib' if n == 'menus' else '.obj')) for n in [*code, *DIRECT]]
        data = [sources[0], *(stage / (n + '.obj') for n in (*TABLES, *DEFAULTS, 'lvldefs') if n != 'keyunit')]
        options = [arg for path in data for arg in ('--with-data', '2', path)]
        # CONST #2 is empty. The message in #5 is unique. Its DATA
        # companion is all zeros and needs the start/stop references.
        options.extend(['--with-data-segment', '2', '5', stage / 'shutstat.obj'])
        options.extend(['--compare-providers', image] if demo else
                       ['--wlink-map', stage / 'menus.map', '--wlink-aliases', stage / 'menus.rsp',
                        '--require-clean-map'])
        result = report(rekit, 'omf-candidates', exe, *sources, '--segment', '_TEXT',
                        '--peer-companions', '--peer-data', *options)
        require(result['peer_data']['narrowed'] == int(demo), 'Unexpected DATA narrowing')
        if demo:
            peers = result['provider_comparison']
            require(peers['equal'] and peers['control_sha256'] == digest and
                    (peers['external_names'], peers['providers']) == (246, 244), 'Changed menu providers')
        else:
            proof = result['wlink_map']
            require((proof['supported_placements'], proof['public_names'], proof['referenced_names']) ==
                    (22, 235, 402) and not proof['unsupported_inputs'], 'Incomplete dialog map evidence')
        aliases = {'_mouse_scales': ('_mouse_x_scale', 0), '_movement_limits': ('_strafe_limit', 0)}
        if not demo:
            aliases['_status_character_width'] = ('_small_text_character_widths', 0)
        links = result['correlations']
        require(not links['conflicts'] and not links['competing_starts'] and
                len(links['data_links']) == (57 if demo else 91) and
                {a['symbol']: (a['provider']['spelling'], a['delta']) for a in links['data_aliases']} ==
                aliases,
                'Changed menu data providers')

        positions = {}
        for source in result['inputs']:
            for match in source['matches']:
                member = match['member']
                name = PureWindowsPath(member['name'] if member else source['path']).stem.lower()
                pos, = match['placements']
                segment = match['segment']['name']
                require((name, segment) not in positions, f'Duplicate segment for {name}')
                if demo and name == 'arcdefs':
                    # The mostly empty record alone has twenty candidate starts.
                    peers = match['peer_data']
                    refs = Counter(h['public'] for h in peers['evidence'])
                    require(len(peers['rejected']) == 19 and
                            refs == {'_text_archive_open': 4, '_text_archive_handle': 5,
                                     '_text_archive_index': 3, '_text_archive_records': 3,
                                     '_text_archive_record': 3} and
                            all(sources[h['input'] - 1].stem == 'itemsel' and
                                h['inferred_base'] == pos['offset'] + h['public_offset']
                                for h in peers['evidence']) and
                            sorted(h['addend'] for h in peers['evidence']) == [0] * 17 + [4],
                            'Archive state needs all five references from text selection')
                positions[name, segment] = pos
        full = {**UNITS, **DIRECT}
        if demo:
            full.pop('menuunit')
        require(set(positions) == ({(n, '_TEXT') for n in full} |
                                   {(n, '_DATA') for n in (*DEFAULTS, *TABLES, 'lvldefs')} |
                                   {('shutstat', 'CONST')}),
                'Missing menu module or segment')
        for n, (size, count, absolute, relative, address) in full.items():
            pos = positions[n, '_TEXT']
            require(len(pos['bindings']) == absolute + relative and
                    sum(b['relative'] for b in pos['bindings']) == relative, f'{n} menu bindings')
            if demo:
                require(pos['address'] == address, f'{n} demo placement')

        # CONST and _DATA have independent WLINK alignment.
        pool, tables, levels = (0xbbc, 0x12d84, 0x202c) if demo else (4, 0x814, 0x1640)
        start = pool
        for name, size in STRINGS.items():
            if name == 'shutstat':
                message = positions[name, 'CONST']
                require(message['offset'] == start and not message['bindings'], 'Shutdown text placement')
            else:
                source = positions[name, '_TEXT' if name in full else '_DATA']
                segment, = [c for c in source['companions'] if c['segment']['name'] == 'CONST']
                require((segment['status'], segment['object'], segment['offset'], segment['segment']['size']) ==
                        ('bytes_equal', 2, start, size), f'{name} string pool or alignment')
            start = (start + size + 3) & ~3
        start = tables
        for name, size in DEFAULTS.items():
            pos = positions[name, '_DATA']
            require(pos['offset'] == start and not pos['bindings'], f'{name} default placement')
            start += (size + 3) & ~3
        require(start == tables + 148, 'Unexpected default alignment')
        for name, (size, sites) in TABLES.items():
            pos = positions[name, '_DATA']
            require(pos['offset'] == start and len(pos['bindings']) == sites, f'{name} table layout')
            start += size

        flags, = positions['shutstat', 'CONST']['companions']
        require((flags['segment']['name'], flags['status'], flags['object'], flags['offset']) ==
                ('_DATA', 'bytes_equal', 2, start), 'Shutdown flag placement')
        names = ('network', 'audio', 'cd', 'timer', 'keyboard', 'video', 'group', 'text')
        expected = {(unit, '_shutdown_' + name, index) for index, name in enumerate(names)
                    for unit in ('frameprf', 'gameinit') if unit != 'gameinit' or name != 'group'}
        evidence = flags['peer_evidence']
        require(len(evidence) == len(expected) and
                {(sources[e['input'] - 1].stem, e['public'], e['public_offset']) for e in evidence} == expected
                and all(e['object'] == 2 and e['inferred_base'] == start + e['public_offset'] for e in evidence),
                'Startup and shutdown must address the same eight flags')
        names_table = positions['lvldefs', '_DATA']
        require(names_table['offset'] == levels and not names_table['bindings'], 'Level name placement')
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
        for pos in positions.values():
            add_providers(targets[demo], pos)
        origins = dict(menu=(1, positions['itemsel', '_TEXT']['offset'], 13771),
                       audio=(1, positions['audset', '_TEXT']['offset'], 175),
                       tables=(2, tables, 3628), pool=(2, pool, 1962), levels=(2, levels, 561))
        controls[demo] = local_fields(positions, origins)
    fields = controls[True]
    require(fields == controls[False] and len(fields) == 572 and sum(k[2] for k in fields) == 44,
            'Changed internal calls or data references')
    groups = provider_groups(targets[True])
    require(len(targets[True]) == 393 and len(groups) == 381 and groups == provider_groups(targets[False]),
            'Changed provider identity across menu ranges')
    return dict(constants=1957, defaults=143, alignment=10, tables=3472, levels=561, shutdown_flags=8,
                data_sites=376, providers=len(groups), internal=len(fields))


def verify(stage, rekit, reference, controls=None, *, startup_control=None, **comparisons):
    demo = reference.read_bytes()
    require(sha256(demo).hexdigest() == DEMO, 'Unknown demo')
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, records, cross, digest = IMAGES[key]
    image = stage / 'menus.exe'
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 12, records, records - cross, cross),
            'Unexpected menu image or LE layout')
    if key == LEGACY:
        require(demo[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    emulator = check_emulator.verify(stage, rekit, reference, key, **comparisons)
    assembly = check_runtime_assembly.verify(stage, rekit, reference, digest, comparisons.get('crt'))
    lib = stage / 'menus.lib'
    scopes = batch_scopes(rekit, lib, UNITS, controls if key == CLIB105 else None, direct=DIRECT)
    signature = scope_digest({'menuunit': scopes['menuunit']})
    require(scope_digest({k: v for k, v in scopes.items() if k != 'menuunit'}) ==
            '3b71909a9d01636f27fda7716dc077d9eed6e385a3a7256a1de2c8260aff8719',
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
    targets = {False: {}, True: {}}

    def bindings(unit, pos, original):
        if unit == 'menuunit':
            fields.update(internal(pos))
            add_providers(targets[False], pos, skip_renderer=True)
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
    original, matched = check_demo(rekit, stage / 'menuunit.obj', reference, image, digest, fields, targets[True])
    storage = dialogs(stage, rekit, image, reference, digest, targets)
    units = {**UNITS, **DIRECT}
    original.update({n: row[4] for n, row in units.items() if n != 'menuunit'})
    demo_code = sum(s[0] for s in PROVEN.values()) + sum(s[0] for n, s in CHAIN.items() if n != 'menuunit')
    startup = check_runtime_startup.verify(stage, rekit, reference, controls, 'menus', key, digest,
                                           crt=comparisons.get('crt'), control=startup_control)
    return dict(sha256=digest, records=records, signature=signature,
                code=sum(s[0] for s in units.values()), publics=sum(s[1] for s in units.values()),
                absolute=sum(s[2] for s in units.values()), relative=sum(s[3] for s in units.values()),
                demo_code=demo_code, internal=matched, data=storage,
                shared_exits=shared_returns(rekit, lib), runtime_members=len(CRT), startup=startup,
                linked=linked, demo=original, emulator=emulator, assembly=assembly)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the loose menu object')
    parser.add_argument('--repeat', type=Path, help='A second clean stage made with the same compiler')
    parser.add_argument('--compare-emu', type=Path, help='Original EMU387 library, for comparison only')
    parser.add_argument('--compare-math', type=Path, help='Historical 10.0a or 10.5 MATH387R control')
    parser.add_argument('--compare-crt', type=Path, help='Historical 10.0a CLIB3R control for the source-built runtime')
    parser.add_argument('--compare-menu', type=Path, help='Earlier menus.exe with source EMU387 and vendor math/hooks')
    parser.add_argument('--compare-startup', type=Path, help='Control EXE linked without rtstart.lib')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls,
                     startup_control=args.compare_startup, vendor=args.compare_emu, control=args.compare_menu, math=args.compare_math, crt=args.compare_crt)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*UNITS, *DIRECT, *DEFAULTS, 'lvldefs', 'shutstat', 'capmain', 'cfgmenu', 'dlgstate', 'menuhost',
                     '386inite', 'emu387', 'dosinite', 'fchop', 'hook387', 'stk386', '__stos', 'ini87386'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed menu build')
        results['hooks_repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'hooks.lib')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'menus.lib')
        results['assembly_repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'rtasm.lib')
        results['startup_repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'rtstart.lib')
    print(json.dumps(results, indent=2))
