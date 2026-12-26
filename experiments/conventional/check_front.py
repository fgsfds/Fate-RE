"""Check the front-end WLIB archive, native LE image and demo symbol bindings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

import check_runtime_heap
import check_runtime_startup
from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from check_storage import data_scopes, local_fields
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
    'vidsetup': (2855, 12, 151, 80, 0x36ac2),
    'cdaudio': (2295, 20, 153, 46, 0x375e9),
    'prestep': (181, 1, 17, 0, 0x37ee0),
    'weapover': (169, 1, 11, 1, 0x37f95),
}
DIRECT = {
    'ksqrt': (54, 1, 2, 0, 0x4ca38),
    'getangle': (236, 1, 2, 0, 0x4c94c),
    'mouse': (90, 2, 2, 0, 0x5440e),
    'vgapal': (50, 2, 0, 0, 0x40b82),
    'rtfmove': (98, 1, 0, 0, 0x630ce),
}
CRT = tuple("""vsprintf argcv386 outp nmalloc set386 open lseek read nfree close sprintf labs strcpy
write atoi itoa strlen memmove stricmp toupper __stos flushall getch exit strupr strstr strtok
segread intx386 int386 cstrt386 prtf memalloc nmemneed heapmod isatt seterrno
dosret umaskval iomode iob _clse stack386 stk386 istable stinit flush crwd386 bits intxa386
cmain386 inirt386 seg386 noefgfmt ltoa ___argc minreal heapen amblksiz errno xmsg
initfile ioexit qwrit cinit enterdb allocfp fclose gtpid ftell remove tell unlnk""".split())
GRAPH = tuple("""outtextr textposr setvideor bkcolorr textcolr textwindr clearscrr dispcursr globalr scrollwr
putcharr getconfr cursorr devutilsr grcgar grhgcr gregar grvgar grsvgar setrowsr sysmtyper
setchsizr settxtorr settxpthr setchspcr settxtalr clipr remappalr cnvcolorr plotactnr fillmaskr
colorr l1blockr std imagesizr gstklowr font8x8 hercfont seginitr l1liner cgautils setmoder
hgcutils egautils vgautils svgautil fast256r svgainfor windfuncr l1fillr l1clipr l0drwlinr bit
fdfs386 grmath fsi386 ifs386 fsfd386 dummyr""".split())
IMAGES = {
    LEGACY: (10832, 2189, '6aa8eb0386f0e422847f5be7cb36fdc1636d5da8c8fa194fa8a33a298361aa83',
             '93701eb6ae0d6bed268dc2b3217b5fe0b1da6ce43a9bea4b94c223b7ec4cc85e', 0x720),
    CLIB105: (11392, 2212, '12d0c06606cbfc18d2909899122ba57e637f4071078a3cd24ed46ea2dd4cec46',
              '95a4c2dd3b078e65f3793e0451b654abadf63ce0d73a5a5c53b9a9f78f087c04', 0x730),
}
SIGNATURE = '88ccf806718d3a60622258b6c5cd4a8a6c5a630e280e025ae95131619d773b40'
DATA = ('setupdat', 'animdefs')
ANIMATION = {
    '_weapon_bob_angle': '_prestep_value',
    '_weapon_bob_scale': '_prestep_direction',
    '_weapon_bob_limit': '_prestep_speed',
    '_weapon_idle': '_prestep_hold',
}
ALIASES = {
    **ANIMATION,
    'report_timer_error_': 'report_game_error_',
    'report_audio_config_error_': 'report_game_error_',
    'video_vformat_': 'vsprintf_',
    '_argument_count': '__argc',
    '_argument_vector': '__argv',
    'output_video_string_': '_outtext_',
    'set_text_position_': '_settextposition_',
    'set_video_mode_': '_setvideomode_',
    'set_background_color_': '_setbkcolor_',
    'set_text_color_': '_settextcolor_',
    'get_text_color_': '_gettextcolor_',
    'set_text_window_': '_settextwindow_',
    'clear_screen_': '_clearscreen_',
    'set_cursor_enabled_': '_displaycursor_',
}
FRONT = Archive('front', UNITS, CRT, {'fronthst.obj': (491, 0x13d7a)}, (23, 336, 316),
                direct=DIRECT, aliases=ALIASES)


def initialized_data(stage, rekit, controls):
    tables = data_scopes(stage, rekit, controls, DATA,
                         '4597de803d962307d5c1e07ef54b5e5c091b03bd53daecbccb354e1bfab3d81c')
    require([(t['layout']['size'], t['relocations']) for t in tables] == [(148, 13), (13, 0)],
            'Changed configuration and animation data')
    _, messages = data_scopes(stage, rekit, controls, ('setupdat', 'cdaudio'),
                              '16d5bbaf9cbc096879a069db7db5b528ac4d46305eaae983e9e0a86b4691431b',
                              segment='CONST', unique_nonempty=True)
    diff = report(rekit, 'diff', stage / 'cdaudio.obj', stage / 'front.lib', '--segment',
                  str(messages['segment']['segment']), '--actual-member', str(tuple(UNITS).index('cdaudio') + 1))
    require(diff['bytes_equal'] and diff['relocations_equal'], 'Changed archived CD messages')


def internal_fields(info, demo, data_base):
    links = info['correlations']
    require(not links['conflicts'] and not links['competing_starts'] and len(links['data_links']) == 77,
            'Changed configuration or animation consumers')
    require({x['symbol']: (x['provider']['spelling'], x['delta']) for x in links['data_aliases']} ==
            {name: (target, 0) for name, target in ANIMATION.items()}, 'Changed weapon animation aliases')
    positions = {}
    for source in info['inputs']:
        for match in source['matches']:
            member = match['member']
            name = PureWindowsPath(member['name'] if member else source['path']).stem.lower()
            if name == 'fronthst':
                continue
            pos, = match['placements']
            require(name not in positions, f'Duplicate {name} placement')
            expected = ('data_object', 2) if name in DATA else ('code_object', 1)
            require(source.get(expected[0]) == expected[1], f'Wrong LE object for {name}')
            positions[name] = pos
    require(set(positions) == {*UNITS, *DIRECT, *DATA}, 'Incomplete front-end module placements')

    # The two string pools and the initialized tables are independently
    # contiguous. The CRT changes the separation between the two ranges.
    pool, data = (0x61c, 0x12cf0) if demo else (4, data_base)
    for name, delta, size in (('setupdat', 0, 1380), ('cdaudio', 1380, 60)):
        part, = [p for p in positions[name]['companions'] if p['segment']['name'] == 'CONST']
        require((part['status'], part['object'], part['offset'], part['segment']['size']) ==
                ('bytes_equal', 2, pool + delta, size), f'{name} string layout')
    for name, delta, count in (('setupdat', 0, 13), ('animdefs', 148, 0)):
        pos = positions[name]
        require(pos['offset'] == data + delta and len(pos['bindings']) == count,
                f'{name} DATA layout')
    return local_fields(positions, dict(code=(1, positions['interp']['offset'], 15194),
                                        move=(1, positions['rtfmove']['offset'], 98),
                                        data=(2, data, 161), pool=(2, pool, 1440)))


def verify(stage, rekit, reference, controls=None, *, crt=None, startup_control=None, heap_control=None):
    require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown demo')
    image = stage / 'front.exe'
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, records, digest, graph, data_base = IMAGES[key]
    require(sha256((stage / 'lib386/dos/graph.lib').read_bytes()).hexdigest() == graph, 'Unknown GRAPH')
    selected = re.findall(r'^Module: .*?graph\.lib\(([^)]+)\)', (stage / 'front.map').read_text('ascii'),
                          re.I | re.M)
    require(tuple(selected) == GRAPH, 'Unexpected graphics providers')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 17, records, records - 2, 2),
            'Unexpected front-end image or LE layout')
    if key == LEGACY:
        require(reference.read_bytes()[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    scopes = batch_scopes(rekit, stage / 'front.lib', UNITS, controls, direct=DIRECT)
    signature = sha256(json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(signature == SIGNATURE, 'Changed front-end CODE, symbols or ordered OMF fields')

    initialized_data(stage, rekit, controls)
    targets = {}

    def providers(comparison):
        require(comparison['equal'] and comparison['control_sha256'] == digest and
                (comparison['external_names'], comparison['providers']) == (315, 309),
                'Changed provider identities or target objects')
        shared = {(s['object'], frozenset(s['references'])) for s in comparison['shared']}
        errors = frozenset(('report_audio_config_error_', 'report_timer_error_', 'report_game_error_'))
        expected = {(2, frozenset(pair)) for pair in ANIMATION.items()} | {(1, errors)}
        require(shared == expected, 'Unexpected shared front-end targets')

    def collect(info, demo):
        targets[demo] = internal_fields(info, demo, data_base)

    original = check_units(FRONT, rekit, stage, reference, demo=True, scopes=scopes,
                           data_inputs=(DATA, collect), compare_providers=providers)
    linked = check_units(FRONT, rekit, stage, image, scopes=scopes, data_inputs=(DATA, collect))
    for name in UNITS:
        require(linked[name] - 0x10010 == original[name] - 0x344e4, f'{name} relative placement changed')
    fields = targets[True]
    require(fields.get(('cdaudio', 1041, True)) == ('move', 0), 'Wrong CD driver name copy')
    require(fields == targets[False] and len(fields) == 360 and sum(k[2] for k in fields) == 116 and
            sum(v[0] == 'code' for v in fields.values()) == 159, 'Changed internal calls or data targets')
    startup = check_runtime_startup.verify(stage, rekit, reference, controls, 'front', key, digest,
                                           crt=crt, control=startup_control)
    heap = check_runtime_heap.verify(stage, rekit, reference, controls, key, digest,
                                     crt=crt, control=heap_control)
    return dict(sha256=digest, records=records, unique_sites=records - 2, signature=signature,
                code=sum(x[0] for x in UNITS.values()), publics=sum(x[1] for x in UNITS.values()),
                absolute=sum(x[2] for x in UNITS.values()), relative=sum(x[3] for x in UNITS.values()),
                runtime_members=len(CRT), startup=startup, heap=heap,
                graphics_members=len(GRAPH), internal=len(fields),
                linked=linked, demo=original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the game and runtime objects')
    parser.add_argument('--repeat', type=Path, help='A second clean stage made with the same compiler')
    parser.add_argument('--compare-crt', type=Path, help='Historical 10.0a CLIB3R control for rtstart.lib and rtheap.lib')
    parser.add_argument('--compare-startup', type=Path, help='Control EXE linked without rtstart.lib')
    parser.add_argument('--compare-heap', type=Path, help='Control EXE linked without rtheap.lib')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls,
                     crt=args.compare_crt, startup_control=args.compare_startup, heap_control=args.compare_heap)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        runtime = check_runtime_startup.MEMBERS + check_runtime_heap.MEMBERS
        for unit in (*UNITS, *DIRECT, *DATA, 'fronthst', *(name for name, _ in runtime)):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed front-end build')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'front.lib')
        results['startup_repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'rtstart.lib')
        results['heap_repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'rtheap.lib')
    print(json.dumps(results, indent=2))
