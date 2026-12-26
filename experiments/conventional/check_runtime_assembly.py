"""Check complete NASM runtime members and the stack selector's XI record."""
from hashlib import sha256
import re

from check_library import LEGACY, check_sections
from verify import DEMO, report, require


MEMBERS = (('stk386', (('_TEXT', 72, 5), ('_DATA', 20, 0), ('XI', 6, 1))),
           ('__stos', (('_TEXT', 163, 0),)),
           ('ini87386', (('_TEXT', 39, 0),)))
RANGES = ((0x67010, 72, 4), (0x62de0, 163, 0), (0x6ad8e, 39, 0))


def verify(stage, rekit, reference, digest, crt=None):
    lib = stage / 'rtasm.lib'
    image = stage / 'menus.exe'
    link = stage / 'menus.map'
    names = re.findall(r'^Module: .*?rtasm\.lib\(([^)]+)\)', link.read_text('ascii'), re.I | re.M)
    require(names == [name + '.asm' for name, _ in MEMBERS], 'Changed NASM runtime providers')
    check_sections(stage, rekit, lib, MEMBERS)
    if crt:
        require(sha256(crt.read_bytes()).hexdigest() == LEGACY, 'Expected 10.0a CLIB3R')
        check_sections(stage, rekit, crt, MEMBERS, (15, 56, 338))

    def placements(file, demo):
        options = (['--compare-providers', image] if demo else
                   ['--wlink-map', link, '--require-clean-map', '--require-all-members'])
        proof = report(rekit, 'omf-candidates', file, lib, '--companions', *options)
        source, = proof['inputs']
        require(proof['image_sha256'] == (DEMO if demo else digest) and not source['skipped']
                and source['counts']['modules'] == source['counts']['compared'] == len(MEMBERS),
                'Incomplete NASM runtime comparison')
        if demo:
            info = proof['provider_comparison']
            require(info['equal'] and info['control_sha256'] == digest
                    and info['external_names'] == info['providers'] == 2, 'Changed stack providers')
        else:
            info = proof['wlink_map']
            require((info['public_names'], info['referenced_names'], info['supported_placements']) == (7, 2, 3)
                    and not info['diagnostics'], 'Incomplete NASM runtime map evidence')
        found = []
        parts = zip(source['matches'], MEMBERS, RANGES, strict=True)
        for ordinal, (part, (name, sections), (address, size, sites)) in enumerate(parts, 1):
            pos, = part['placements']
            fields = sections[0][2]
            require((part['member']['ordinal'], part['member']['name']) == (ordinal, name + '.asm')
                    and (part['segment']['name'], part['segment']['size']) == ('_TEXT', size)
                    and part['literal_bytes'] == size - 4 * fields and len(pos['bindings']) == fields
                    and sum(not b['relative'] for b in pos['bindings']) == sites
                    and (pos['address'] == address if demo else pos['wlink']['supported']),
                    f'Unexpected {name} contribution')
            if name != 'stk386':
                require(not pos['companions'], f'Unexpected companion for {name}')
            found.append(pos)

        stack = found[0]
        storage, record = stack['companions']
        require((storage['status'], storage['object'], storage['offset']) ==
                ('bytes_equal', 2, 0x16c50 if demo else 0x1b04)
                and storage['sha256'] == sha256(b'\0\0Stack Overflow!\r\n\0').hexdigest(),
                'Changed stack selector or diagnostic')
        require((record['segment']['name'], record['status'], record['object'], record['offset']) ==
                ('XI', 'callback_table', 2, 0x199cc if demo else 0x1c6c)
                and record.get('anchor') == 'segment_start' and record.get('priority') == 32,
                'Expected the private priority-32 selector initializer')
        target, = record['bindings']
        require((target['site'], target['object'], target['offset']) == (2, 1, stack['offset'])
                and not target['relative'] and not target['addend'], 'Stack selector callback changed')
        selector, limit, check, message, fatal = stack['bindings']
        require(selector['offset'] == check['offset'] == storage['offset'] == message['offset'] - 2
                and limit['target']['external'] == '__STACKLOW' and limit['object'] == 2
                and fatal['target']['external'] == '__fatal_runtime_error_' and fatal['relative'],
                'Changed stack guard or overflow path')
        return [p['address'] for p in found]

    return dict(linked=placements(image, False), demo=placements(reference, True),
                code=274, absolute=4, relative=1, data=26, callbacks=1)
