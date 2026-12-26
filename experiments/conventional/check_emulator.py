"""Verify the source-built x87 library in the menu trial and the released demo."""
from collections import Counter
from hashlib import sha256
import re

from check_library import LEGACY
from verify import DEMO, report, require


ARCHIVE = '25aad6cff2fabba62a98a8c4c2da64683f33fbd6bc9511836d4691e1c4b0ebf3'
VENDOR = '5b150d1cdca625eb27747b7ac182e36f5a66571e4441ccc19caccc6fbf773b5c'
CONTROL = '01780996b5e95687051719a0b370624eb25dea9b44a73fb7df8ff63812dfe13b'
RANGES = ((0x60322, 10, 0), (0x67a44, 12838, 400))
MEMBERS = (('386inite', (('_TEXT', 10, 2), ('XI', 6, 1), ('YI', 6, 1))),
           ('emu387', (('_TEXT', 12838, 692), ('_DATA', 122, 0))))
PUBLICS = ({'__init_387_emulator': 0, '__fini_387_emulator': 5},
           {'__int7_pl3': 888, '__int7_X32VM': 924, '__int7': 1000})


def check_archive(stage, rekit, library):
    """WLIB adds a timestamp comment. Verify all five initialized sections."""
    require(sha256(library.read_bytes()).hexdigest() == ARCHIVE, 'Unexpected source-built EMU387 archive')
    for ordinal, (name, sections) in enumerate(MEMBERS, 1):
        for section, size, fields in sections:
            part = report(rekit, 'diff', stage / (name + '.obj'), library,
                          '--actual-member', str(ordinal), '--segment', section)
            a, b = part['segments']
            require(a == b and part['expected_size'] == size and part['bytes_equal']
                    and part['relocations_equal'] and part['relocation_counts'] == [fields, fields],
                    f'Different EMU387 archive section {name}/{section}')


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
        require((init['address'], emulator['address']) == tuple(r[0] for r in RANGES),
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


def verify(stage, rekit, reference, key, *, vendor=None, control=None):
    lib = stage / 'lib386/dos/emu387.lib'
    image = stage / 'menus.exe'
    check_archive(stage, rekit, lib)
    require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown demo')
    for file, link in ((image, stage / 'menus.map'), (reference, None)):
        matched = placements(rekit, file, lib, link)
        check_image(matched, demo=not link)
        if vendor:
            historic = placements(rekit, file, vendor, vendor=True)
            check_image(historic, demo=not link)
            compare_library(matched, historic)
    if control:
        comparison = report(rekit, 'le-summary', image, '--compare', control)['comparison']
        if key == LEGACY:
            require(comparison['control_sha256'] == CONTROL and comparison['order_only'] and
                    comparison['differing_record_bytes'] == 1492 and
                    [(p['page'], p['moved']) for p in comparison['reordered_pages']] ==
                    [(5, 188), (6, 143), (7, 56), (8, 10)], 'Unexpected WLINK 10.0 control difference')
        else:
            require(comparison['identical'], 'Different WLINK 10.5 control')
    return dict(code=12848, data=134, absolute=400, relative=294, callbacks=2)
