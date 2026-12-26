"""Verify the source-built x87 libraries in the menu trial and the released demo."""
from collections import Counter
from hashlib import sha256
import re

from check_library import LEGACY
from verify import DEMO, report, require


ARCHIVE = '25aad6cff2fabba62a98a8c4c2da64683f33fbd6bc9511836d4691e1c4b0ebf3'
VENDOR = '5b150d1cdca625eb27747b7ac182e36f5a66571e4441ccc19caccc6fbf773b5c'
CONTROL = '19b5612d4e1f220b83c000c50d4c7d29b1a0fe7317da7eb36a35d1d8861a538d'
CONTROL105 = '810851601a85943ed08525f63becfec4a17e189a97ea633b80420914793fde50'
MATH = '29c5d90ae9a2213c474cf6fe8984190d51bcc76ca78e39bc1061f97a1ed008ed'
MATH_ORIGINALS = {
    '0317ecaae6a4f993f991885466a15277c966c0b7e2be64ff9b0fc9812617a889': (10, 31),
    '14c1fde264b0488c4df68aa3c8ca5291857216c6ac3a08f16f505f3d746291c0': (35, 37),
}
HOOK = 'e2de7b81a915887739cb466702aee99c24ae0d0e580ec68c231967a280668681'
MATH_MEMBERS = (('dosinite', (('_TEXT', 603, 40), ('_DATA', 73, 0))),
                ('fchop', (('_TEXT', 29, 0),)))
HOOK_MEMBERS = (('hook387', (('_TEXT', 291, 8), ('CONST', 16, 0), ('_DATA', 2, 0))),)
RANGES = ((0x60322, 10, 0), (0x67a44, 12838, 400),
          (0x60304, 29, 0), (0x6439c, 603, 36), (0x6ac6a, 291, 7))
MEMBERS = (('386inite', (('_TEXT', 10, 2), ('XI', 6, 1), ('YI', 6, 1))),
           ('emu387', (('_TEXT', 12838, 692), ('_DATA', 122, 0))))
PUBLICS = ({'__init_387_emulator': 0, '__fini_387_emulator': 5},
           {'__int7_pl3': 888, '__int7_X32VM': 924, '__int7': 1000})


def check_sections(stage, rekit, library, members, ordinals=None):
    """WLIB adds a timestamp comment. Compare every initialized segment."""
    if ordinals is None:
        ordinals = range(1, len(members) + 1)
    for ordinal, (name, sections) in zip(ordinals, members, strict=True):
        for section, size, fields in sections:
            part = report(rekit, 'diff', stage / (name + '.obj'), library,
                          '--actual-member', str(ordinal), '--segment', section)
            a, b = part['segments']
            require(a == b and part['expected_size'] == size and part['bytes_equal']
                    and part['relocations_equal'] and part['relocation_counts'] == [fields, fields],
                    f'Different archive section {name}/{section}')


def placements(rekit, image, library, link_map=None, *, vendor=False):
    options = ['--wlink-map', link_map, '--require-clean-map'] if link_map else []
    proof = report(rekit, 'omf-candidates', image, library, '--min-literal-bytes', '2',
                   '--companions', *options)
    source, = proof['inputs']
    require(source['sha256'] == (VENDOR if vendor else ARCHIVE) and not source['skipped']
            and source['counts']['modules'] == source['counts']['compared'] == len(source['matches']) == 2,
            'Missing EMU387 members')
    if link_map:
        link = proof['wlink_map']
        require(not link['diagnostics'] and not link['unsupported_inputs']
                and (link['supported_placements'], link['public_names'], link['referenced_names']) == (2, 5, 4),
                'Incomplete EMU387 provider evidence')
        modules = re.findall(r'^Module: .*?emu387\.lib\(([^)]+)\)', link_map.read_text('ascii'), re.I | re.M)
        require(modules == ['386inite.asm', 'emu387.asm'], 'Wrong EMU387 providers')
    result = []
    for i, part in enumerate(source['matches']):
        definition = part['segment']
        require(part['member']['ordinal'] == i + 1 and definition['size'] == RANGES[i][1]
                and part['literal_bytes'] == (2, 10070)[i]
                and len(part['publics']) == len(PUBLICS[i]) and
                {p['name']: p['offset'] for p in part['publics']
                 if not p['local'] and p['segment'] == definition['segment']} == PUBLICS[i],
                'Changed EMU387 public layout')
        # The two jump opcodes occur together elsewhere. Only the actual
        # callback pair has both independently relocated registration records.
        expected = ['bytes_equal'] if i else ['callback_table', 'callback_table']
        pos, = [p for p in part['placements'] if [c['status'] for c in p['companions']] == expected]
        if link_map:
            require(pos['wlink']['supported'], 'Map and EMU387 targets disagree')
        result.append(pos)
    return result


def check_image(positions, *, demo=False):
    init, emulator = positions
    if demo:
        require((init['address'], emulator['address']) == tuple(r[0] for r in RANGES[:2]),
                'Wrong demo EMU387 placements')
    require(init['offset'] % 2 == 0 and emulator['offset'] % 4 == 0, 'EMU387 alignment')
    registrations = (0x199ba, 0x199d8) if demo else (0x1c60, 0x1c78)
    for i, row in enumerate(init['companions']):
        ref, = row['bindings']
        require((row['segment']['name'], row['segment']['size'], row['object'], row['offset']) ==
                (('XI', 'YI')[i], 6, 2, registrations[i]) and not ref['relative']
                and (ref['site'], ref['object'], ref['offset'], ref['addend']) ==
                (2, 1, init['offset'] + i * 5, i * 5), 'Wrong EMU387 startup pointer')
    jumps = init['bindings']
    require([(t['site'], t['target']['external']) for t in jumps] ==
            [(1, '__sys_init_387_emulator'), (6, '__sys_fini_387_emulator')] and
            all(t['relative'] and t['object'] == 1 and not t['addend'] for t in jumps)
            and jumps[1]['offset'] - jumps[0]['offset'] == 0x185, 'Wrong DOS math entry points')
    state, = emulator['companions']
    require(state['segment']['size'] == 122 and state['object'] == 2 and
            state['offset'] == (0x17410 if demo else 0x1bb0) and
            state['sha256'] == sha256(bytes(122)).hexdigest(), 'Incorrect emulator state')
    refs = emulator['bindings']
    require(Counter((b['relative'], b['target'].get('external', b['target'].get('segment')))
                    for b in refs) == {
        (True, 2): 290, (True, '__GETDS'): 2,
        (False, 2): 397, (False, 1): 2, (False, '___FPE_handler'): 1,
    }, 'Different emulator references')
    for field in refs:
        if 'segment' in field['target']:
            code = field['target']['segment'] == 2
            require((field['object'], field['inferred_base']) ==
                    ((1, emulator['offset']) if code else (2, state['offset'])),
                    'Wrong emulator local fixup')
        else:
            require(not field['addend'] and field['object'] == (1 if field['relative'] else 2),
                    'Wrong emulator external reference')
    if demo:
        require([b['offset'] for b in jumps] == [0x5439c, 0x54521] and
                [b['offset'] for b in refs if 'external' in b['target']] == [0x501d4, 0x501d4, 0x144a5],
                'Wrong demo math, DS or exception handler address')


def compare_library(source, control):
    a, x = source
    b, y = control
    require(x['bindings'] == y['bindings'] and x['companions'] == y['companions'],
            'Different vendor emulator fields or DATA')
    # The 80386 vendor object uses target frames for the two relative jumps.
    # NASM names the source segment. Both resolve within the same CODE object.
    for src, old in zip(a['bindings'], b['bindings'], strict=True):
        require(src['frame']['segment'] == 7 and old['frame'] == 'target' and
                dict(src, frame='target') == old, 'Different vendor startup transfer')
    for src, old in zip(a['companions'], b['companions'], strict=True):
        require(src['segment']['attributes'] == 0x49 and old['segment'] ==
                dict(src['segment'], attributes=0x48, metaware_80386=True) and
                dict(src, segment=old['segment']) == old, 'Different vendor callback record')


def support_placements(rekit, image, library, link, definitions, names):
    options = ['--wlink-map', link, '--require-clean-map'] if link else []
    proof = report(rekit, 'omf-candidates', image, library, '--min-literal-bytes', '2',
                   '--companions', *options)
    source, = proof['inputs']
    require(not source['skipped'] and
            source['counts']['modules'] == source['counts']['compared'] == len(source['matches']) == len(definitions),
            f'Missing {library.name} members')
    if link:
        info = proof['wlink_map']
        require(not info['diagnostics'] and not info['unsupported_inputs']
                and (info['supported_placements'], info['public_names'], info['referenced_names']) ==
                (len(definitions), *names), f'Missing {library.name} providers')
    output = []
    for index, (row, definition) in enumerate(zip(source['matches'], definitions, strict=True), 1):
        name, address, size, fields, publics = definition
        scope = row['segment']
        require((row['member']['ordinal'], row['member']['name']) == (index, name)
                and (scope['segment'], scope['name'], scope['size']) == (1, '_TEXT', size)
                and row['literal_bytes'] == size - fields * 4
                and [(p['name'], p['offset']) for p in row['publics'] if not p['local']] == publics
                and all(p['segment'] == 1 for p in row['publics'] if not p['local']),
                f'Wrong {name} CODE or public symbols')
        pos, = row['placements']
        require(pos['address'] == pos['offset'] + 0x10000 and len(pos['bindings']) == fields and
                (pos['wlink']['supported'] if link else pos['address'] == address),
                f'Different {name} placement')
        output.append(pos)
    return output


def check_support(stage, rekit, file, link, matched):
    init, emulator = matched
    if link:
        providers = re.findall(r'^Module: .*?(?:math387r|hooks)\.lib\(([^)]+)\)',
                               link.read_text('ascii'), re.I | re.M)
        require(providers == ['fchop.asm', 'dosinite.asm', 'hook387'], 'Wrong math or hook providers')
    startup, chop = support_placements(rekit, file, stage / 'lib386/math387r.lib', link, (
        ('dosinite.asm', 0x6439c, 603, 40, [('__sys_init_387_emulator', 0), ('__sys_fini_387_emulator', 389)]),
        ('fchop.asm', 0x60304, 29, 0, [('__CHP', 0)])), (3, 11))
    hooks, = support_placements(rekit, file, stage / 'hooks.lib', link, (
        ('hook387', 0x6ac6a, 291, 8, [('__hook387', 0), ('__unhook387', 202)]),), (2, 2))
    require(not chop['companions'] and [b['offset'] for b in init['bindings']] ==
            [startup['offset'], startup['offset'] + 389], 'Wrong math startup provider')
    state, = startup['companions']
    vendor, flags, area = hooks['companions']
    for row, name, size, trial, demo, content in (
            (state, '_DATA', 73, 0x1b18, 0x144ac, bytes(73)),
            (vendor, 'CONST', 16, 0x804, 0x1eb0, b'RATIONAL DOS/4G\0'),
            (flags, '_DATA', 2, 0x1c2c, 0x1748c, bytes(2)),
            (area, '_BSS', 128, 0x136f0, 0x28925c, None)):
        require((row['segment']['name'], row['segment']['size'], row['object'], row['offset']) ==
                (name, size, 2, trial if link else demo), f'Wrong math companion {name}')
        if content is None:
            require(row['status'] == 'virtual_reservation', 'Expected uninitialized FPU save area')
        else:
            require(row['status'] == 'bytes_equal' and row['sha256'] == sha256(content).hexdigest(),
                    f'Different math DATA {name}')
    destinations = {
        '__int7': emulator['offset'] + 1000, '__int7_pl3': emulator['offset'] + 888,
        '__hook387': hooks['offset'], '__unhook387': hooks['offset'] + 202,
    }
    for pos, absolute, calls in ((startup, 36, 4), (hooks, 7, 1)):
        fields = pos['bindings']
        require(Counter(b['relative'] for b in fields) == {False: absolute, True: calls},
                'Wrong x87 relocation counts')
        for b in fields:
            name = b['target'].get('external')
            if name in destinations:
                require(b['object'] == 1 and b['offset'] == destinations[name] and not b['addend'],
                        f'Wrong x87 provider for {name}')
            elif name == '_dos_setvect_':
                require(b['relative'] and b['object'] == 1 and (link or b['offset'] == 0x503de),
                        'Wrong DOS vector setter')
            else:
                require(b['object'] == 2 and not b['relative'], 'Wrong x87 DATA target')


def verify(stage, rekit, reference, key, *, vendor=None, control=None, math=None, crt=None):
    lib = stage / 'lib386/dos/emu387.lib'
    image = stage / 'menus.exe'
    built_math = stage / 'lib386/math387r.lib'
    require(sha256(lib.read_bytes()).hexdigest() == ARCHIVE, 'Unexpected source-built EMU387')
    require(sha256(built_math.read_bytes()).hexdigest() == MATH, 'Unexpected source-built MATH387R')
    require(sha256((stage / 'hook387.obj').read_bytes()).hexdigest() == HOOK, 'Unexpected hook387 object')
    check_sections(stage, rekit, lib, MEMBERS)
    check_sections(stage, rekit, built_math, MATH_MEMBERS)
    check_sections(stage, rekit, stage / 'hooks.lib', HOOK_MEMBERS)
    if math:
        ordinals = MATH_ORIGINALS.get(sha256(math.read_bytes()).hexdigest())
        require(ordinals is not None, 'Unrecognized historical math library')
        check_sections(stage, rekit, math, MATH_MEMBERS, ordinals)
    if crt:
        require(sha256(crt.read_bytes()).hexdigest() == LEGACY, 'Expected the 10.0a CRT for hook387')
        check_sections(stage, rekit, crt, HOOK_MEMBERS, (196,))
    require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown demo')
    for file, link in ((image, stage / 'menus.map'), (reference, None)):
        matched = placements(rekit, file, lib, link)
        check_image(matched, demo=not link)
        check_support(stage, rekit, file, link, matched)
        if vendor:
            historic = placements(rekit, file, vendor, vendor=True)
            check_image(historic, demo=not link)
            compare_library(matched, historic)
    if control:
        comparison = report(rekit, 'le-summary', image, '--compare', control)['comparison']
        if key == LEGACY:
            require(comparison['control_sha256'] == CONTROL and comparison['order_only'] and
                    comparison['differing_record_bytes'] == 128 and
                    [(p['page'], p['moved']) for p in comparison['reordered_pages']] ==
                    [(5, 36)], 'Unexpected WLINK 10.0 control difference')
        else:
            # The source hooks match 10.0a. They shrink the 10.5 member by ten bytes.
            require(comparison['control_sha256'] == CONTROL105 and not comparison['order_only'] and
                    comparison['changed_record_pages'] == [8, 9, 11] and
                    comparison['binding_changes'] == dict(added=86, removed=86, changed=10),
                    'Unexpected WLINK 10.5 control difference')
    return dict(code=13771, data=225, absolute=443, relative=299, callbacks=2)
