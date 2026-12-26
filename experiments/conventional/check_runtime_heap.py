"""Prove both source-built heap members and the calls between them."""
from hashlib import sha256
import re

from check_library import CLIB105, LEGACY, check_sections
from verify import DEMO, report, require


MEMBERS = (('grownear', (('_TEXT', 1439, 49),)),
           ('sbrk386', (('_TEXT', 385, 16),)))
RANGES = ((0x65151, 1439, 33), (0x6af69, 385, 12))
LOCAL_CALLS = [('__unlink_', 0), ('__unlink_', 0), ('__LinkUpNewMHeap_', 416),
               ('__AdjustAmount_', 1320), ('RationalAlloc_', 610), ('__LinkUpNewMHeap_', 416),
               ('__CreateNewNHeap_', 821), ('__AdjustAmount_', 1320), ('__LinkUpNewMHeap_', 416)]


def verify(stage, rekit, reference, controls, runtime, digest, *, crt=None, control=None):
    archive = stage / 'rtheap.lib'
    image = stage / 'front.exe'
    link = stage / 'front.map'
    names = re.findall(r'^Module: .*?rtheap\.lib\(([^)]+)\)', link.read_text('ascii'), re.M | re.I)
    require(names == [name for name, _ in MEMBERS], 'Expected both source-built heap members in order')
    check_sections(stage, rekit, archive, MEMBERS)
    if controls:
        for name, _ in MEMBERS:
            obj = name + '.obj'
            require((stage / obj).read_bytes() == (controls / obj).read_bytes(), f'{obj} differs from exact build')
    if crt:
        require(sha256(crt.read_bytes()).hexdigest() == LEGACY, 'Expected 10.0a CLIB3R')
        check_sections(stage, rekit, crt, MEMBERS, (3, 308))
    if control:
        diff = report(rekit, 'le-summary', image, '--compare', control)['comparison']
        if runtime == CLIB105:
            require(diff['control_sha256'] == 'd58c40ba34ea3135f0c1b8bf36f22ed6530f585ade8e8e087a23019e3c7e1995'
                    and diff['changed_record_pages'] == [9, 10, 11, 12, 13, 14, 16]
                    and diff['binding_changes'] == dict(added=355, removed=355, changed=275),
                    'Changed heap layout relative to bundled CLIB3R')
        else:
            require(diff['identical'], 'Changed front end relative to 10.0a CLIB3R')

    def placements(file, demo):
        opts = (['--compare-providers', image] if demo else
                ['--wlink-map', link, '--require-clean-map', '--require-all-members'])
        proof = report(rekit, 'omf-candidates', file, archive, '--companions', *opts)
        source, = proof['inputs']
        require(proof['image_sha256'] == (DEMO if demo else digest) and not source['skipped']
                and source['counts']['modules'] == 2
                and source['counts']['compared'] == source['counts']['placements'] == 2
                and not proof['correlations']['conflicts'], 'Incomplete comparison of heap members')
        addresses, local, brk_calls, addends = {}, [], [], []
        for num, (member, expected, part) in enumerate(zip(MEMBERS, RANGES, source['matches'], strict=True), 1):
            name, sections = member
            address, size, sites = expected
            fields = sections[0][2]
            pos, = part['placements']
            bindings = pos['bindings']
            require((part['member']['ordinal'], part['member']['name']) == (num, name)
                    and (part['segment']['name'], part['segment']['size']) == ('_TEXT', size)
                    and part['literal_bytes'] == size - 4 * fields and len(bindings) == fields
                    and sum(not b['relative'] for b in bindings) == sites and not pos['companions'],
                    f'Changed heap CODE or field counts for {name}')
            addresses[name] = pos['address']
            if demo:
                require(pos['address'] == address, f'Wrong {name} demo address')
            else:
                require(pos['wlink']['supported'], f'Missing {name} map evidence')
            for b in bindings:
                target = b['target']
                if b['addend']:
                    addends.append((name, b['site'], target.get('external'), b['addend']))
                require(b['frame'] == 'target'
                        and b['object'] == (1 if b['relative'] else 2), 'Wrong heap binding')
                if target.get('local'):
                    require(name == 'grownear' and b['relative'], 'Unexpected private target')
                    local.append((target['external'], b['offset'] - pos['offset']))
                if target.get('external') == '__brk_':
                    brk_calls.append((name, b['offset']))
        require(local == LOCAL_CALLS, 'Changed private heap calls')
        require(addends == [('grownear', 691, '___minreal', 2)], 'Expected only the high reserve word')
        entry = addresses['sbrk386'] - proof['base'] + 191
        require(brk_calls == [('grownear', entry), ('sbrk386', entry)], 'Calls must share the real __brk')
        if demo:
            info = proof['provider_comparison']
            require(info['equal'] and info['control_sha256'] == digest and info['external_names'] ==
                    info['providers'] == 15, 'Changed heap providers')
        else:
            info = proof['wlink_map']
            require(not info['diagnostics'] and
                    (info['public_names'], info['referenced_names'], info['supported_placements']) == (6, 15, 2),
                    'Incomplete heap map')
        return addresses

    return dict(linked=placements(image, False), demo=placements(reference, True),
                code=sum(n for _, n, _ in RANGES), absolute=sum(n for _, _, n in RANGES),
                relative=sum(s[0][2] for _, s in MEMBERS) - sum(n for _, _, n in RANGES))
