"""Post-link CRT evidence for the independent DOS/4G startup controls."""
from collections import Counter
from hashlib import sha256
import json
import re
from struct import unpack_from

from check_library import CLIB105, LEGACY
from verify import DEMO, report, require

# Whole _TEXT segments with unique placements in both images and a map
# witness in the startup trial. Order here is the physical CLIB3R ordinal.
# These checks run after linking. Neither link consumes the selection.
RUNTIME_TEXT = {
    LEGACY: (
        (3, 11, 12, 15, 17, 33, 35, 56, 63, 106, 108, 109, 111, 115, 116, 121,
         133, 134, 137, 146, 150, 151, 158, 165, 166, 169, 172, 173, 189, 191, 195,
         197, 198, 206, 208, 214, 219, 221, 224, 226, 227, 235, 239, 251, 268, 272,
         290, 293, 299, 304, 308, 311, 323, 329, 332, 336, 338, 348, 350, 354, 365, 366, 391),
        (394, 12076, 194, 204, 107, 119, 117),
        '39c3c8326f5f3a9bd551ab3016d434bcbf173ee84159eb28c89cb18eca5189fa',
        '789226f6dba714989a886e9fb9cbf6576b9a0a6a0312c84caaabb76ac9494781'),
    CLIB105: (
        (19, 32, 34, 87, 92, 96, 113, 129, 146, 166, 175, 186, 193, 196, 212,
         247, 267, 413, 421, 435, 438, 475, 486, 504, 515, 541),
        (544, 3315, 57, 29, 46, 39, 39),
        'a46dff8e394cb1f65fdef7ef0af8d204256a2e12f5a7a8c759dfb3a0617b8143',
        'c3bcfdbd37ca22e75430e8aee419f0894bc9465dea0da434d62953ef44e7b915'),
}


def runtime_layout(scan, digest, expected, *, linked):
    unit, = scan['inputs']
    ordinals, counts, _, _ = RUNTIME_TEXT[digest]
    require(unit['sha256'] == digest and unit['counts']['archive_members'] == counts[0] and
            tuple(unit['selected_members']) == ordinals and not unit['skipped'] and
            tuple(m['member']['ordinal'] for m in unit['matches']) == ordinals,
            'Changed or incomplete CLIB3R member selection')
    layout = []
    fields = Counter()
    for match in unit['matches']:
        pos, = match['placements']
        part = match['segment']
        require(part['name'] == '_TEXT' and part['class'] == 'CODE' and
                (not linked or pos['wlink']['supported']), 'Unconfirmed CRT text segment')
        layout.append((pos['address'], part['size'], match['member']['name']))
        fields.update(field['relative'] for field in pos['bindings'])
    layout.sort()
    require(all(start + size <= following[0] for (start, size, _), following in zip(layout, layout[1:]))
            and sha256(json.dumps(layout, separators=(',', ':')).encode()).hexdigest() == expected,
            'Changed CLIB3R member placement, size or order')
    require((sum(size for _, size, _ in layout), fields[False], fields[True]) == counts[1:4],
            'Changed CLIB3R text size or fixup counts')
    return [name for _, _, name in layout]


def check_runtime_text(rekit, clib, digest, image, demo, link_map):
    """Verify the common vendor subset without crediting it to source coverage."""
    members, counts, original, trial = RUNTIME_TEXT[digest]
    options = (clib, '--segment', '_TEXT', '--members', ','.join(map(str, members)))
    reference = report(rekit, 'omf-candidates', demo, *options)
    linked = report(rekit, 'omf-candidates', image, *options, '--wlink-map', link_map,
                    '--require-all-members', '--require-clean-map', '--compare-providers', demo)
    before = runtime_layout(reference, digest, original, linked=False)
    after = runtime_layout(linked, digest, trial, linked=True)
    proof, comparison = linked['wlink_map'], linked['provider_comparison']
    coverage, = proof['member_coverage']
    require(coverage['complete'] and coverage['confirmed'] == len(members) and
            not proof['diagnostics'] and comparison['equal'] and comparison['control_sha256'] == DEMO and
            proof['referenced_names'] == comparison['external_names'] and
            (proof['public_names'], proof['referenced_names'], comparison['providers']) == counts[4:],
            'Incomplete CLIB3R map or provider comparison')
    result = dict(members=len(members), bytes=counts[1], absolute=counts[2], relative=counts[3],
                  publics=counts[4], external_names=counts[5], providers=counts[6],
                  changed_ranks=sum(a != b for a, b in zip(before, after)))
    if digest == LEGACY:
        result['supplemental'] = check_legacy_startup(rekit, clib, members, image, demo, link_map)
    return result


def entry_and_bss(exe, match, start, end):
    """Check the actual LE entry and the loader's BSS clearing bounds."""
    data = exe.read_bytes()
    header, = unpack_from('<I', data, 0x3c)
    code, ip, stack, sp = unpack_from('<4I', data, header + 0x18)
    pos, = match['placements']
    require(data[header:header + 2] == b'LE' and (code, stack) == (1, 2)
            and match['member']['name'] == 'cstrt386' and match['segment']['size'] == 727
            and ip == pos['offset'] and sp == ((end + 15) & ~15) + 4096,
            'Unexpected CRT entry or stack boundary')
    fields = pos['bindings']
    bounds = Counter((field['target']['external'], field['object'], field['inferred_base'])
                     for field in fields if field['target'].get('external') in ('_edata', '_end'))
    require(Counter(field['relative'] for field in fields) == {False: 31, True: 3}
            and bounds == {('_edata', 2, start): 1, ('_end', 2, end): 3},
            'Wrong startup references to the BSS boundaries')
    return ip


def message_owner(rekit, exe, clib):
    """Two 18-byte routines call the same fatal error function. Check CONST."""
    scan = report(rekit, 'omf-candidates', exe, clib, '--members', '170,201',
                  '--segment', '_TEXT', '--companions')
    evidence = []
    for match in scan['inputs'][0]['matches']:
        pos, = match['placements']
        const, = [c for c in pos['companions'] if c['segment']['name'] == 'CONST']
        require(match['segment']['size'] == 18 and const['object'] == 2,
                'Wrong CRT error routine or message object')
        evidence.append((match['member']['name'], const['segment']['size'], const['status'],
                         pos['offset'], const['offset']))
    require([e[:3] for e in evidence] == [('noefgfmt', 36, 'bytes_equal'), ('nomem', 20, 'different')]
            and evidence[0][3:] == evidence[1][3:], 'Ambiguous CRT error message')
    return evidence[0][3:]


def check_legacy_startup(rekit, clib, members, image, demo, link_map):
    # The public map omits linker-generated _edata and _end. The diagnostic
    # function has only DATA publics. Verify these separately using the
    # detailed module map, LE header and constant bytes.
    text = link_map.read_text('ascii')
    bss, = re.findall(r'^_BSS\s+BSS\s+DGROUP\s+0002:([0-9a-f]+)\s+([0-9a-f]+)$', text, re.I | re.M)
    start, length = (int(v, 16) for v in bss)
    options = (clib, '--segment', '_TEXT', '--members')
    reference = report(rekit, 'omf-candidates', demo, *options, '20')
    entry_and_bss(demo, reference['inputs'][0]['matches'][0], 0x199e4, 0x2892f4)
    message_owner(rekit, demo, clib)
    code, data = message_owner(rekit, image, clib)
    chosen = ','.join(map(str, (*members, 20, 170)))
    link = report(rekit, 'omf-candidates', image, *options, chosen, '--compare-providers', demo)
    comparison = link['provider_comparison']
    require(comparison['equal'] and comparison['control_sha256'] == DEMO and
            (comparison['external_names'], comparison['providers']) == (128, 126),
            'Changed CRT startup providers')
    first, = [m for m in link['inputs'][0]['matches'] if m['member']['ordinal'] == 20]
    entry = entry_and_bss(image, first, start, start + length)
    for name, offset, size in [('cstrt386', entry, 727), ('noefgfmt', code, 18)]:
        pattern = rf'^{name}\s+_TEXT\s+CODE\s+0001:{offset:08x}\s+!\s+{size:08x}$'
        if name == 'noefgfmt':
            pattern += rf'\n\s+CONST\s+DATA\s+0002:{data:08x}\s+!\s+00000024$'
        require(len(re.findall(pattern, text, re.I | re.M)) == 1, f'Wrong module map for {name}')
    return dict(members=2, bytes=745, absolute=32, relative=4, message_bytes=36,
                combined_external_names=128, combined_providers=126)
