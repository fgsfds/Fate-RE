"""Verify the actor, sequence, crusher and animation modules after WLINK."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from check_library import Archive, CLIB105, LEGACY, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


UNITS = {
    'actinit': (32303, 1, 2579, 0, 0x1e91a),
    'initseq': (18114, 1, 1956, 0, 0x3b609),
    'crushers': (3270, 15, 106, 53, 0x3fccb),
    'flatsp': (387, 2, 15, 5, 0x40991),
    'crushvw': (109, 2, 12, 0, 0x40b14),
    'animstep': (243, 1, 24, 2, 0x2eeae),
    'anim': (148, 2, 10, 1, 0x2efa1),
    'prestep': (181, 1, 17, 0, 0x37ee0),
}
DIRECT = {
    'interp': (200, 3, 20, 0, 0x344e4),
    'statadj': (203, 1, 14, 2, 0x1092e),
}
# Minimal runtime still used by the independent board paths trial.
CRT = ('cstrt386', 'cmain386', 'inirt386', 'seg386', 'crwd386', 'stack386',
       'cinit', '___argc', 'exit', 'amblksiz')
IMAGES = {
    CLIB105: (11392, 4917, 4, 58, 0xd7c0, 0xd980,
              '9037c008102580ead16c3e4112f4a2378d83c67674691d7ce7d5134eddfdc511'),
    LEGACY: (10832, 4921, 4, 64, 0xd7c6, 0xd9ad,
             '667c787e1f39b2bb21560e51ec979ffcd3acb78b0ac7d35caef053e38e4228c5'),
}
PROVIDERS = {
    CLIB105: """
        fwrite fread cstrt386 seterrno ioalloc qwrit errno flush fputc qread fgetc cmain386
        inirt386 seg386 crwd386 chktty nmalloc iomode dosret lseek flushall gtche stack386
        cinit ___argc exit isatt memalloc grownear nmemneed heapmod stinit amblksiz nfree
        minreal heapen sbrk386 initfile ioexit iob xmsg allocfp fclose enterdb set386 gtpid
        ftell _clse remove __stos tell unlnk
    """,
    LEGACY: """
        fwrite fread cstrt386 seterrno ioalloc write flush fputc qread fgetc cmain386
        inirt386 seg386 crwd386 errno chktty nmalloc iomode dosret stack386 stk386 qwrit
        lseek flushall gtche cinit ___argc exit isatt memalloc grownear nmemneed heapmod
        xmsg stinit amblksiz nfree minreal heapen sbrk386 enterdb initfile ioexit iob
        allocfp fclose set386 gtpid ftell _clse remove __stos tell unlnk
    """,
}
SIGNATURE = '960e9dcd8cf2cf2ee44476e7a06502ac6f3d0b368f046218a6b92df3a8cc6352'
HOST = 0x1d786
CALLBACKS = {'play_sound_': 0x24f79, 'report_game_error_': 0x16a03, 'start_sequence_': 0x1fdd}
ACTOR_STRIDES = {
    '_startup_actor_destinations': 16, '_startup_saved_actor_positions': 12,
    '_startup_actor_waypoints': 4, '_startup_actor_tile_rows': 18,
    '_actor_z_offset': 4, '_actor_health': 2, '_saved_actor_lotag': 2,
    '_actor_enabled': 1, '_actor_board': 1, '_actor_mode': 1, '_actor_profile': 1,
    '_actor_sequence_initial': 1, '_actor_projectile_type': 1,
}


def check_startup(unit, position, demo):
    fields = position['bindings']
    limits = ({name: 501 * stride for name, stride in ACTOR_STRIDES.items()}
              if unit == 'actinit' else {'_object_sequence_definitions': 74 * 120})
    bases = {}
    for field in fields:
        name = field['target'].get('external')
        require(name in limits and not field['relative'] and field['object'] == 2,
                f'{unit} must reference the declared DATA symbols')
        base = field['inferred_base']
        require(bases.setdefault(name, base) == base, f'{name} has inconsistent base addresses')
        require(0 <= field['addend'] < limits[name] and field['offset'] == base + field['addend'],
                f'{name} has an invalid field offset')
    require(bases.keys() == limits.keys(), f'{unit} missing startup symbols')
    if not demo:
        spans = sorted((base, base + limits[name]) for name, base in bases.items())
        require(all(end <= start for (_, end), (start, _) in zip(spans, spans[1:])),
                f'{unit} link harness arrays overlap')
    if unit == 'initseq':
        require({b['addend'] // 120 for b in fields} == set(range(1, 74)),
                'Expected sequence rows 1 through 73')


def check_edges(code, fields, scopes, files, demo=False):
    # External CODE offsets in the LE report are relative to object 1.
    game = {p['name']: code[unit] + p['offset'] - 0x10000
            for unit, scope in scopes.items() for p in scope['symbols']}
    callbacks = CALLBACKS if demo else {
        'report_game_error_': 0xd786, 'play_sound_': 0xd78c, 'start_sequence_': 0xd792,
    }
    targets = {**game, **callbacks, **files}
    data, calls = {}, Counter()
    tables = 0
    for unit, bindings in fields.items():
        for b in bindings:
            name = b['target'].get('external')
            base = b['inferred_base']
            require(b['offset'] == base + b['addend'], f'{unit} changed addend')
            if b['relative']:
                require(b['object'] == 1 and b['addend'] == 0 and targets.get(name) == base,
                        f'{unit} unexpected call to {name}')
                calls[name] += 1
            elif name is None:
                require(unit == 'crushers' and b['object'] == 1 and
                        base + 0x10000 == code[unit] and 0 <= b['addend'] < UNITS[unit][0],
                        'Invalid crusher switch destination')
                tables += 1
            else:
                require(b['object'] == 2 and data.setdefault(name, base) == base,
                        f'{unit} inconsistent DATA provider for {name}')
    require(len(data) == len(set(data.values())) == 84 and tables == 16,
            'Unexpected DATA or local CODE references')
    require(sum(calls[n] for n in game) == 28 and calls['report_game_error_'] == 31 and
            all(calls[n] == 1 for n in ('play_sound_', 'start_sequence_', 'fread_', 'fwrite_')),
            'Unexpected game, host or runtime call count')


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'defaults.exe'
    runtime = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(runtime in IMAGES, 'Unknown defaults runtime')
    offset, records, splits, host_size, write, read, expected = IMAGES[runtime]
    trial = Archive('defaults', UNITS, tuple(PROVIDERS[runtime].split()),
                    {'inithost.obj': (host_size, HOST)}, (11, 33, 108), direct=DIRECT)
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and
            (le['header_offset'], le['objects'], le['pages'], le['records'],
             le['unique_sites'], le['cross_page_sites']) ==
            (offset, 2, 17, records, records - splits, splits),
            'Unexpected initializer image or LE layout')
    scopes = batch_scopes(rekit, stage / 'defaults.lib', UNITS, controls, direct=DIRECT)
    signature = json.dumps(list(scopes.values()), sort_keys=True, separators=(',', ':')).encode()
    require(sha256(signature).hexdigest() == SIGNATURE, 'Changed game objects or OMF records')
    fields = {}

    def compare_providers(info):
        require(info['equal'] and info['control_sha256'] == expected and
                info['external_names'] == info['providers'] == 106,
                'Unexpected provider identity or target object')

    def collect(unit, position, demo):
        if unit in ('actinit', 'initseq'):
            check_startup(unit, position, demo)
        fields[unit] = position['bindings']

    code = check_units(trial, rekit, stage, image, scopes=scopes, check_bindings=collect)
    cursor = 0x10010
    for unit, spec in {**UNITS, **DIRECT}.items():
        require(code[unit] == cursor, f'{unit} order or alignment')
        cursor += spec[0]
    require(cursor == HOST, 'Expected caller directly after status adjustment')
    check_edges(code, fields, scopes, {'fwrite_': write, 'fread_': read})
    result = dict(sha256=expected, records=records, code=code)
    if reference is not None:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        fields.clear()
        result['demo'] = check_units(trial, rekit, stage, reference, demo=True, scopes=scopes,
                                     check_bindings=collect, compare_providers=compare_providers)
        check_edges(result['demo'], fields, scopes, {'fwrite_': 0x50944, 'fread_': 0x50638}, True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build with all ten game objects')
    parser.add_argument('--repeat', type=Path, help='Second clean WMAKE stage')
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require((result['code'], result['sha256']) == (other['code'], other['sha256']), 'Initializer placement changed')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'defaults.lib')
    print(json.dumps(result, indent=2))
