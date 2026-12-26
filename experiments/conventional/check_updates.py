"""Verify WLINK's board updates, engine calls and initialized DATA. Never run the image."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import re
from pathlib import Path

import check_defaults
from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


UNITS = {
    'pickup': (2185, 2, 89, 25, 0x2944b),
    'wanim': (1307, 1, 119, 1, 0x29cd4),
    'sprview': (895, 1, 69, 1, 0x2a1ef),
    'tagcode': (3579, 1, 253, 21, 0x2a56e),
    'hitdisp': (132, 1, 6, 4, 0x2b369),
}
INPUT = {'gamekeys': (1078, 5, 97, 8, 0x2f035)}
ENTRY = {'boardent': (541, 1, 31, 2, 0x2e133)}
SLOTS = {
    'loadslot': (5432, 1, 254, 244, 0x2f46b),
    'saveslot': (5409, 1, 253, 242, 0x309a3),
}
RECIPROCAL = {'krecip': (60, 1, 5, 0, 0x4ca6e)}
DIRECT = {
    **{k: v for k, v in check_defaults.UNITS.items() if k not in ('animstep', 'anim', 'prestep')},
    **ENTRY, 'animstep': check_defaults.UNITS['animstep'], 'anim': check_defaults.UNITS['anim'],
    **INPUT, **SLOTS, 'prestep': check_defaults.UNITS['prestep'], **check_defaults.DIRECT,
    'clbox': (235, 1, 2, 0, 0x4c0c7),
    'krand': (20, 1, 2, 0, 0x562e5),
    'getangle': (236, 1, 2, 0, 0x4c94c),
    'ksqrt': (54, 1, 2, 0, 0x4ca38),
    **RECIPROCAL,
    'sprlists': (1152, 9, 72, 17, 0x507e3),
}
# DOS stub length, LE pages, fixups, cross-page pairs, host size, return block, image.
IMAGES = {
    CLIB105: (11392, 24, 6200, 3, 198, 0x22f78,
              '62d8385d823ff0a8f4395049f830031004c44f57ac850bacd7a2f2c6568a1a89'),
    LEGACY: (10832, 25, 6204, 3, 204, 0x22f80,
             'ec2f8dd27e8095b6db598b16b993f6f6be191ff2cfc68987f837a1ad0fdf1d70'),
}
PROVIDERS = {
    CLIB105: """
        disable enable fwrite fread sprintf strlen d_getvec d_setvec cstrt386 strcat fopen
        fclose seterrno ioalloc qwrit errno flush fputc qread fgetc prtf crwd386 cmain386
        inirt386 seg386 tolower iob open allocfp fseek chktty stinit gtpid ftell lseek
        _clse nfree remove nmalloc iomode dosret flushall gtche itoa noefgfmt ltoa toupper
        stack386 cinit ___argc exit isatt umaskval set386 tell initfile ioexit memalloc
        heapmod unlnk grownear nmemneed xmsg amblksiz __stos minreal heapen sbrk386
        enterdb
    """,
    LEGACY: """
        disable enable fwrite fread sprintf strlen d_getvec d_setvec cstrt386 strcat fopen
        fclose seterrno ioalloc write flush fputc qread fgetc prtf crwd386 cmain386
        inirt386 seg386 tolower iob open allocfp fseek chktty stinit gtpid ftell lseek
        _clse nfree remove errno nmalloc iomode dosret stack386 stk386 qwrit flushall
        gtche itoa noefgfmt ltoa toupper cinit ___argc exit isatt umaskval set386 tell
        initfile ioexit memalloc heapmod unlnk grownear nmemneed xmsg amblksiz __stos
        minreal heapen sbrk386 enterdb
    """,
}
CODE_SIGNATURE = '61be1c7f386386034e856ab8fbca127b67d89a3306cce0fbe1d0484bc473d33b'
DATA_SIGNATURE = '138157190cb3b9d8b066d1f3ff349c4f24a928231e0c31688909946c352e7389'
ALIAS_SIGNATURE = '69481d9678008eb90f7f7f0fbffde4366174350b91eab9c9f3418f2b9fd0c2e1'
# Segment size, WLINK object 2 offset, demo object 2 offset.
DATA = {
    'animdefs': (13, 0x58, 0x12d84), 'framedat': (1076, 0x68, 0x127f4),
    'actstate': (2431, 0x49c, 0x225d), 'svtext': (63, 0xe1c, 0x5dc),
}


def signature(scopes):
    return sha256(json.dumps(scopes, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def data_scopes(stage, rekit, controls):
    objects = [stage / (name + '.obj') for name in DATA]
    if controls:
        objects.extend(controls / (name + '.obj') for name in DATA)
    inputs = report(rekit, 'omf-layouts', *objects, '--segment', '_DATA')['inputs']
    scopes = []
    for obj in inputs:
        module, = obj['modules']
        scopes.append(module['scope'])
    count = len(DATA)
    require(len(scopes) == len(objects) and signature(scopes[:count]) == DATA_SIGNATURE and
            (not controls or scopes[:count] == scopes[count:]), 'Changed initialized DATA, symbols or fixups')
    return scopes[:count]


def check_data(stage, rekit, image, scopes, demo):
    objects = [stage / (name + '.obj') for name in DATA]
    options = [] if demo else ['--wlink-map', stage / 'updates.map', '--require-all-members',
                               '--require-clean-map']
    proof = report(rekit, 'omf-candidates', image, *objects, '--data', '--object', '2', *options)
    if not demo:
        require(proof['wlink_map']['supported_placements'] == len(DATA), 'Missing initialized DATA')
    addresses = {}
    for name, scope, obj in zip(DATA, scopes, proof['inputs'], strict=True):
        match, = obj['matches']
        position, = match['placements']
        size, native, original = DATA[name]
        base = original if demo else native
        require(match['segment']['size'] == size and position['offset'] == base and
                not position['bindings'] and (demo or position['wlink']['supported']),
                f'{name} has unexpected storage')
        addresses.update({p['name']: base + p['offset'] for p in scope['symbols']})
    return addresses


def check_slot_calls(fields):
    common = Counter({'sprintf_': 1, 'strcat_': 1, 'fopen_': 1, 'fclose_': 1, 'strlen_': 1})
    expected = {
        'loadslot': common + Counter({'fread_': 236, 'read_crusher_state_': 1, 'initialize_board_entry_': 2}),
        'saveslot': common + Counter({'fwrite_': 236, 'write_crusher_state_': 1}),
        'boardent': Counter({'insertsprite_': 1, 'makepalookup_': 1}),
        'sprlists': Counter({'shared_graphics_epilogue_': 9, 'insertspritesect_': 2,
                             'insertspritestat_': 2, 'deletespritesect_': 2, 'deletespritestat_': 2}),
    }
    for unit, calls in expected.items():
        actual = Counter(f['target'].get('external') for f in fields[unit] if f['relative'])
        require(actual == calls, f'{unit} changed its calls or shared returns')
    for symbol in ('_local_input', '_previous_local_input'):
        bases = set()
        for unit in SLOTS:
            refs = [f for f in fields[unit] if f['target'].get('external') == symbol]
            require([f['addend'] for f in refs] == [0, 1, 2, 3] and
                    all(f['object'] == 2 and not f['relative'] for f in refs),
                    f'{unit} lost packed fields in {symbol}')
            bases.update(f['inferred_base'] for f in refs)
        require(len(bases) == 1, f'Unshared slot storage for {symbol}')


def check_edges(code, fields, scopes, data, aliases, epilogue):
    check_slot_calls(fields)
    targets = {p['name']: code[unit] - 0x10000 + p['offset']
               for unit, scope in scopes.items() for p in scope['symbols']}
    targets['shared_graphics_epilogue_'] = epilogue
    calls, reads = Counter(), Counter()
    table = []
    buttons, handlers = [], []
    for unit, bindings in fields.items():
        for field in bindings:
            base = field['inferred_base']
            name = field['target'].get('external')
            target = aliases.get(name, name)
            require(field['offset'] == base + field['addend'], f'{unit} changed a field addend')
            if name == '_frame_current_input':
                expected = 0 if unit in SLOTS else 3
                require(not field['relative'] and field['object'] == 2 and field['addend'] == expected,
                        'Expected the full input array for slots and button words for gameplay')
                buttons.append((unit, field['site'], base))
            elif name == 'keyboard_interrupt_':
                require(not field['relative'] and field['object'] == 1 and not field['addend']
                        and base == targets[name], 'IRQ1 vector missed its CODE public')
                handlers.append((unit, field['site']))
            elif field['relative'] and target in targets:
                require(field['object'] == 1 and not field['addend'] and base == targets[target],
                        f'{unit} call missed {target}')
                if unit in UNITS:
                    calls[name] += 1
            elif name in data:
                require(field['object'] == 2 and not field['relative'] and base == data[name],
                        f'{unit} missed {name}')
                reads[name] += 1
            elif unit in UNITS and not field['relative'] and field['object'] == 1:
                require(unit == 'sprview' and field['target'].get('segment') == 1 and
                        base == code[unit] - 0x10000, 'Unexpected sprite switch base')
                table.append((field['site'], field['addend']))
    require(handlers == [('gamekeys', 500)], 'Unexpected IRQ1 handler pointer')
    require([(u, s) for u, s, _ in buttons] == [('wanim', 59), ('gamekeys', 37), ('gamekeys', 103),
                                                     ('loadslot', 1219), ('saveslot', 1190)]
            and len({base for _, _, base in buttons}) == 1, 'Frame input storage is not shared')
    require(table == [(104, 496)] + [(site, 367) for site in range(108, 316, 4)] +
            [(348, 0), (363, 104)], 'Sprite switch entries or table references changed')
    require(calls == {'adjust_status_value_': 3, 'getangle_': 1, 'activatehitag_': 3,
                      'classify_sector_hit_': 2, 'handle_board_sector_event_': 1,
                      'trigger_tagged_crushers_': 1, 'krand_': 2, 'clipinsidebox_': 1,
                      'stopinterpolation_': 2, 'testneighborsectors_': 1},
            'Unexpected direct game and engine calls')
    require(reads == {
        '_prestep_value': 8, '_prestep_direction': 6, '_prestep_hold': 2,
        '_prestep_speed': 1, '_weapon_animations': 16, '_board7_trigger_sectors': 2,
        '_effect_count': 8, '_status_flag': 3, '_item_enabled': 14, '_item_stock': 24,
        '_item_alternate_stock': 3, '_status_left_tenths': 7, '_effect_speed': 2,
        '_toggled_mode': 2, '_player_action': 2, '_loop_toggle_b': 2, '_advance_clock': 2,
        '_patrol_points': 2, '_actor_templates': 2,
        '_load_slot_format': 1, '_load_basename': 1, '_load_mode': 1, '_save_loaded_message': 1,
        '_save_slot_format': 1, '_save_basename': 1, '_save_mode': 1, '_save_saved_message': 1,
    }, 'Changed references to initialized DATA')


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'updates.exe'
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown board update runtime')
    offset, pages, records, splits, host, restore, expected = IMAGES[runtime]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and
            (le['header_offset'], le['objects'], le['pages'], le['records'],
             le['unique_sites'], le['cross_page_sites']) ==
            (offset, 2, pages, records, records - splits, splits), 'Unexpected board update LE')
    response = (stage / 'updates.rsp').read_text('ascii')
    aliases = dict(re.findall(r'^alias (\w+)=(\w+)$', response, re.M))
    require(len(aliases) == 64 and signature(aliases) == ALIAS_SIGNATURE, 'Unexpected response aliases')
    support = {'uphost.obj': (host, 0x22eb1), 'sprret.obj': (10, restore)}
    trial = Archive('updates', UNITS, tuple(PROVIDERS[runtime].split()),
                    support, (27, 74, 449), direct=DIRECT, aliases=aliases)
    scopes = batch_scopes(rekit, stage / 'updates.lib', UNITS, controls, direct=DIRECT)
    require(signature(list(scopes.values())) == CODE_SIGNATURE, 'Changed board update objects')
    storage = data_scopes(stage, rekit, controls)

    def compare(info):
        require(info['equal'] and info['control_sha256'] == expected and
                (info['external_names'], info['providers']) == (447, 388),
                'Provider grouping or target object changed')

    def inspect(executable, demo):
        fields = {}

        def collect(unit, position, original):
            if unit in ('actinit', 'initseq'):
                check_defaults.check_startup(unit, position, original)
            fields[unit] = position['bindings']

        code = check_units(trial, rekit, stage, executable, scopes=scopes, demo=demo,
                           check_bindings=collect, compare_providers=compare if demo else None)
        cursor = 0x2944b if demo else 0x10010
        for name in UNITS if demo else code:
            require(code[name] == cursor, f'{name} changed order or alignment')
            cursor += scopes[name]['layout']['size']
        require(cursor == (0x2b3ed if demo else 0x22eb1), 'Unexpected end of game code')
        require(code['animstep'] + 243 == code['anim'] and code['anim'] + 148 == code['gamekeys'],
                'The animation and input objects must be consecutive')
        require(code['gamekeys'] + 1078 == code['loadslot'] and code['loadslot'] + 5432 == code['saveslot'],
                'The input and slot transfers must be consecutive')
        # The sprite list exits enter four bytes into the verified ten-byte restore.
        epilogue = (0x4abbf if demo else restore + 4) - 0x10000
        check_edges(code, fields, scopes, check_data(stage, rekit, executable, storage, demo), aliases, epilogue)
        return code

    result = dict(sha256=expected, records=records, code=inspect(image, False))
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        if runtime == LEGACY:
            require(image.read_bytes()[:offset] == reference.read_bytes()[:offset], 'DOS stub differs')
        result['demo'] = inspect(reference, True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build with all 29 CODE and DATA objects')
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--repeat', type=Path, help='Second clean WMAKE stage')
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require((result['code'], result['sha256']) == (other['code'], other['sha256']),
                'Board update placement changed')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'updates.lib')
    print(json.dumps(result, indent=2))
