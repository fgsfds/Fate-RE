"""Verify the cache, network and DPMI archive without running its link-only host."""
import argparse
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import re

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


# CODE size, CODE publics, absolute fields, relative fields, demo address.
UNITS = {
    'rtprint': (34, 1, 1, 1, 0x40bb4),
    'exitcb': (55, 1, 3, 0, 0x40bd6),
    'exitreg': (60, 1, 5, 0, 0x40c0d),
    'cacheunt': (2273, 11, 140, 40, 0x40c49),
    'initnet': (1972, 5, 159, 18, 0x4152a),
    'serstop': (123, 1, 6, 4, 0x41cde),
    'netsend': (629, 1, 57, 4, 0x41d59),
    'comsend': (129, 1, 9, 0, 0x41fce),
    'startcom': (268, 1, 17, 0, 0x4204f),
    'comhandl': (446, 1, 29, 1, 0x4215b),
    'netinitc': (4727, 11, 246, 32, 0x42319),
    'joinnet': (236, 1, 10, 1, 0x43590),
    'netready': (126, 1, 7, 2, 0x4367c),
    'outqueue': (58, 1, 3, 1, 0x436fa),
    'ipxsock': (214, 1, 17, 0, 0x43734),
    'dpmirm': (239, 1, 0, 3, 0x4380a),
    'dpmifar': (292, 1, 0, 3, 0x438f9),
}
DIRECT = {'engheap': (10, 2, 0, 2, 0x4478c)}
CRT = ('disable', 'enable', 'exit', 'open', 'read', 'close', 'lseek', 'min', 'filelen',
       'memcpy', 'inp', 'cstrt386', 'int386', 'set386', 'intx386', 'segread', 'nmalloc',
       'nfree', 'isatt', 'seterrno', 'dosret', 'umaskval', 'iomode', 'iob', '_clse',
       'cmain386', 'inirt386', 'seg386', 'crwd386', '__stos', 'intxa386', 'memalloc',
       'grownear', 'nmemneed', 'heapmod', 'errno', 'stinit', 'stack386', 'cinit', '___argc',
       'minreal', 'heapen', 'sbrk386', 'amblksiz', 'initfile', 'ioexit', 'xmsg', 'allocfp',
       'fclose', 'enterdb', 'gtpid', 'flush', 'ftell', 'remove', 'qwrit', 'tell', 'unlnk')
ALIASES = {
    '_omessconnectindex_backing': '_fileoffs', 'printf_': 'print_runtime_message_',
    'send_packet_': 'sendpacket_', 'send_ready_packet_': 'sendpacket_',
    'simulate_network_interrupt_': 'simulateint_', 'disable_interrupts_': '_disable_',
    'enable_interrupts_': '_enable_', '_ipx_send_event': '_ecbget',
    '_network_id_byte': '_mypriority', '_transport': '_multioption',
    '_serial_uses_uart': '_hangup', '_ready_player_count': '_numplayers',
}
IMAGES = {
    LEGACY: (10832, 872, 88, 'a1e9314ac4cdfd1b0a6ba4393ec446bda1ea492a815d601c4444e246217233c0'),
    CLIB105: (11392, 873, 82, '91d3abc196c08a6c2a08138734f0b68c02a5f13dabffc9da579189aa45006f6a'),
}
SIGNATURE = '0f37851f152efbc68c1c10baa93e48acdba1914056145a88f60346a5da9d98ec'


def check_heap(info, demo, *, linked_rejections):
    # Two five-byte jumps have only two literal bytes. Require the complete
    # scan, including all other possible locations, before narrowing.
    rejected = 4 if demo else linked_rejections
    require(info['peer_code']['narrowed'] == int(bool(rejected)), 'Unexpected peer selection')
    if not rejected:
        return
    heap, = (row for row in info['inputs'] if Path(row['path']).name.lower() == 'engheap.obj')
    match, = heap['matches']
    evidence = match['peer_code']
    require(len(evidence['rejected']) == rejected, 'Changed heap candidates')
    seen = Counter((e['input'], e['member'], e['public'], e['public_offset'])
                   for e in evidence['evidence'])
    require(seen == {(1, 4, 'engine_malloc_', 0): 2, (1, 4, 'engine_free_', 5): 2},
            'Heap wrapper needs both independent cache call pairs')


def shared_returns(rekit, library):
    layout = report(rekit, 'omf-layout', library, '--member', '11', '--x86-32-returns')
    scan = layout['shared_return_candidates']
    rows = scan['jumps']
    require(not scan['omitted'] and all(r['owner'] == 'netinitconnection_' and r['width'] == 4
                                        for r in rows), 'Network exit width or owner changed')
    actual = Counter((r['caller'], r['owner_offset'], r['mnemonic']) for r in rows)
    expected = {('getpacket_', 368, 'jmp'): 1}
    expected.update({('processreservedmessage_', 365, op): n
                     for op, n in dict(je=1, jge=1, jl=3, jmp=6, jne=3).items()})
    require(actual == expected, 'Changed packet exits')
    return len(rows)


def check_history_map(text, fileoffs):
    def symbol(name):
        offset, = re.findall(r'^0002:([0-9a-f]+)[+* ]\s+' + name + r'\s*$', text, re.I | re.M)
        return int(offset, 16)

    # The first two shorts of the broadcast slot occupy the file pointer.
    # Confirm that the rest is a single reservation in the adjacent object.
    require(symbol('_fileoffs') == fileoffs and symbol('_connection_history') == fileoffs + 4,
            'Missing shared history prefix')
    block, = re.findall(r'^C:\\netstate\.c[ \t]+_TEXT.*\n((?:[ \t]+.*\n)+)', text, re.M | re.I)
    (start, size), = re.findall(r'^\s+_BSS\s+BSS\s+0002:([0-9a-f]+)\s+!\s+([0-9a-f]+)',
                             block, re.I | re.M)
    require((int(start, 16), int(size, 16)) == (fileoffs + 4, 4 + 16 * 8),
            'Changed connection history reservation')


def check_cache_storage(rekit, stage, image, fileoffs):
    cache = report(rekit, 'omf-candidates', image, stage / 'cacheunt.obj', '--companions')
    unit, = cache['inputs'][0]['matches']
    pos, = unit['placements']
    parts = {part['segment']['name']: part for part in pos['companions']}
    require({k: (p['object'], p['segment']['size'], p['status']) for k, p in parts.items()}
            == {'_DATA': (2, 281, 'bytes_equal'), '_BSS': (2, 49424, 'virtual_reservation'),
                'CONST': (2, 387, 'bytes_equal')}, 'Cache DATA, BSS or CONST changed')
    require(parts['_BSS']['offset'] + 49424 == fileoffs + 4, 'Unexpected end of cache BSS')


def check_storage(rekit, stage, image, fileoffs, demo, controls, name='netlink'):
    check_cache_storage(rekit, stage, image, fileoffs)
    if demo:
        return
    link_map = stage / (name + '.map')
    check_history_map(link_map.read_text('ascii'), fileoffs)
    data = report(rekit, 'omf-candidates', image, stage / 'netstate.obj', '--data', '--object', '2',
                  '--wlink-map', link_map, '--require-clean-map', '--require-all-members')
    require(data['wlink_map']['supported_placements'] == 1, 'Network defaults missing')
    if controls:
        pair = report(rekit, 'omf-layouts', stage / 'netstate.obj', controls / 'netdefs.obj',
                      '--segment', '_DATA')['inputs']
        left, right = (p['modules'][0]['scope'] for p in pair)
        require(left == right and left['layout']['size'] == 10, 'Changed network defaults')


def inspect_fields(positions, fields, extra=None):
    units = {**UNITS, **DIRECT, **(extra or {})}
    internal = {}
    refs = {}
    for unit, rows in fields.items():
        if unit not in units:
            continue
        for row in rows:
            if row['object'] == 2:
                name = row['target'].get('external')
                if name in ('_fileoffs', '_omessconnectindex_backing'):
                    refs.setdefault(name, []).append(row['offset'])
                continue
            require(row['object'] == 1, 'Unknown LE object')
            for name, desc in units.items():
                local = 0x10000 + row['offset'] - positions[name]
                if 0 <= local < desc[0]:
                    key = (unit, row['site'], row['relative'])
                    require(key not in internal, 'Duplicate CODE field')
                    internal[key] = (name, local)
                    break
    pointer, = set(refs['_fileoffs'])
    require(refs['_omessconnectindex_backing'] == [pointer + 8] * 4,
            'The first peer must follow the eight-byte broadcast slot')
    return internal, pointer


def verify(stage, rekit, reference, controls=None):
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, count, host_size, digest = IMAGES[key]
    trial = Archive('netlink', UNITS, CRT, {'nethost.obj': (host_size, 0x12e83)},
                    (19, 45, 156), direct=DIRECT, aliases=ALIASES, alias_files=('netalias.rsp',))
    return check_link(stage, rekit, reference, controls, trial, header=header, pages=6,
                      count=count, cross=1, digest=digest, expected_signature=SIGNATURE,
                      provider_counts=(155, 146), calls=62, linked_rejections=0)


def check_link(stage, rekit, reference, controls, trial, *, header, pages, count,
               cross, digest, expected_signature, provider_counts, calls, linked_rejections):
    """Prove the network archive in isolation or following loose gameplay objects."""
    image = stage / (trial.name + '.exe')
    demo = reference.read_bytes()
    require(sha256(demo).hexdigest() == DEMO, 'Unknown demo')
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, pages, count, count - cross, cross),
            'Unexpected network link or LE layout')
    if header == IMAGES[LEGACY][0]:
        require(demo[:header] == image.read_bytes()[:header], 'Changed legacy DOS stub')
    library = stage / 'netlink.lib'
    scopes = batch_scopes(rekit, library, UNITS, controls, direct=trial.direct,
                          control_paths=trial.control_paths if controls else None)
    signature = sha256(json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    require(signature == expected_signature, 'Changed CODE bytes, symbols or ordered OMF fields')

    def providers(comparison):
        require(comparison['equal'] and comparison['control_sha256'] == digest and
                (comparison['external_names'], comparison['providers']) == provider_counts,
                'Changed provider identities or target objects')

    fields = {True: {}, False: {}}

    def bindings(unit, pos, original):
        fields[original][unit] = pos['bindings']

    heap = partial(check_heap, linked_rejections=linked_rejections)
    options = dict(scopes=scopes, check_bindings=bindings, peer_code=(2, heap))
    original = check_units(trial, rekit, stage, reference, demo=True, compare_providers=providers, **options)
    linked = check_units(trial, rekit, stage, image, **options)
    cursor = 0x10010
    extra = {n: v for n, v in trial.direct.items() if n not in DIRECT}
    units = {**extra, **UNITS, **DIRECT}
    for unit, spec in units.items():
        require(linked[unit] == cursor, f'Unexpected order or alignment at {unit}')
        cursor += spec[0]
    before, demo_fileoffs = inspect_fields(original, fields[True], extra)
    after, linked_fileoffs = inspect_fields(linked, fields[False], extra)
    require(before == after and Counter(key[2] for key in after) == {False: 14, True: calls},
            'Changed internal CODE destinations')
    check_storage(rekit, stage, reference, demo_fileoffs, True, controls)
    check_storage(rekit, stage, image, linked_fileoffs, False, controls, trial.name)
    sizes = list(units.values())
    return dict(sha256=digest, records=count, signature=signature, code=sum(v[0] for v in sizes),
                publics=sum(v[1] for v in sizes), absolute=sum(v[2] for v in sizes),
                relative=sum(v[3] for v in sizes), internal=len(after),
                shared_exits=shared_returns(rekit, library), runtime_members=len(trial.crt),
                linked=linked, demo=original)


def run(description, verify, extra=()):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with loose control objects')
    parser.add_argument('--repeat', type=Path, help='A second clean stage using the same tools')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*UNITS, *DIRECT, 'netstate', 'nethost', *extra):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed network build')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'netlink.lib')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    run(__doc__, verify)
