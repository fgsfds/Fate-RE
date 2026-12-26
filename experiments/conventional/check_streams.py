"""Check native stream objects, calls and table addresses after the DOS link."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from check_library import CLIB105, LEGACY
from check_storage import data_scopes
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, parsed_leaf_object
from verify_c_suite import GROUPS


CODE = tuple('''
    openflag rtdoopen rtclose rtfread rtfclose rttmp rtdocls rtfwrite
    rtlseek clthunk asciiup stdwrap rtgetch rtflen
    asciilow errno alstream rtrecycl rtfseek strmbuf rawread
    rtfgetc pspsel rtflush cldesc rtfputc isatty doserrno iomode
    erraddr rttell conread dwrite dosunlnk
'''.split())
# The exact build also reuses small sections of these two objects elsewhere.
# Only the complete original routines are counted here.
WHOLE = {'alstream': ('allocate_stream_',), 'dwrite': ('write_stream_descriptor_',)}
STORAGE = {'errvals': ('_dos_errno_values', 20, 0x38), 'dosdesc': ('_descriptor_defaults', 88, 0x4c)}
DATA_SIGNATURE = 'b8bdd46b437655f587424a1fd5557cd492ffbbc8d9aebd33fa1f06576510ac86'
CRT = tuple('''
    open nfree write nmalloc set386 cstrt386 seterrno dosret umaskval iomode iob memalloc
    heapmod stack386 stk386 grownear nmemneed __stos cmain386 inirt386 seg386 crwd386 errno stinit xmsg minreal
    heapen sbrk386 amblksiz cinit ___argc exit initfile ioexit enterdb allocfp
'''.split())
IMAGES = {
    CLIB105: (11392, 192, 0, '6be5a2ac1e5d341900cc7c0742c86e8f5beba8b8c805889fea3b0a26eec753fe'),
    LEGACY: (10832, 192, 1, 'ee56b9b54db7bc3e4b0b40e59e93e4643a03bde2ae037051795cbb901a8952f5'),
}


def layout(unit):
    names = WHOLE[unit] if unit in WHOLE else GROUPS[unit][1]
    start = LEAVES[names[0]][0]
    size, entries = 0, {}
    for name in names:
        raw, length = LEAVES[name]
        require(raw == start + size, f'Noncontiguous stream object {unit}')
        entries[name] = size
        size += length
    return start - 0x25600, size, entries


def candidates(stage, rekit, image, demo):
    units = list(CODE)
    options = []
    if demo:
        # A near jump alone exceeds the whole-image candidate limit. Identify
        # the descriptor close thunk by its destination within its code page.
        units.remove('clthunk')
    else:
        units.append('iohost')
        options = ['--wlink-map', stage / 'streams.map', '--require-clean-map']
    proof = report(rekit, 'omf-candidates', image, *(stage / (u + '.obj') for u in units),
                   '--all-code', '--min-literal-bytes', '1', *options,
                   *(arg for u in STORAGE for arg in ('--with-data', '2', stage / (u + '.obj'))))
    inputs = dict(zip([*units, *STORAGE], proof['inputs'], strict=True))
    if demo:
        group = report(rekit, 'omf-candidates', image, stage / 'clthunk.obj', '--min-literal-bytes', '1',
                       '--target-range', '0x52100', '0x100')
        inputs['clthunk'], = group['inputs']
    else:
        link = proof['wlink_map']
        require(not link['unsupported_inputs'] and not link['diagnostics'] and
                (link['supported_placements'], link['public_names'], link['referenced_names']) ==
                (37, 59, 55), 'Incomplete stream map')
    return inputs


def placement(obj, unit, size, entries, demo, address):
    match, = obj['matches']
    require(not obj['skipped'] and match['segment']['size'] == size and
            [(p['name'], p['offset'], p['local']) for p in match['publics']] ==
            [(name, offset, False) for name, offset in entries.items()], f'Unexpected {unit} layout')
    if demo and unit == 'clthunk':
        pos, = [p for p in match['placements'] if len(p['bindings']) == 1 and
                p['bindings'][0]['inferred_base'] == FUNCTION_ADDRESSES['close_descriptor_'] - 0x10000]
    elif demo:
        pos, = [p for p in match['placements'] if p['address'] == address]
    else:
        pos, = [p for p in match['placements'] if p['wlink']['supported']]
    require(pos['address'] == address, f'Wrong location for {unit}')
    return pos


def check_image(stage, rekit, image, *, demo=False):
    inputs = candidates(stage, rekit, image, demo)
    entries, data, positions = {}, {}, []
    cursor = 0x10010
    for unit in CODE:
        start, size, names = layout(unit)
        pos = placement(inputs[unit], unit, size, names, demo, start if demo else cursor)
        for name, offset in names.items():
            require(name not in entries, f'Repeated public {name}')
            entries[name] = pos['address'] + offset
        positions.append(pos)
        cursor += size
    if not demo:
        host = placement(inputs['iohost'], 'iohost', 3, {'main_': 0}, False, cursor)
        require(not host['bindings'], 'Unexpected calls from main')
    for unit, (name, size, base) in STORAGE.items():
        data[name] = DATA_OFFSETS[name] if demo else base
        pos = placement(inputs[unit], unit, size, {name: 0}, demo,
                        (0x80000 if demo else 0x20000) + data[name])
        if unit == 'dosdesc':
            pointer, = pos['bindings']
            require(pointer['site'] == 84 and not pointer['relative'] and pointer['object'] == 2 and
                    pointer['target']['external'] == name and pointer['addend'] == 4 and
                    pointer['offset'] == data[name] + 4, 'Wrong descriptor table pointer')
        else:
            require(not pos['bindings'], 'Unexpected errno fixups')

    uses, fields = Counter(), defaultdict(list)
    for pos in positions:
        for field in pos['bindings']:
            name = field['target']['external']
            if field['relative']:
                address = 0x10000 + field['offset']
                require(field['object'] == 1 and not field['addend'] and
                        address == entries.get(name, address) and
                        (not demo or address == FUNCTION_ADDRESSES[name]), f'Wrong call to {name}')
                uses[name] += 1
            else:
                base = field['inferred_base']
                require(field['object'] == 2 and base == data.setdefault(name, base) and
                        (not demo or base == DATA_OFFSETS[name]), f'Wrong data base for {name}')
                fields[name].append(field['addend'])
    imports = {name: count for name, count in uses.items() if name not in entries}
    require(imports == {'sopen_': 1, 'free_': 2, 'malloc_': 3, 'memset_': 1, 'write_': 1}, 'Wrong CRT imports')
    require(fields['_static_streams'] == [0, 520] and fields['_dos_errno_values'] == [-3] and
            fields['_descriptor_defaults'] == [0, 84, 84, 84, 84], 'Changed table access')
    result = dict(code=cursor - 0x10010, publics=len(entries), calls=sum(uses.values()),
                  absolute=sum(map(len, fields.values())))
    require(result == dict(code=4177, publics=56, calls=96, absolute=34), 'Changed stream coverage')
    return result


def verify(stage, rekit, reference=None, controls=None):
    data_scopes(stage, rekit, controls, STORAGE, DATA_SIGNATURE)
    if controls:
        for unit in CODE:
            name = unit + '.obj'
            require(parsed_leaf_object((stage / name).read_bytes()) ==
                    parsed_leaf_object((controls / name).read_bytes()), f'{name} differs from exact build')
    library = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(library in IMAGES, 'Unknown stream runtime')
    header, records, cross, digest = IMAGES[library]
    members = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)',
                         (stage / 'streams.map').read_text('ascii'), re.I | re.M)
    require(tuple(members) == CRT, 'Unexpected stream runtime members')
    image = stage / 'streams.exe'
    le = report(rekit, 'le-summary', image)
    require(le['sha256'] == digest and not le['issues'] and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 4, records, records - cross, cross),
            'Changed stream image')
    if cross:
        # WLINK 10.0 emits one record per page for the same four-byte field.
        pair = [r for r in report(rekit, 'relocs', image) if r['site'] == 0x11ffe]
        require([(r['page'], r['page_offset']) for r in pair] == [(1, 4094), (2, -2)]
                and all(r['object'] == 1 and r['width'] == 4 and r['kind'] == 'LE:7'
                        and r['target'] == {'object': 2, 'offset': 0x354} for r in pair),
                'Changed page-spanning stream fixup')
    result = dict(sha256=digest, records=records, trial=check_image(stage, rekit, image))
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_image(stage, rekit, reference, demo=True)
        require(result['demo'] == result['trial'], 'Changed stream contributions')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path)
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require(other == {k: v for k, v in result.items() if k != 'demo'}, 'Changed stream trial')
        for unit in (*CODE, *STORAGE, 'iohost'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(),
                    f'Changed object {name}')
    print(json.dumps(result, indent=2))
