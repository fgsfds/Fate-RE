"""Verify a completed 10.0a renderer link, its split controls and the original LE."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

from check_geometry import BLOCK
from check_library import Archive, LEGACY, check_units, compare_archive
from check_slopes import SLOPES
from check_unit import Trial, check_controls, split_exits
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from le_fixups import read_le_fixups
from match_objects import read_object
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, verify_leaf_relocations


# Consecutive groups in render.obj. Each row starts a new comparison at
# the given demo address. Do not use these ranges to build the executable.
PARTS = {
    'presregs': (0x44220, 1356, 56, ('present_regions_',)),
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
    'hline': (0x4a7f3, 565, 38, ('hline_',)),
    'transcol': (0x4aa28, 1542, 132, ('transmaskvline_', 'transmaskvline2_')),
    'loadart': (0x4bb0d, 1321, 80, ('loadtile_', 'allocatepermanenttile_', 'load_art_files_')),
    'clipline': (0x4c1b2, 225, 0, ('clipinsideboxline_',)),
    'scrncap': (0x4c293, 1532, 73, ('readpixel16_', 'screencapture_')),
    'tilecopy': (0x4cb3a, 336, 8, ('copytilepiece_',)),
    'drawproj': (0x4cc8a, 1289, 71, ('drawmasks_',)),
    'maskdraw': (0x4d193, 1335, 106, ('drawmaskwall_',)),
    'wat100a/spr100': (0x4d6ca, 11175, 582, ('drawsprite_',)),
    'ceilspr': (0x50271, 1157, 52, ('ceilspritescan_', 'ceilspritehline_')),
    'pushmove': (0x53edd, 999, 20, ('pushmove_',)),
    'rotpoint': (0x5437c, 146, 2, ('rotatepoint_',)),
    'wat100a/ega100': (0x55e2c, 690, 3, ('draw_ega_text_',)),
    'setbrigh': (0x59bee, 318, 12, ('setbrightness_',)),
    'fillpoly': (0x5bfb7, 2026, 79, ('fillpolygon_',)),
    'cmpmir': (0x5d91e, 1192, 56, ('completemirror_',)),
}
RENDER = Trial('render', None, {k: v[3] for k, v in PARTS.items()}, 49719, 2980, 243, 45, 33,
               'd132c0856dc12ef887f017bd586d7d284ea9fb6edae504fab0204f6b2a82d3dd',
               '2728c7e5efb2c7a75f7e7cef980bb4b95f4c6f84d353f47e797f07fc022a6851')
IMAGE = '93f28814b93b25f80e137ae8a4dfab66e86e47e7f921e72e05b749a5a2dc8048'
RUNTIME = tuple("""
open cstrt386 printf exit strcpy write close isatt seterrno dosret umaskval
iomode iob cmain386 inirt386 seg386 crwd386 fprtf stack386 stk386 _clse errno
stinit cinit ___argc fputc ioalloc prtf flush xmsg initfile ioexit amblksiz
chktty nmalloc itoa noefgfmt ltoa toupper qwrit lseek enterdb allocfp fclose
memalloc grownear nmemneed heapmod set386 nfree gtpid ftell remove minreal
heapen sbrk386 __stos tell unlnk
""".split())
LIBRARY = {
    'getangle': (236, 1, 2, 0, 0x4c94c),
    'updsect': (184, 1, 5, 3, 0x542c4),
    'inside': (189, 1, 6, 0, 0x4c88f),
    'clbox': (235, 1, 2, 0, 0x4c0c7),
    'animate': SLOPES.units['animate'],
}
GEOMETRY = {k: v for k, v in BLOCK.items() if k != 'cmpmir'}
GEOMETRY['pallook'] = SLOPES.units['pallook']


def aliases(stage):
    # WLINK's map must independently confirm every spelling and provider.
    pairs = {}
    for line in (stage / 'render.rsp').read_text('ascii').splitlines():
        if line.startswith('alias '):
            source, target = line[6:].split('=')
            names = FUNCTION_ADDRESSES if source == '_open' else DATA_OFFSETS
            require(source != target and source not in pairs and names[source] == names[target],
                    f'Unmatched demo aliases {source}, {target}')
            pairs[source] = target
    require(len(pairs) == 38 and pairs.get('_open') == 'open_', 'Renderer aliases changed')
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
    for binding in fields:
        name = binding['target']['external']
        site = binding['site']
        relative = binding['relative']
        names = FUNCTION_ADDRESSES if relative else DATA_OFFSETS
        value = names[name] + binding['addend']
        require(binding['object'] == (1 if relative else 2), f'Wrong provider for {name}')
        words[site] = value & 0xffffffff, relative
    require(len(words) == 3223 and not words.keys() & targets.keys(), 'Overlapping renderer fields')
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
        verify_leaf_relocations(code, data, pointers, address)
        begin = end
    require(begin == len(body) and not words, 'Incomplete renderer comparison')


def check_renderer(rekit, obj, original, controls, linked):
    layout = report(rekit, 'omf-layout', obj, '--segment', 'CODE', '--slice', '0', str(RENDER.size),
                    '--x86-32-from', '0', '--x86-32-returns')
    fields = report(rekit, 'relocs', obj)
    digest = sha256(json.dumps(fields, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(layout['segment_sha256'] == RENDER.code_sha and digest == RENDER.fixups_sha,
            'Renderer CODE or ordered FIXUPP records changed')
    jumps, exits = split_exits(layout, RENDER)
    tails = layout['shared_return_candidates']
    require(tails['decoded_publics'] == 34 and not tails['incomplete_publics']
            and len(tails['jumps']) == 34, 'Incomplete shared-return scan')
    targets = {j['next_site'] - 4: demo_address(j['target']) for j in jumps
               if j['immediate_width'] == 4 and j['next_site'] - 4 in exits}
    require(targets.keys() == exits.keys(), 'Missing inter-object jump')

    def verify_return(site, external):
        require(targets[site] == FUNCTION_ADDRESSES[external], f'Wrong shared exit for {external}')

    check_controls(rekit, obj, controls, fields, exits, RENDER, check_exit=verify_return)
    segments, _ = read_object(obj.read_bytes())
    check_original(original, bytes(segments[1]['data']), linked, targets)
    return dict(code=RENDER.size, absolute=RENDER.absolute, relative=RENDER.relative,
                inter_object_jumps=len(exits), cross_public_jumps=len(jumps))


def verify(stage, rekit, reference, controls):
    image = stage / 'render.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == LEGACY,
            'Unknown renderer runtime')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == IMAGE and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (10832, 2, 18, 3635, 3634, 1), 'Unexpected native LE')
    original = reference.read_bytes()
    require(sha256(original).hexdigest() == DEMO and image.read_bytes()[:10832] == original[:10832],
            'Unexpected reference or DOS prefix')
    trial = Archive('render', LIBRARY, RUNTIME, {'rndhost.obj': (32, 0x10010), 'returns.obj': (14, 0x10030)},
                    (14, 86, 333), experimental=('render', 'grouscan'), control_paths={'align': 'slopes.obj'},
                    direct={'render': (49719, 34, 2980, 243, None), **GEOMETRY}, aliases=aliases(stage))
    bound = {}

    def collect(name, position, demo):
        bound[name] = position['bindings']

    positions = check_units(trial, rekit, stage, image, controls, check_bindings=collect)
    require(positions['render'] == 0x1003e, 'Wrong renderer base')
    crossing = [(name, f['site'], f['target']['external']) for name, fields in bound.items()
                for f in fields if not f['relative'] and (positions[name] + f['site']) % 4096 > 4092]
    require(crossing == [('render', 49088, '_chainplace')], 'Wrong cross-page field')
    # The final mirror function now runs directly into the six geometry objects.
    mirror = positions['render'] + RENDER.size - PARTS['cmpmir'][1]
    cursor = positions['render'] + RENDER.size
    for name, (size, _, _, _, address) in GEOMETRY.items():
        require(positions[name] == cursor and cursor - mirror == address - PARTS['cmpmir'][0],
                f'Geometry gap before {name}')
        cursor += size
    require(cursor - mirror == 9703, 'Geometry length')
    check_units(replace(trial, direct=GEOMETRY), rekit, stage, reference, controls, demo=True)
    renderer = check_renderer(rekit, stage / 'render.obj', original, controls, bound['render'])
    return dict(sha256=IMAGE, records=le['records'], sites=le['unique_sites'],
                prefix=le['header_offset'], renderer=renderer, geometry=cursor - mirror)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, required=True, help='Exact build including wat100a')
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    checks = args.rekit, args.reference, args.controls
    result = verify(args.stage, *checks)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Need separate stages')
        require(verify(args.repeat, *checks) == result, 'Renderer link changed')
        for unit in (*LIBRARY, *GEOMETRY, 'rndhost', 'returns', 'render'):
            filename = unit + '.obj'
            require((args.stage / filename).read_bytes() == (args.repeat / filename).read_bytes(),
                    f'{filename} changed')
        result['library'] = compare_archive(args.rekit, args.stage, args.repeat, 'render.lib')
    print(json.dumps(result, indent=2))
