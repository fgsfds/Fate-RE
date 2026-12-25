"""Verify a completed 10.0a renderer link, its split controls and the original LE."""
import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
import sys

from check_geometry import BLOCK
from check_library import Archive, LEGACY, batch_scopes, check_units, compare_archive
from check_netlink import UNITS as NETWORK, check_cache_storage
from check_raster import RASTER, check_raster, compare_original
from check_slopes import SLOPES
from check_unit import Trial, check_controls, split_exits
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from le_fixups import read_le_fixups
from match_objects import read_object
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, verify_leaf_relocations


# Consecutive groups in render.obj. Each row starts a new comparison at
# the given demo address. Do not use these ranges to build the executable.
PARTS = {
    'vesabios': (0x43a1d, 751, 16, ('free_video_dos_memory_', 'get_vesa_mode_info_',
                                    'query_vesa_mode_', 'map_video_memory_')),
    'vesainit': (0x43d0c, 1072, 59, ('initialize_vesa_mode_',)),
    'vesapage': (0x4413c, 228, 13, ('set_vesa_dac_width_', 'select_vesa_draw_page_')),
    'presregs': (0x44220, 1356, 56, ('present_regions_',)),
    'vesares': (0x4476c, 32, 3, ('reset_vesa_state_',)),
    'engheap': (0x4478c, 10, 0, ('engine_malloc_', 'engine_free_')),
    'rooms': (0x44796, 1088, 112, ('drawrooms_',)),
    'scanfull': (0x44bd6, 1853, 112, ('scansector_',)),
    'walfrnt': (0x45313, 532, 10, ('wallfront_',)),
    'sprfront': (0x45527, 79, 2, ('spritewallfront_',)),
    'bfront': (0x45576, 154, 12, ('bunchfront_',)),
    'wallbnch': (0x45610, 7950, 622, ('drawalls_',)),
    'prepwall': (0x4751e, 919, 51, ('prepwall_',)),
    'planes': (0x478b5, 3281, 301, ('ceilscan_', 'florscan_')),
    'wallcols': (0x48586, 6219, 368, ('wallscan_', 'maskwallscan_')),
    'transwal': (0x49dd1, 440, 20, ('transmaskwallscan_',)),
    'loadmap': (0x49f89, 401, 15, ('load_build_map_',)),
    'savemap': (0x4a11a, 378, 12, ('save_build_map_',)),
    'loadtabl': (0x4a294, 211, 10, ('loadtables_',)),
    'loadpal': (0x4a367, 281, 21, ('load_palette_tables_',)),
    'hline': (0x4a7f3, 565, 38, ('hline_',)),
    'transcol': (0x4aa28, 1542, 132, ('transmaskvline_', 'transmaskvline2_')),
    'vidshut': (0x4b390, 238, 14, ('shutdown_video_engine_',)),  # Includes table alignment.
    'wat100a/page100': (0x4b47e, 1679, 106, ('nextpage_',)),
    'loadart': (0x4bb0d, 1321, 80, ('loadtile_', 'allocatepermanenttile_', 'load_art_files_')),
    'clipline': (0x4c1b2, 225, 0, ('clipinsideboxline_',)),
    'scrncap': (0x4c293, 1532, 73, ('readpixel16_', 'screencapture_')),
    'sqrtinit': (0x4caaa, 144, 1, ('initksqrt_',)),
    'tilecopy': (0x4cb3a, 336, 8, ('copytilepiece_',)),
    'drawproj': (0x4cc8a, 1289, 71, ('drawmasks_',)),
    'maskdraw': (0x4d193, 1335, 106, ('drawmaskwall_',)),
    'wat100a/spr100': (0x4d6ca, 11175, 582, ('drawsprite_',)),
    'ceilspr': (0x50271, 1157, 52, ('ceilspritescan_', 'ceilspritehline_')),
    'sprpos': (0x506f6, 98, 5, ('setsprite_',)),
    'initspr': (0x507e3, 213, 14, ('initspritelists_',)),
    'insert': (0x508b8, 337, 22, ('insertsprite_', 'insertspritesect_', 'insertspritestat_')),
    'sprlists': (0x50a09, 442, 34, ('deletesprite_', 'deletespritesect_', 'deletespritestat_')),
    'sprchang': (0x50bc3, 160, 2, ('changespritesect_', 'changespritestat_')),
    'pushmove': (0x53edd, 999, 20, ('pushmove_',)),
    'rotpoint': (0x5437c, 146, 2, ('rotatepoint_',)),
    'wat100a/ega100': (0x55e2c, 690, 3, ('draw_ega_text_',)),
    'scrntxt': (0x560de, 519, 13, ('draw_screen_text_',)),
    'viewang': (0x56e8f, 123, 5, ('rebuild_view_angle_table_',)),
    'palookmk': (0x593b4, 462, 14, ('makepalookup_',)),
    'palinit': (0x59582, 968, 42, ('initialize_color_lookup_', 'getclosestcol_')),
    'stereo': (0x5994a, 676, 5, ('stereoinit_', 'set_vga_vertical_timing_', 'stereoblit_')),
    'setbrigh': (0x59bee, 318, 12, ('setbrightness_',)),
    'clpoly': (0x5b230, 3463, 196, ('clippoly_',)),
    'fillpoly': (0x5bfb7, 2026, 79, ('fillpolygon_',)),
    'cmpmir': (0x5d91e, 1192, 56, ('completemirror_',)),
}
RENDER = Trial('render', None, {k: v[3] for k, v in PARTS.items()}, 62605, 3602, 364, 69, 57,
               'a36796f5e094b4bbaa6ad0503d266a0e8e2d0a731f1d58d9d829db4df5c98a41',
               '3c105c7f332bc8d91073f7f33c4911f99cb3107857503a225a3ecbdf6d242080')
IMAGE = '3ee6286dc937ec90df230192d6b883a294b041dee258f77cf3e440460686e2bf'
RUNTIME = tuple("""
open printf cstrt386 exit read close lseek min filelen set386 segread intx386 int386
fmemcpy strncpy strncmp div nmalloc nfree write strcpy isatt seterrno dosret umaskval iomode iob
fprtf cmain386 inirt386 seg386 crwd386 _clse __stos intxa386 memalloc grownear nmemneed
heapmod stack386 stk386 errno stinit fputc ioalloc prtf flush cinit ___argc
minreal heapen sbrk386 amblksiz xmsg initfile ioexit chktty itoa noefgfmt ltoa
toupper qwrit enterdb allocfp fclose gtpid ftell remove tell unlnk
""".split())
SERVICES = {name: NETWORK[name] for name in ('exitcb', 'exitreg', 'cacheunt', 'dpmirm', 'dpmifar')}
LIBRARY = {
    'getangle': (236, 1, 2, 0, 0x4c94c),
    'updsect': (184, 1, 5, 3, 0x542c4),
    'inside': (189, 1, 6, 0, 0x4c88f),
    'clbox': (235, 1, 2, 0, 0x4c0c7),
    'animate': SLOPES.units['animate'],
}
GEOMETRY = {k: v for k, v in BLOCK.items() if k != 'cmpmir'}
GEOMETRY['pallook'] = SLOPES.units['pallook']


DRAWING = {
    'rot100': (8116, 2, 293, 67, 0x57181),
    'clipfour': (639, 1, 30, 0, 0x59135),
    'map100': (5380, 1, 289, 12, 0x59d2c),
}


def aliases(stage):
    # WLINK's map must independently confirm every spelling and provider.
    pairs = {}
    for line in (stage / 'render.rsp').read_text('ascii').splitlines():
        if line.startswith('alias '):
            source, target = line[6:].split('=')
            names = FUNCTION_ADDRESSES if source in FUNCTION_ADDRESSES else DATA_OFFSETS
            require(source != target and source not in pairs and names[source] == names[target],
                    f'Unmatched demo aliases {source}, {target}')
            pairs[source] = target
    require(len(pairs) == 66 and pairs.get('_open') == 'open_', 'Renderer aliases changed')
    return pairs


def demo_address(offset):
    for start, size, _, _ in PARTS.values():
        if 0 <= offset < size:
            return start + offset
        offset -= size
    raise ValueError('Renderer offset outside the ordered unit')


def check_original(original, body, fields, targets):
    """Compare literal runs, every relocation and all externalized return operands."""
    pointers = read_le_fixups(original)['pointers']
    words = {}
    callbacks = {}
    local = {}
    for binding in fields:
        name = binding['target'].get('external')
        site = binding['site']
        relative = binding['relative']
        if name is None:
            require(not relative and binding['object'] == 1 and binding['target']['segment'] == 1,
                    'Page dispatch must address CODE')
            local[site] = binding['addend']
            words[site] = demo_address(binding['addend']) - 0x10000, False
            continue
        if not relative and name == 'free_video_dos_memory_':
            names = CODE_OFFSETS
            callbacks[site] = name
        else:
            names = FUNCTION_ADDRESSES if relative else DATA_OFFSETS
        value = names[name] + binding['addend']
        require(binding['object'] == (1 if relative or site in callbacks else 2), f'Wrong provider for {name}')
        words[site] = value & 0xffffffff, relative
    require(len(local) == 7, 'Expected six page targets and their dispatch field')
    require(list(callbacks.values()) == ['free_video_dos_memory_'], 'Missing VESA cleanup callback')
    require(len(words) == RENDER.absolute + RENDER.relative and not words.keys() & targets.keys(),
            'Overlapping renderer fields')
    words.update({site: (target, True) for site, target in targets.items()})
    begin = 0
    for unit, (address, size, count, _) in PARTS.items():
        end = begin + size
        raw = address + 0x25600
        code = original[raw:raw + size]
        data = {}
        cursor = 0
        for site in sorted(s for s in words if begin <= s < end):
            pos = site - begin
            require(cursor <= pos <= size - 4 and body[begin + cursor:site] == code[cursor:pos],
                    f'{unit} literal run before {pos:#x}')
            value, relative = words.pop(site)
            if relative:
                actual = address + pos + 4 + unpack_from('<i', code, pos)[0]
            else:
                data[pos] = value
                actual = unpack_from('<I', code, pos)[0]
            require(actual == value, f'{unit} target at {pos:#x}')
            cursor = pos + 4
        require(len(data) == count and body[begin + cursor:end] == code[cursor:], f'{unit} tail')
        code_refs = {pos: value for pos, value in data.items() if begin + pos in callbacks or begin + pos in local}
        verify_leaf_relocations(code, data, pointers, address, code_bindings=code_refs)
        begin = end
    require(begin == len(body) and not words, 'Incomplete renderer comparison')


# Six cases followed by the CODE operand of the indexed indirect jump.
PAGE_TARGETS = {0: 422, 4: 1014, 8: 1121, 12: 1141, 16: 1181, 20: 1215, 418: 0}


def page_control(code, scope, base):
    """Compare the isolated table at zero with the same table following the columns."""
    require(len(code) == 1679 and code[414:418] == bytes.fromhex('2eff2495'), 'Page dispatch')
    page = bytearray(code)
    targets = PAGE_TARGETS.copy()
    fields = []
    for field in scope['fields']:
        if 'external' in field['target']:
            fields.append(field)
            continue
        site = field['site']
        offset = targets.pop(site)
        require(field['target'] == field['section'] and field['target']['segment'] == 1 and
                field['kind'] == 'OMF:9' and field['width'] == 4 and not field['relative']
                and not field['displacement'] and field['addend'] == offset
                and unpack_from('<I', code, site)[0] == offset, 'Page target or addend changed')
        encoded = pack('<I', base + offset)
        page[site:site+4] = encoded
        fields.append(dict(field, target=dict(field['target'], size=RENDER.size),
                           stored=encoded.hex(), addend=base + offset))
    require(not targets, 'Missing page CODE field')
    return bytes(page), dict(scope, fields=fields), 24


def deletion_control(code, scope):
    # Only the deletions come from sprlists. Each exits twice through
    # the last six bytes of the private insertion helper in that control.
    split, restore = 332, 171
    publics = scope['layout']['publics']
    require(len(code) == 774 and [p['offset'] for p in publics] == [0, 21, 177, 332, 352, 563]
            and [p['name'] for p in publics[:3]] == list(PARTS['insert'][3])
            and code[restore:restore+6] == bytes.fromhex('5f5e5a595bc3'), 'Sprite list split')
    jumps = {}
    for pos in (383, 558, 594, 769):
        require(code[pos] == 0xe9 and pos + 5 + unpack_from('<i', code, pos+1)[0] == restore,
                'Deletion control misses the insertion restore')
        jumps[pos+1-split] = ('transmaskvline_', 407, code[restore:restore+6])
    tail = [dict(p, offset=p['offset']-split) for p in publics[3:]]
    fields = [dict(f, site=f['site']-split) for f in scope['fields'] if f['site'] >= split]
    require(len(fields) == 36 and all(f['site'] + f['width'] <= split
                                     for f in scope['fields'] if f['site'] < split), 'Deletion fixups')
    layout = dict(scope['layout'], publics=tail, size=len(code)-split)
    return code[split:], dict(scope, layout=layout, fields=fields, local_returns=jumps), 0


def renderer_control(unit, controls, base):
    """Place the independent controls in compiler order for post-link checks only."""
    code, scope = controls[unit]
    if unit == 'sprlists':
        return deletion_control(code, scope)
    if unit == 'vidshut':
        grouped, extra = controls['pgreturn']
        require(len(code) == 236 and grouped[1542:1774] == code[:-4]
                and grouped[1778:1780] == bytes.fromhex('8bc0')
                and extra['layout']['publics'][-1]['offset'] == 1804,
                'Grouped shutdown or page alignment')
        return code + grouped[1778:1780], scope, 0
    if unit == 'savemap':
        # Watcom spells the cdecl symbol differently when the screen
        # capture declaration is present. The WLINK alias is checked too.
        fields = list(scope['fields'])
        index, = [i for i, f in enumerate(fields) if f['target'].get('external') == 'open_']
        field = fields[index]
        require(field['relative'] and FUNCTION_ADDRESSES['open_'] == FUNCTION_ADDRESSES['_open'],
                'Map save open alias')
        fields[index] = dict(field, target=dict(field['target'], external='_open'))
        return code, dict(scope, fields=fields), 0
    if unit == 'wat100a/page100':
        return page_control(code, scope, base)
    if unit != 'stereo':
        return code, scope, 0

    timing, extra = controls['vgavtime']
    first, second = scope['layout']['publics']
    vertical, = extra['layout']['publics']
    cut = second['offset']
    require((len(code), cut, len(timing), vertical['offset']) == (273, 123, 403, 0),
            'Stereo split points')
    before, *after = scope['fields']
    require(before['site'] + 4 <= cut and len(after) == 5 and
            all(f['site'] >= cut for f in after), 'Stereo control fields')
    # Preserve both public offsets and the symbolic timing return.
    fields = [before, *(dict(f, site=cut + f['site']) for f in extra['fields']),
              *(dict(f, site=len(timing) + f['site']) for f in after)]
    layout = dict(scope['layout'], size=676, publics=[
        first, dict(vertical, offset=cut), dict(second, offset=cut + len(timing))])
    return code[:cut] + timing + code[cut:], dict(scope, layout=layout, fields=fields), 0


def check_renderer(rekit, obj, original, controls, linked):
    layout = report(rekit, 'omf-layout', obj, '--segment', 'CODE', '--slice', '0', str(RENDER.size),
                    '--x86-32-from', '0', '--x86-32-returns')
    fields = report(rekit, 'relocs', obj)
    digest = sha256(json.dumps(fields, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(layout['segment_sha256'] == RENDER.code_sha and digest == RENDER.fixups_sha,
            'Renderer CODE or ordered FIXUPP records changed')
    jumps, exits = split_exits(layout, RENDER)
    tails = layout['shared_return_candidates']
    require(tails['decoded_publics'] == 70 and not tails['incomplete_publics']
            and len(tails['jumps']) == 58, 'Incomplete shared-return scan')
    targets = {j['next_site'] - 4: demo_address(j['target']) for j in jumps
               if j['immediate_width'] == 4 and j['next_site'] - 4 in exits}
    require(targets.keys() == exits.keys(), 'Missing inter-object jump')

    def verify_return(site, external):
        require(targets[site] == FUNCTION_ADDRESSES[external], f'Wrong shared exit for {external}')

    check_controls(rekit, obj, controls, fields, exits, RENDER, check_exit=verify_return,
                   companions=('vgavtime', 'pgreturn'), adjust=renderer_control)
    segments, _ = read_object(obj.read_bytes())
    check_original(original, bytes(segments[1]['data']), linked, targets)
    return dict(code=RENDER.size, absolute=RENDER.absolute, relative=RENDER.relative,
                inter_object_jumps=len(exits), cross_public_jumps=len(jumps))


def check_presentation(scopes, positions, bound, aliases):
    """Check resolved destinations, including aliases for the ART file operations."""
    providers = {}
    for name in ('cacheunt', 'rot100', 'render'):
        for symbol in scopes[name]['layout']['publics']:
            providers[symbol['name']] = positions[name] - 0x10000 + symbol['offset']
    cache = positions['cacheunt'] - 0x10000
    renderer = positions['render'] - 0x10000
    page = providers['nextpage_'] - 24
    dispatch = {}
    calls = Counter()
    for field in bound['render']:
        target = field['target'].get('external')
        if target is None:
            site = renderer + field['site'] - page
            require(not field['relative'] and field['object'] == 1
                    and field['offset'] == renderer + field['addend'], 'Page relocation base')
            dispatch[site] = field['offset'] - page
            continue
        if not field['relative']:
            continue
        name = aliases.get(target, target)
        if name in providers:
            require(field['object'] == 1 and not field['addend'] and
                    field['offset'] == providers[name], f'Wrong rendering call to {name}')
            calls[name] += 1
    require(dispatch == PAGE_TARGETS, 'The linked switch disagrees with the page control')
    require(sum(count for name, count in calls.items()
                if cache <= providers[name] < cache + SERVICES['cacheunt'][0]) == 49,
            'Expected all cache, ART, map, table and palette calls')
    for name, count in {'agecache_': 1, 'dorotatesprite_': 2, 'stereoblit_': 1,
                        'present_regions_': 1, 'set_vga_vertical_timing_': 1,
                        'getclosestcol_': 1, 'initialize_color_lookup_': 1,
                        'initksqrt_': 1, 'initspritelists_': 1, 'insertsprite_': 1,
                        'deletespritesect_': 2, 'deletespritestat_': 2, 'changespritesect_': 1,
                        'insertspritesect_': 2, 'insertspritestat_': 2,
                        'engine_free_': 6, 'reset_vesa_state_': 1}.items():
        require(calls[name] == count, f'Missing presentation link to {name}')


def verify(stage, rekit, reference, controls):
    image = stage / 'render.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == LEGACY,
            'Unknown renderer runtime')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == IMAGE and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (10832, 2, 27, 5388, 5385, 3), 'Unexpected native LE')
    original = reference.read_bytes()
    require(sha256(original).hexdigest() == DEMO and image.read_bytes()[:10832] == original[:10832],
            'Unexpected reference or DOS prefix')
    trial = Archive('render', LIBRARY, RUNTIME, {'rndhost.obj': (32, 0x10010), 'returns.obj': (14, 0x10030)},
                    (23, 149, 505), experimental=('render', 'grouscan', 'raster'),
                    control_paths={'align': 'slopes.obj', 'rot100': 'wat100a/rot100.obj',
                                   'clipfour': 'clippoly.obj', 'map100': 'wat100a/map100.obj'},
                    direct={**SERVICES, 'render': (RENDER.size, 70, RENDER.absolute, RENDER.relative, None),
                            **GEOMETRY, **DRAWING, **RASTER}, aliases=aliases(stage))
    scopes = batch_scopes(rekit, stage / 'render.lib', LIBRARY, controls, direct=trial.direct,
                          experimental=trial.experimental, control_paths=trial.control_paths)
    bound, original_bindings = {}, {}

    def collect(name, position, demo):
        bindings = original_bindings if demo else bound
        bindings[name] = position['bindings']

    positions = check_units(trial, rekit, stage, image, scopes=scopes, check_bindings=collect)
    cursor = 0x1003e
    for name, spec in SERVICES.items():
        require(positions[name] == cursor, f'Wrong service placement for {name}')
        cursor += spec[0]
    require(positions['render'] == cursor, 'Wrong renderer base')
    # From the two DPMI entries through palette loading there are no
    # gaps between the original CODE ranges or between linked functions.
    start = SERVICES['dpmirm'][4]
    origin = positions['dpmirm']
    for address, size, _, _ in PARTS.values():
        require(cursor - origin == address - start, 'Nonconsecutive renderer prefix')
        cursor += size
        if address == PARTS['loadpal'][0]:
            break
    require(cursor - origin == 27766, 'DPMI through palette loading')
    cursor = positions['render']
    callback, = (b for b in bound['render'] if not b['relative'] and b['object'] == 1
                 and b['target'].get('external') == 'free_video_dos_memory_')
    require(callback['offset'] == cursor - 0x10000, 'Cleanup callback misses the VESA entry')
    crossing = [(name, f['site'], f['target'].get('external')) for name, fields in bound.items()
                for f in fields if not f['relative'] and (positions[name] + f['site']) % 4096 > 4092]
    require(crossing == [('render', 29786, '_permtail'), ('render', 42073, '_tilesizy'),
                         ('grouscan', 2969, '_globalx1')],
            'Wrong cross-page fields')
    # The final mirror function now runs directly into the six geometry objects.
    mirror = positions['render'] + RENDER.size - PARTS['cmpmir'][1]
    cursor = positions['render'] + RENDER.size
    for name, (size, _, _, _, address) in GEOMETRY.items():
        require(positions[name] == cursor and cursor - mirror == address - PARTS['cmpmir'][0],
                f'Geometry gap before {name}')
        cursor += size
    require(cursor - mirror == 9703, 'Geometry length')
    for name, (size, *_) in DRAWING.items():
        require(positions[name] == cursor, f'Drawing gap before {name}')
        cursor += size
    require(positions['clipfour'] - positions['rot100'] == 0x59135 - 0x57181, 'Rotation clipper offset')
    require(positions['raster'] == (cursor + 15) & ~15, 'Raster padding')
    # Both sector and floor-sprite passes call the same clipper and filler.
    for symbol in ('clippoly_', 'fillpolygon_'):
        offset, = (s['offset'] for s in scopes['render']['symbols'] if s['name'] == symbol)
        target = positions['render'] - 0x10000 + offset
        calls = [b['offset'] for b in bound['map100'] if b['target'].get('external') == symbol]
        require(calls == [target, target], f'Wrong overhead map target {symbol}')
    check_presentation(scopes, positions, bound, trial.aliases)
    fileoffs, = {f['offset'] for f in bound['cacheunt'] if f['target'].get('external') == '_fileoffs'}
    check_cache_storage(rekit, stage, image, fileoffs)
    check_raster(scopes['raster'], positions, bound, False)
    original_units = replace(trial, direct={**SERVICES, **GEOMETRY, **DRAWING, **RASTER})
    original_positions = check_units(original_units, rekit, stage, reference, demo=True, check_bindings=collect)
    check_raster(scopes['raster'], original_positions, original_bindings, True)
    renderer = check_renderer(rekit, stage / 'render.obj', original, controls, bound['render'])
    return dict(sha256=IMAGE, records=le['records'], sites=le['unique_sites'],
                prefix=le['header_offset'], renderer=renderer, geometry=positions['rot100'] - mirror,
                drawing=cursor - positions['rot100'], raster=RASTER['raster'][0])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, required=True, help='Exact build including wat100a')
    parser.add_argument('--repeat', type=Path)
    parser.add_argument('--raster-control', type=Path, help='Optional original A.OBJ for OMF comparison')
    args = parser.parse_args()
    checks = args.rekit, args.reference, args.controls
    result = verify(args.stage, *checks)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Need separate stages')
        require(verify(args.repeat, *checks) == result, 'Renderer link changed')
        for unit in (*LIBRARY, *SERVICES, *GEOMETRY, *DRAWING, *RASTER, 'rndhost', 'returns', 'render'):
            filename = unit + '.obj'
            require((args.stage / filename).read_bytes() == (args.repeat / filename).read_bytes(),
                    f'{filename} changed')
        result['library'] = compare_archive(args.rekit, args.stage, args.repeat, 'render.lib')
    if args.raster_control:
        compare_original(args.rekit, args.stage / 'raster.obj', args.raster_control)
        result['raster_control'] = True
    print(json.dumps(result, indent=2))
