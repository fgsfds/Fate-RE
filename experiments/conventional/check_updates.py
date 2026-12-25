"""Verify WLINK's board updates, engine calls and initialized DATA. Never run the image."""
import argparse
from collections import Counter
from hashlib import sha256
import json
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
DIRECT = {
    **{k: v for k, v in check_defaults.UNITS.items() if k != 'prestep'},
    **INPUT, 'prestep': check_defaults.UNITS['prestep'], **check_defaults.DIRECT,
    'clbox': (235, 1, 2, 0, 0x4c0c7),
    'krand': (20, 1, 2, 0, 0x562e5),
    'getangle': (236, 1, 2, 0, 0x4c94c),
}
ALIASES = {
    'activatehitag_': 'dispatch_hit_event_',
    'classify_sector_hit_': 'is_crush_sector_',
    'handle_board_sector_event_': 'trigger_crusher_on_entry_',
    'testneighborsectors_': 'sectors_share_portal_',
    'disable_interrupts_': '_disable_', 'enable_interrupts_': '_enable_',
    '_actor_clock': '_lockclock', '_totalclock': '_game_clock',
    '_hit_sprites': '_sprite', '_hit_sectors': '_sector',
    '_posx': '_player_x', '_posy': '_player_y', '_posz': '_player_z',
    '_cursectnum': '_player_sector', '_playersprite': '_first_player_sprite',
}
IMAGES = {
    CLIB105: (11392, 5574, 3, 181, '96b208ad0c94f90879471a80467893794626d664c8f6979a4365a5fc8f4d6ea5'),
    LEGACY: (10832, 5578, 3, 187, '12a385ad3ecb643b61dfba4ba40387cb321cf50a3b9b929496410381b62cecdd'),
}
PROVIDERS = {
    CLIB105: """
        disable enable fwrite fread sprintf strlen d_getvec d_setvec cstrt386 seterrno
        ioalloc qwrit errno flush fputc qread fgetc prtf crwd386 cmain386 inirt386 seg386
        chktty nmalloc iomode dosret lseek flushall gtche itoa noefgfmt ltoa toupper
        stack386 cinit ___argc exit isatt memalloc grownear nmemneed heapmod stinit xmsg
        amblksiz nfree minreal heapen sbrk386 initfile ioexit enterdb iob allocfp fclose
        set386 gtpid ftell _clse remove __stos tell unlnk
    """,
    LEGACY: """
        disable enable fwrite fread sprintf strlen d_getvec d_setvec cstrt386 seterrno
        ioalloc write flush fputc qread fgetc prtf crwd386 cmain386 inirt386 seg386 errno
        chktty nmalloc iomode dosret stack386 stk386 qwrit lseek flushall gtche itoa
        noefgfmt ltoa toupper cinit ___argc exit isatt memalloc grownear nmemneed heapmod
        xmsg stinit amblksiz nfree minreal heapen sbrk386 enterdb initfile ioexit iob
        allocfp fclose set386 gtpid ftell _clse remove __stos tell unlnk
    """,
}
CODE_SIGNATURE = '7e87ac3a717e6a9211fd5bd774e189b8c45e3a54b17cc6af0d16d1ac3efa8b7f'
DATA_SIGNATURE = 'fb70b5d127f01049f63e4b1715ca38792f726a147e02c4efb2d3985dd0935dcb'
# Segment size, WLINK object 2 offset, demo object 2 offset.
DATA = {'animdefs': (13, 0x58, 0x12d84), 'framedat': (1076, 0x68, 0x127f4)}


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
    require(len(scopes) == len(objects) and signature(scopes[:2]) == DATA_SIGNATURE and
            (not controls or scopes[:2] == scopes[2:]), 'Changed animation DATA, symbols or fixups')
    return scopes[:2]


def check_data(stage, rekit, image, scopes, demo):
    objects = [stage / (name + '.obj') for name in DATA]
    options = [] if demo else ['--wlink-map', stage / 'updates.map', '--require-all-members',
                               '--require-clean-map']
    proof = report(rekit, 'omf-candidates', image, *objects, '--data', '--object', '2', *options)
    if not demo:
        require(proof['wlink_map']['supported_placements'] == len(DATA), 'Missing animation DATA')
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


def check_edges(code, fields, scopes, data):
    targets = {p['name']: code[unit] - 0x10000 + p['offset']
               for unit, scope in scopes.items() for p in scope['symbols']}
    calls, reads = Counter(), Counter()
    table = []
    buttons, handlers = [], []
    for unit, bindings in fields.items():
        for field in bindings:
            base = field['inferred_base']
            name = field['target'].get('external')
            target = ALIASES.get(name, name)
            require(field['offset'] == base + field['addend'], f'{unit} changed a field addend')
            if name == '_frame_current_input':
                require(not field['relative'] and field['object'] == 2 and field['addend'] == 3,
                        'The button word must be at offset three in the packed input')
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
    require([(u, s) for u, s, _ in buttons] == [('wanim', 59), ('gamekeys', 37), ('gamekeys', 103)]
            and len({base for _, _, base in buttons}) == 1, 'Frame input storage is not shared')
    require(table == [(104, 496)] + [(site, 367) for site in range(108, 316, 4)] +
            [(348, 0), (363, 104)], 'Sprite switch entries or table references changed')
    require(calls == {'adjust_status_value_': 3, 'getangle_': 1, 'activatehitag_': 3,
                      'classify_sector_hit_': 2, 'handle_board_sector_event_': 1,
                      'trigger_tagged_crushers_': 1, 'krand_': 2, 'clipinsidebox_': 1,
                      'stopinterpolation_': 2, 'testneighborsectors_': 1},
            'Unexpected direct game and engine calls')
    require(reads == {'_prestep_value': 8, '_prestep_direction': 6, '_prestep_hold': 2,
                      '_prestep_speed': 1, '_weapon_animations': 16, '_board7_trigger_sectors': 2},
            'Changed references to animation defaults or frame data')


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'updates.exe'
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown board update runtime')
    offset, records, splits, host, expected = IMAGES[runtime]
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and
            (le['header_offset'], le['objects'], le['pages'], le['records'],
             le['unique_sites'], le['cross_page_sites']) ==
            (offset, 2, 20, records, records - splits, splits), 'Unexpected board update LE')
    trial = Archive('updates', UNITS, tuple(PROVIDERS[runtime].split()),
                    {'uphost.obj': (host, 0x1fd49)}, (20, 57, 265), direct=DIRECT, aliases=ALIASES)
    scopes = batch_scopes(rekit, stage / 'updates.lib', UNITS, controls, direct=DIRECT)
    require(signature(list(scopes.values())) == CODE_SIGNATURE, 'Changed board update objects')
    storage = data_scopes(stage, rekit, controls)

    def compare(info):
        require(info['equal'] and info['control_sha256'] == expected and
                (info['external_names'], info['providers']) == (263, 253),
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
        require(cursor == (0x2b3ed if demo else 0x1fd49), 'Unexpected end of game code')
        require(code['animstep'] + 243 == code['anim'] and code['anim'] + 148 == code['gamekeys'],
                'The animation and input objects must be consecutive')
        check_edges(code, fields, scopes, check_data(stage, rekit, executable, storage, demo))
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
    parser.add_argument('--controls', type=Path, help='Exact build with all 21 CODE and DATA objects')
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
