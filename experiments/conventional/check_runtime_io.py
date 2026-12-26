"""Check the board trial's five source-built CLIB3R replacements."""
from hashlib import sha256
import re

from check_library import LEGACY, check_sections
from verify import DEMO, report, require


# Physical WLIB order, then initialized sections with byte and FIXUPP counts.
MEMBERS = (
    ('d_getvec', (('_TEXT', 52, 1),)),
    ('d_setvec', (('_TEXT', 43, 1),)),
    ('fprtf', (('_TEXT', 150, 5),)),
    ('noefgfmt', (('_TEXT', 18, 2), ('CONST', 36, 0), ('_DATA', 8, 2))),
    ('xmsg', (('_TEXT', 34, 3),)),
)
RANGES = ((0x603a8, 52, 1), (0x603de, 43, 1), (0x6316b, 150, 1), (0x6747f, 18, 1), (0x6e697, 34, 0))
CONTROL105 = '335d2f705ade16561c877308e0cb3254150cb738786f894a31b1e67f8e96ebc1'


def placements(stage, rekit, image, archive, digest, *, demo=False, legacy=False):
    options = (['--compare-providers', stage / 'updates.exe'] if demo else
               ['--wlink-map', stage / 'updates.map', '--require-clean-map', '--require-all-members'])
    proof = report(rekit, 'omf-candidates', image, archive, '--companions', *options)
    source, = proof['inputs']
    require(proof['image_sha256'] == (DEMO if demo else digest) and not source['skipped']
            and source['counts']['modules'] == source['counts']['compared'] == len(source['matches']) == 5,
            'Incomplete source runtime comparison')
    if demo:
        info = proof['provider_comparison']
        require(info['equal'] and info['control_sha256'] == digest and
                (info['external_names'], info['providers']) == (8, 8), 'Changed DOS or stream providers')
    else:
        info = proof['wlink_map']
        require((info['public_names'], info['referenced_names'], info['supported_placements']) == (7, 8, 5)
                and not info['diagnostics'], 'Incomplete runtime map evidence')
    found = []
    for index, (part, member, bounds) in enumerate(zip(source['matches'], MEMBERS, RANGES, strict=True), 1):
        address, size, sites = bounds
        name, sections = member
        fields = sections[0][2]
        pos, = part['placements']
        require((part['member']['ordinal'], part['member']['name']) == (index, name)
                and (part['segment']['name'], part['segment']['size']) == ('_TEXT', size)
                and part['literal_bytes'] == size - 4 * fields and len(pos['bindings']) == fields
                and sum(not b['relative'] for b in pos['bindings']) == sites
                and (pos['address'] == address if demo else pos['wlink']['supported']),
                f'Changed runtime contribution {name}')
        if name != 'noefgfmt':
            require(not pos['companions'], f'Unexpected runtime companion for {name}')
        found.append(pos)

    getvec, setvec, formatter, fallback, fatal = found
    vectors = [p['bindings'][0] for p in (getvec, setvec)]
    require(all(b['target']['external'] == '__Extender' and b['object'] == 2 and not b['addend'] for b in vectors)
            and vectors[0]['offset'] == vectors[1]['offset'] and (not demo or vectors[0]['offset'] == 0x1449a),
            'DOS vector services disagree on the extender')
    # Both callback routines have local OMF names. Only the owners' DATA
    # and the main formatter entry are visible to other modules.
    callback, = [b for b in formatter['bindings'] if not b['relative']]
    require(callback['target'] == dict(external='file_putc_', local=True) and not callback['addend']
            and callback['object'] == 1 and callback['offset'] == formatter['offset'], 'Wrong stream callback')
    message, table = fallback['companions']
    require((message['status'], message['object'], message['offset'], message['segment']['size']) ==
            ('bytes_equal', 2, 0x1e8c if demo else 0x2bc, 36) and
            message['sha256'] == sha256(b'Floating-point support not loaded\r\n\0').hexdigest(),
            'Wrong floating-point diagnostic')
    offset = 0x173d0 if demo else (0x2534 if legacy else 0x2520)
    require((table['status'], table['object'], table['offset'], table['segment']['size']) ==
            ('callback_table', 2, offset, 8)
            and [b['site'] for b in table['bindings']] == [0, 4]
            and all(b['object'] == 1 and b['offset'] == fallback['offset'] and not b['addend']
                    and b['target'] == dict(external='_no_support_loaded_', local=True)
                    for b in table['bindings']), 'Wrong private printf/scanf callbacks')
    call, = [b for b in fallback['bindings'] if b['relative']]
    require(call['offset'] == fatal['offset'] + 5 and call['target']['external'] == '__fatal_runtime_error_',
            'Wrong error handler')
    return [p['address'] for p in found]


def verify(stage, rekit, reference, controls, runtime, digest, *, crt=None, control=None):
    image = stage / 'updates.exe'
    archive = stage / 'rtsrc.lib'
    link = (stage / 'updates.map').read_text('ascii')
    names = re.findall(r'^Module: .*?rtsrc\.lib\(([^)]+)\)', link, re.M | re.I)
    require(names == [name for name, _ in MEMBERS], 'Different source-built runtime providers')
    check_sections(stage, rekit, archive, MEMBERS)
    if controls:
        for name in names:
            obj = name + '.obj'
            require((stage / obj).read_bytes() == (controls / obj).read_bytes(), f'{name} differs from exact build')
    if crt:
        require(sha256(crt.read_bytes()).hexdigest() == LEGACY, 'Expected 10.0a CLIB3R')
        check_sections(stage, rekit, crt, MEMBERS, (59, 61, 150, 170, 208))
    if control:
        diff = report(rekit, 'le-summary', image, '--compare', control)['comparison']
        if runtime == LEGACY:
            require(diff['identical'], 'Changed 10.0 vendor control')
        else:
            require(diff['control_sha256'] == CONTROL105 and diff['changed_record_pages'] == [22, 25]
                    and diff['binding_changes'] == dict(added=23, removed=23, changed=3),
                    'Unexpected change from the 10.5 vendor control')
    linked = placements(stage, rekit, image, archive, digest, legacy=runtime == LEGACY)
    if reference:
        placements(stage, rekit, reference, archive, digest, demo=True)
    return dict(code=sum(n for _, n, _ in RANGES), absolute=sum(n for _, _, n in RANGES),
                relative=8, data=44, callbacks=2, linked=linked)
