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
from historical_vendor import inventory


CODE = tuple('''
    openflag rtdoopen rtclose rtfread rtfclose rttmp rtdocls rtfwrite
    nearmal rtmemst rtopen rtlseek rtread dosfree clthunk rtwrite
    asciiup stdwrap rtgetch segread dosint rtfmove dosacc rtflen
    asciilow errno alstream rtrecycl rtfseek strmbuf rawread rtfgetc
    pspsel rtflush cldesc rtfputc isatty doserrno iomode rtstack
    dosframe erraddr rttell conread dwrite dosunlnk dosio dossstat
'''.split())
# Single publics outside the grouped unit table.
WHOLE = {'alstream': ('allocate_stream_',), 'dosfree': ('free_',),
         'segread': ('segread_',), 'dossstat': ('dos_search_status_',),
         'rtfmove': ('_fmemmove_',)}
# These are verification inputs only. The link uses ordinary source objects.
WASM = {'dosframe': 'intxa386', 'dosio': 'io386'}
DOS_LAYOUT = {row['name']: row for row in inventory('clib105') if row['name'] in WASM.values()}
STORAGE = {'errvals': ('_dos_errno_values', 20, 0x34), 'dosdesc': ('_descriptor_defaults', 88, 0x48),
           'heapvars': ('_near_heap_head', 12, 0xa0)}
HEAP_FIELDS = {'_near_heap_head': 0, '_near_heap_rover': 4, '_largest_prior_free_block': 8}
DATA_SIGNATURE = 'd7a75c387055dd177e1ea644ce4f83eec0c020f5c6bbc7f29abd6a915ee6b830'
CRT = tuple('''
    stk386 crwd386 umaskval iob heapmod grownear nmemneed __stos memalloc cstrt386
    xmsg stinit minreal heapen sbrk386 amblksiz cmain386 inirt386 seg386 enterdb
    initfile ioexit errno cinit ___argc exit allocfp seterrno
'''.split())
IMAGES = {
    CLIB105: (11392, 185, 184, 1, 'e4490e811a50a2a75bbf1f1be98d00f0882d88a35e6ed336ca8b9ab40d3d5338'),
    LEGACY: (10832, 186, 185, 1, '1771eca7d5e458581ee9c4e44f045711c0ad5c2362c898f66484f277e8f726f9'),
}

# Post-link controls only. Select complete members by physical ordinal.
# Five providers come from the linked CRT. Compare the other members to source.
PROVIDERS = {LEGACY: (3, 56, 165, 293, 305), CLIB105: (19, 142, 431, 438, 448)}
SOURCE_MEMBERS = {
    'rtfread': (154, 110), 'rtfwrite': (159, 136), 'rtopen': (324, 453),
    'rawread': (328, 471), 'dwrite': (329, 472), 'rtread': (330, 473), 'rtwrite': (337, 480),
    'rtmemst': (11, 247), 'dosfree': (299, 429), 'nearmal': (304, 447),
    'dosframe': (4, 421), 'dosio': (30, 39), 'rtfmove': (246, 238), 'segread': (285, 427),
    'dossstat': (35, 32), 'dosacc': (339, 489),
}
CRT_NAMES = {
    '__set_errno_': 'set_errno_', '__set_errno_dos_': 'set_dos_errno_',
    '__ioalloc_': 'allocate_stream_buffer_', '__fill_buffer_': 'fill_buffer_',
    '__qread_': 'read_descriptor_raw_', '__qwrite_': 'write_stream_descriptor_',
    '__flush_': 'flush_stream_', '__IOMode_': 'get_io_mode_', '__SetIOMode_': 'set_io_mode_',
    '___umaskval': '_file_creation_mask', '__fmode': '_default_file_mode',
    '__STKOVERFLOW_': 'report_stack_overflow_',
    '__doserror_': 'dos_search_status_', '_dosret0_': 'dosret0_',
    '___nheapbeg': '_near_heap_head', '___MiniHeapRover': '_near_heap_rover',
    '___LargestSizeB4MiniHeapRover': '_largest_prior_free_block', '___nheap_clean': '_near_heap_clean',
    '__ExpandDGROUP_': 'expand_dgroup_', '__nmemneed_': 'request_more_heap_', '__STOSB': 'fill_byte_pattern_',
}


def check_interrupt_members(stage, rekit, image, inputs, library):
    """The source object contains two adjacent functions, each a separate CRT member."""
    old = library == LEGACY
    ordinals = (279, 277) if old else (420, 418)
    probe, = report(rekit, 'omf-candidates', image, stage / 'lib386/dos/clib3r.lib', '--all-code',
                    '--members', ','.join(map(str, ordinals)))['inputs']
    require(probe['counts']['compared'] == 2 and not probe['skipped'] and
            len(probe['matches']) == (2 if old else 0), 'Changed DOS interrupt wrapper controls')
    if not old:
        return
    source, = inputs['dosint']['matches']
    compiled, = [p for p in source['placements'] if p['wlink']['supported']]
    by_id = {row['member']['ordinal']: row for row in probe['matches']}
    fields = []
    for ordinal, name, offset, size in zip(ordinals, ('int386x_', 'int386_'), (0, 25), (25, 27)):
        member = by_id[ordinal]
        pos, = member['placements']
        require(member['segment'] == dict(source['segment'], size=size) and
                member['publics'] == [dict(name=name, offset=0, segment=1, local=False)] and
                pos['address'] == compiled['address'] + offset, 'Changed interrupt wrapper layout')
        for item in pos['bindings']:
            require(item['frame'] == 'target' and item['relative'], 'Wrong interrupt call frame')
            target = item['target']
            if target['external'] == '__int386x_':
                target = dict(target, external='dispatch_interrupt_registers_')
            fields.append(dict(item, site=offset + item['site'], target=target,
                               frame=dict(group=2, name='FLAT')))
    require(len(fields) == 3 and fields == compiled['bindings'], 'Wrong interrupt calls')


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

    check_interrupt_members(stage, rekit, image, inputs, library)
    column = 0 if library == LEGACY else 1
    members = {pair[column]: unit for unit, pair in SOURCE_MEMBERS.items()}
    probe, = report(rekit, 'omf-candidates', image, clib, '--all-code',
                    '--members', ','.join(map(str, sorted(members))))['inputs']
    require(probe['sha256'] == library and set(probe['selected_members']) == members.keys()
            and probe['counts']['compared'] == len(members) and not probe['skipped'],
            'Incomplete stream library comparison')
    size = sites = 0
    for member in probe['matches']:
        unit = members[member['member']['ordinal']]
        source, = inputs[unit]['matches']
        public = [dict(p, name=CRT_NAMES.get(p['name'], p['name'])) for p in member['publics']]
        if unit in ('nearmal', 'dosfree'):
            names = ['_nmalloc_', 'malloc_'] if unit == 'nearmal' else ['_nfree_', 'free_']
            require(public == [dict(segment=1, name=n, offset=0, local=False) for n in names],
                    'Changed near-heap aliases')
            public = [dict(public[0], name='near_allocate_' if unit == 'nearmal' else 'free_')]
        source_publics = source['publics']
        if unit == 'dosacc':
            # The archive offers an alias. Our second public exposes the translation step.
            require(public == [dict(segment=1, name=n, offset=0, local=False)
                               for n in ('access_', '_access_')], 'Changed access aliases')
            require(source_publics[1:] == [dict(segment=1, name='access_translate_', offset=29, local=False)],
                    'Changed access translation entry')
            public, source_publics = public[:1], source_publics[:1]
        segment = source['segment']
        if unit == 'dossstat':
            require(segment['attributes'] == 0x29, 'Unexpected DOS error source alignment')
            segment = dict(segment, attributes=0x49)
        if unit == 'rtmemst':
            # Both archives use paragraph alignment for the assembly provider.
            require(segment['attributes'] == 0x29, 'Unexpected memset source alignment')
            segment = dict(segment, attributes=0x69)
        require(public == source_publics and member['segment'] == segment
                and source['literal_bytes'] == member['literal_bytes'], f'Different {unit} layout')
        pos, = member['placements']
        compiled, = [p for p in source['placements'] if p['wlink']['supported']]
        bindings = []
        for item in pos['bindings']:
            target = item['target']
            if 'external' in target:
                name = target['external']
                target = dict(target, external=CRT_NAMES.get(name, name))
            if unit in ('dosframe', 'dossstat', 'dosacc'):
                require(item['frame'] == 'target', 'Changed DOS member frame')
                item = dict(item, frame=dict(group=1 if unit == 'dosframe' else 2, name='FLAT'))
            bindings.append(dict(item, target=target))
        require(pos['address'] == compiled['address'] and bindings == compiled['bindings'],
                f'Different {unit} library fixups')
        size += source['segment']['size']
        sites += len(bindings)
    expected = ({'rtmemst', 'dosframe', 'dosio', 'rtfmove', 'dosacc', 'dossstat', 'segread'}
                if library == CLIB105 else set(SOURCE_MEMBERS))
    require({members[m['member']['ordinal']] for m in probe['matches']} == expected
            and len(probe['matches']) == len(expected)
            and (size, sites) == ((1279, 6) if library == CLIB105 else (4030, 66)),
            'Changed runtime comparison scope')


def check_aliases(stage, rekit, image, options, library, link):
    # Some ALIAS consumers live in the library, not our C translation units.
    proof = report(rekit, 'omf-candidates', image, stage / 'lib386/dos/clib3r.lib',
                   '--all-code', '--min-literal-bytes', '1', '--require-all-members',
                   '--members', ','.join(map(str, PROVIDERS[library])), *options)
    archive = proof['wlink_map']
    require(archive['supported_placements'] == len(PROVIDERS[library]) and
            not archive['unsupported_inputs'] and not archive['diagnostics'], 'Missing heap providers')
    modules = {row['alias']: row['target']['module'].split('(')[-1].rstrip(')')
               for row in link['aliases'] if '.lib(' in row['target']['module'].lower()}
    require(modules == {'report_stack_overflow_': 'stk386', '_stack_bottom': 'crwd386',
                        '_file_creation_mask': 'umaskval', '_default_file_mode': 'iob',
                        '_near_heap_clean': 'heapmod', 'expand_dgroup_': 'grownear',
                        'request_more_heap_': 'nmemneed', 'fill_byte_pattern_': '__stos'},
            'Wrong archive alias providers')
    required = {row['alias'] for row in link['aliases']}
    verified = {row['alias'] for view in (link, archive) for row in view['aliases'] if row['verified']}
    require(verified == required, 'Unverified WLINK aliases')
    aliases = {row['alias']: (row['target']['symbol'], row['target']['object'])
               for row in link['aliases']}
    require(aliases == {
        'report_stack_overflow_': ('__STKOVERFLOW_', 1), '_stack_bottom': ('__STACKLOW', 2),
        'dispatch_interrupt_registers_': ('__int386x_', 1),
        '_file_creation_mask': ('___umaskval', 2), '_default_file_mode': ('__fmode', 2),
        'malloc_': ('near_allocate_', 1), '_nmalloc_': ('near_allocate_', 1), '_nfree_': ('free_', 1),
        '___nheapbeg': ('_near_heap_head', 2), '___MiniHeapRover': ('_near_heap_rover', 2),
        '_near_heap_clean': ('___nheap_clean', 2), 'expand_dgroup_': ('__ExpandDGROUP_', 1),
        'request_more_heap_': ('__nmemneed_', 1), 'fill_byte_pattern_': ('__STOSB', 1),
    }, 'Wrong runtime providers')


def layout(unit):
    if unit in WASM:
        row = DOS_LAYOUT[WASM[unit]]
        return row['address'], row['size'], {name: offset for _, offset, name in row['publics']}
    names = WHOLE[unit] if unit in WHOLE else GROUPS[unit][1]
    start = LEAVES[names[0]][0]
    size, entries = 0, {}
    for name in names:
        raw, length = LEAVES[name]
        require(raw == start + size, f'Noncontiguous stream object {unit}')
        entries[name] = size
        size += length
    return start - 0x25600, size, entries


def candidates(stage, rekit, image, demo, library):
    # The tiny close thunk has many placements, some intersecting unrelated
    # functions. Keep it out of the independent witnesses for zeroed DATA.
    units = [u for u in CODE if u != 'clthunk']
    options = []
    if not demo:
        units.append('iohost')
        options = ['--wlink-map', stage / 'streams.map', '--wlink-aliases', stage / 'streams.rsp',
                   '--require-clean-map']
    proof = report(rekit, 'omf-candidates', image, *(stage / (u + '.obj') for u in units),
                   '--peer-data', '--min-literal-bytes', '1', *options,
                   *(arg for u in STORAGE for arg in ('--with-data', '2', stage / (u + '.obj'))))
    inputs = dict(zip([*units, *STORAGE], proof['inputs'], strict=True))
    anchors = inputs['heapvars']['matches'][0]['peer_data']['evidence']
    require({units[a['input'] - 1] for a in anchors} == {'nearmal', 'dosfree'} and
            Counter(a['public'] for a in anchors) == {
                '_near_heap_head': 4, '_near_heap_rover': 3, '_largest_prior_free_block': 6},
            'Insufficient evidence for heap DATA')
    window = ['--target-range', '0x52100', '0x100'] if demo else options
    group = report(rekit, 'omf-candidates', image, stage / 'clthunk.obj', '--min-literal-bytes', '1', *window)
    inputs['clthunk'], = group['inputs']
    if not demo:
        link = proof['wlink_map']
        require(not link['unsupported_inputs'] and not link['diagnostics'] and
                (link['supported_placements'], link['public_names'], link['referenced_names']) ==
                (51, 81, 73), 'Incomplete stream map')
        require(group['wlink_map']['supported_placements'] == 1, 'Incorrect descriptor close thunk')
        check_aliases(stage, rekit, image, options, library, link)
    return inputs


def placement(obj, unit, size, entries, demo, address):
    match, = obj['matches']
    require(not obj['skipped'] and match['segment']['size'] == size and
            [(p['name'], p['offset'], p['local']) for p in match['publics']
             if p['segment'] == match['segment']['segment']] ==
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
    inputs = candidates(stage, rekit, image, demo, library)
    entries, data, positions = {}, {}, []
    cursor = 0x10010
    previous_end = code = 0
    for unit in CODE:
        start, size, names = layout(unit)
        require(start >= previous_end, f'Overlapping or out-of-order demo unit {unit}')
        previous_end = start + size
        code += size
        # WLINK aligns these two WASM segments to a word. Padding is not source.
        if not demo and unit in ('dosframe', 'dosio'):
            cursor += cursor % 2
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
        names = HEAP_FIELDS if unit == 'heapvars' else {name: 0}
        for field, offset in names.items():
            data[field] = DATA_OFFSETS[field] if demo else base + offset
        pos = placement(inputs[unit], unit, size, names, demo,
                        (0x80000 if demo else 0x20000) + data[name])
        if unit == 'dosdesc':
            pointer, = pos['bindings']
            require(pointer['site'] == 84 and not pointer['relative'] and pointer['object'] == 2 and
                    pointer['target']['external'] == name and pointer['addend'] == 4 and
                    pointer['offset'] == data[name] + 4, 'Wrong descriptor table pointer')
        else:
            require(not pos['bindings'], f'Unexpected {unit} fixups')

    # Calls from the stream layer and the runtime share this single public.
    destinations = dict(entries, malloc_=entries['near_allocate_'],
                        dispatch_interrupt_registers_=entries['__int386x_'])
    uses, fields = Counter(), defaultdict(list)
    code_sites = 0
    for pos in positions:
        if pos['address'] == entries['__int386x_']:
            # Both LE pointers land at the start of the 256 three-byte vector slots.
            base = pos['address'] - 0x10000
            require([item['site'] for item in pos['bindings']] == [62, 181] and all(
                not item['relative'] and item['frame'] == dict(group=1, name='FLAT') and
                item['object'] == 1 and item['target']['segment'] == 1 and
                item['addend'] == 222 and item['offset'] == base + 222
                for item in pos['bindings']), 'Wrong interrupt vector table')
            code_sites += len(pos['bindings'])
            continue
        for field in pos['bindings']:
            name = field['target']['external']
            if field['relative']:
                address = 0x10000 + field['offset']
                require(field['object'] == 1 and not field['addend'] and
                        address == destinations.get(name, address) and
                        (not demo or address == FUNCTION_ADDRESSES[name]), f'Wrong call to {name}')
                uses[name] += 1
            else:
                base = field['inferred_base']
                require(field['object'] == 2 and base == data.setdefault(name, base) and
                        (not demo or base == DATA_OFFSETS[name]), f'Wrong data base for {name}')
                fields[name].append(field['addend'])
    imports = {name: count for name, count in uses.items() if name not in destinations}
    require(imports == {'__MemAllocator': 1, '__MemFree': 1, 'expand_dgroup_': 1, 'request_more_heap_': 1,
                        'fill_byte_pattern_': 1, 'report_stack_overflow_': 1}, 'Wrong CRT imports')
    require((uses['free_'], uses['malloc_'], uses['memset_']) == (2, 3, 1)
            and fields['_near_heap_clean'] == [0, 0], 'Wrong heap calls or clean flags')
    require(fields['_static_streams'] == [0, 520] and fields['_dos_errno_values'] == [-3] and
            fields['_descriptor_defaults'] == [0, 84, 84, 84, 84], 'Changed table access')
    require(uses['dispatch_interrupt_registers_'] == uses['segread_'] == uses['int386x_'] ==
            uses['dos_search_status_'] == 1, 'Changed DOS interrupt or I/O calls')
    require(uses['sopen_'] == 2 and fields['_file_creation_mask'] == [0] and
            fields['_default_file_mode'] == [0, 0, 0], 'Wrong shared open path')
    if not demo:
        check_runtime_io(stage, rekit, image, inputs, data, library)
    result = dict(code=code, publics=len(entries), calls=sum(uses.values()),
                  absolute=sum(map(len, fields.values())) + code_sites, code_sites=code_sites)
    require(result == dict(code=7168, publics=76, calls=129, absolute=54, code_sites=2),
            'Changed stream coverage')
    return result


def verify(stage, rekit, reference=None, controls=None):
    data_scopes(stage, rekit, controls, STORAGE, DATA_SIGNATURE)
    if controls:
        for unit in CODE:
            if unit in WASM:
                continue  # The flat build uses the same includes with mixed C ownership.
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
