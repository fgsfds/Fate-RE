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
    rtopen rtlseek rtread clthunk rtwrite asciiup stdwrap rtgetch rtflen
    asciilow errno alstream rtrecycl rtfseek strmbuf rawread
    rtfgetc pspsel rtflush cldesc rtfputc isatty doserrno iomode
    rtstack erraddr rttell conread dwrite dosunlnk
'''.split())
# alstream is a single public outside the grouped unit table.
WHOLE = {'alstream': ('allocate_stream_',)}
STORAGE = {'errvals': ('_dos_errno_values', 20, 0x34), 'dosdesc': ('_descriptor_defaults', 88, 0x48)}
DATA_SIGNATURE = 'b8bdd46b437655f587424a1fd5557cd492ffbbc8d9aebd33fa1f06576510ac86'
CRT = tuple('''
    stk386 crwd386 umaskval iob nfree nmalloc set386 cstrt386 xmsg stinit memalloc heapmod grownear
    nmemneed __stos cmain386 inirt386 seg386 enterdb initfile ioexit minreal heapen sbrk386 amblksiz
    cinit ___argc exit allocfp errno seterrno
'''.split())
IMAGES = {
    CLIB105: (11392, 185, 184, 1, '0f24cf1e9a56978b635563901ff63bb113a72088ce20f14930c53b88f4d3f3e6'),
    LEGACY: (10832, 183, 183, 0, '4e84222f2ec2e08cf3efc1747efb91ab30f80de49bec4c8879aea7d20a2f2fc5'),
}

# Post-link controls only. The seven objects are always built from source.
IO_UNITS = ('rtfread', 'rtfwrite', 'rtopen', 'rawread', 'dwrite', 'rtread', 'rtwrite')
IO_MEMBERS = {
    LEGACY: (154, 159, 324, 328, 329, 330, 337),
    CLIB105: (110, 136, 453, 471, 472, 473, 480),
}
CRT_NAMES = {
    '__set_errno_': 'set_errno_', '__set_errno_dos_': 'set_dos_errno_',
    '__ioalloc_': 'allocate_stream_buffer_', '__fill_buffer_': 'fill_buffer_',
    '__qread_': 'read_descriptor_raw_', '__qwrite_': 'write_stream_descriptor_',
    '__flush_': 'flush_stream_', '__IOMode_': 'get_io_mode_', '__SetIOMode_': 'set_io_mode_',
    '___umaskval': '_file_creation_mask', '__fmode': '_default_file_mode',
    '__STKOVERFLOW_': 'report_stack_overflow_',
}


def check_runtime_io(stage, rekit, image, inputs, data, library):
    clib = stage / 'lib386/dos/clib3r.lib'
    # Use the resolved address as a search window. A four-byte zero mask
    # has too many candidates without the consumer and map evidence.
    mask, streams = (334, 167) if library == LEGACY else (477, 144)
    for ordinal, name, size in ((mask, '___umaskval', 4), (streams, '__fmode', 529)):
        base = data[CRT_NAMES[name]]
        result = report(rekit, 'omf-candidates', image, clib, '--data', '--object', '2',
                        '--members', str(ordinal), '--min-literal-bytes', '1',
                        '--wlink-map', stage / 'streams.map', '--require-clean-map',
                        '--target-range', str(base), '4')
        part, = result['inputs'][0]['matches']
        pos, = [p for p in part['placements'] if p['wlink']['supported']]
        field, = [p for p in part['publics'] if p['name'] == name and not p['local']]
        require(part['segment']['size'] == size and part['segment']['segment'] == field['segment']
                and pos['offset'] + field['offset'] == base, f'Wrong provider for {name}')

    ordinals = IO_MEMBERS[library]
    probe, = report(rekit, 'omf-candidates', image, clib, '--all-code',
                    '--members', ','.join(map(str, ordinals)))['inputs']
    require(probe['sha256'] == library and tuple(probe['selected_members']) == ordinals
            and probe['counts']['compared'] == len(IO_UNITS) and not probe['skipped'],
            'Incomplete stream library comparison')
    if library == CLIB105:
        require(not probe['matches'], 'Unexpected Watcom 10.5 I/O match')
        return
    require(tuple(m['member']['ordinal'] for m in probe['matches']) == ordinals,
            'Missing Watcom 10.0a I/O member')
    size = sites = 0
    for unit, member in zip(IO_UNITS, probe['matches'], strict=True):
        source, = inputs[unit]['matches']
        public = [dict(p, name=CRT_NAMES.get(p['name'], p['name'])) for p in member['publics']]
        require(public == source['publics'] and member['segment'] == source['segment']
                and source['literal_bytes'] == member['literal_bytes'], f'Different {unit} layout')
        pos, = member['placements']
        compiled, = [p for p in source['placements'] if p['wlink']['supported']]
        bindings = []
        for item in pos['bindings']:
            target = item['target']
            name = target['external']
            bindings.append(dict(item, target=dict(target, external=CRT_NAMES.get(name, name))))
        require(pos['address'] == compiled['address'] and bindings == compiled['bindings'],
                f'Different {unit} library fixups')
        size += source['segment']['size']
        sites += len(bindings)
    require((size, sites) == (2430, 41), 'Changed runtime comparison scope')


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
        options = ['--wlink-map', stage / 'streams.map', '--wlink-aliases', stage / 'streams.rsp',
                   '--require-clean-map']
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
                (41, 65, 59), 'Incomplete stream map')
        aliases = [(row['alias'], row['target']['symbol'], row['target']['object'],
                    row['target']['module'].split('(')[-1].rstrip(')'), row['verified'])
                   for row in link['aliases']]
        require(aliases == [('report_stack_overflow_', '__STKOVERFLOW_', 1, 'stk386', True),
                            ('_stack_bottom', '__STACKLOW', 2, 'crwd386', True),
                            ('_file_creation_mask', '___umaskval', 2, 'umaskval', True),
                            ('_default_file_mode', '__fmode', 2, 'iob', True)], 'Wrong runtime providers')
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


def check_image(stage, rekit, image, *, library=None, demo=False):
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
    require(imports == {'free_': 2, 'malloc_': 3, 'memset_': 1,
                        'report_stack_overflow_': 1}, 'Wrong CRT imports')
    require(fields['_static_streams'] == [0, 520] and fields['_dos_errno_values'] == [-3] and
            fields['_descriptor_defaults'] == [0, 84, 84, 84, 84], 'Changed table access')
    require(uses['sopen_'] == 2 and fields['_file_creation_mask'] == [0] and
            fields['_default_file_mode'] == [0, 0, 0], 'Wrong shared open path')
    if not demo:
        check_runtime_io(stage, rekit, image, inputs, data, library)
    result = dict(code=cursor - 0x10010, publics=len(entries), calls=sum(uses.values()),
                  absolute=sum(map(len, fields.values())))
    require(result == dict(code=5516, publics=62, calls=118, absolute=37), 'Changed stream coverage')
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
    header, records, unique, split, digest = IMAGES[library]
    members = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)',
                         (stage / 'streams.map').read_text('ascii'), re.I | re.M)
    require(tuple(members) == CRT, 'Unexpected stream runtime members')
    image = stage / 'streams.exe'
    le = report(rekit, 'le-summary', image)
    require(le['sha256'] == digest and not le['issues'] and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 4, records, unique, split),
            'Changed stream image')
    result = dict(sha256=digest, records=records, unique_sites=unique, cross_page_sites=split,
                  trial=check_image(stage, rekit, image, library=library))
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
