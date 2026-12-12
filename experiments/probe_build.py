"""Link the unchanged historical Build objects and restored game functions."""
import argparse
from collections import Counter
from pathlib import Path
import re
import json
import sys
import shutil
import subprocess
import tempfile

from probe_legacy import ROOT, report, require, run_dos, sha, stage


BUILD = {
    'cache1d.obj': '67655e2ec08994705853cd6838a046aae689c240b16feee79f094bacb0ad9af2',
    'multi.obj': '96638a2facf9428bfdf2a93dbca1d8db0ada040d709ade93d9ad5c37dfa8def3',
    'engine.obj': '42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561',
    'a.obj': '1d314188581fd026f2f451e5fe85b0ab01aa5d8fa59b20dd9a3b7a64d2d72b48',
}

# A link-only test harness. These definitions never enter the game build.
HOST = """\
#pragma pack(1)
typedef struct { unsigned char forward, strafe, turn; short buttons; } Input;
#pragma pack()
unsigned long last_tick;
unsigned char timer_enabled, network_enabled, packet[546];
Input local_input, previous_local_input, second_player_input;
Input current_input[16], previous_input[16];
long event_write_index, event_read_index;
short event_queue[256];
volatile unsigned char key_state[256];
long second_player_selection, second_player_forward, second_player_strafe, second_player_turn;
void receive_packets(void) {}
void collect_input(void) {}
void snapshot_input(void) {}
extern void faketimerhandler(void);
int main(void) { faketimerhandler(); return 0; }
"""


DOOR_HOST = """\
struct sector_slot { short id, active; };
struct position { long x, y; };
struct sector_slot level_sector_ids[26][32];
struct position level_sector_x[26][32];
short level_sector_count[26], left_icon, middle_icon, right_icon;
signed char current_board;
const char door_sound[] = "updowndr.wav";
long animatecnt, animategoal[512], animateacc[512], animatevel[512], *animateptr[512];
long numinterpolations, startofdynamicinterpolations, *curipos[1024], oldipos[1024], bakipos[1024];
void play_sound(int sound, long x, long y, int count) {}
void play_positioned_sound(const char *name, int hz, int gain, long *x, long *y, int follow) {}
void select_item(int item) {}
"""

DOOR_MODULES = {'door': 'sector_activation', 'anim': 'animation', 'interp': 'interpolation'}

ACTOR_MODULES = {'disp': 'actor_dispatch', 'close': 'actor_profile_one_mode_one',
                 'ranged': 'actor_profile_one_mode_two', 'walk': 'actor_profile_two_mode_one',
                 'pursuit': 'actor_profile_two_mode_two'}


def build(watcom, external, doors=False, actors=False):
    require(not (doors and actors), 'Select one control at a time')
    d = stage(watcom)
    for name, pin in BUILD.items():
        payload = (external / name).read_bytes()
        require(sha(payload) == pin, f'Wrong historical object {name}')
        (d / name).write_bytes(payload)
    extra = DOOR_HOST if doors else ''
    if actors:
        extra = Path(__file__).with_name('actor_host.c').read_text(encoding='ascii')
    (d / 'host.c').write_text(HOST + extra, encoding='ascii')
    sources = {'tick': 'faketimerhandler'}
    if doors:
        sources.update(DOOR_MODULES)
    if actors:
        sources.update(ACTOR_MODULES)
    for dest, source in sources.items():
        shutil.copyfile(ROOT / f'src/fate/{source}.c', d / f'{dest}.c')
    objects = ['host.obj', *(key + '.obj' for key in sources), *BUILD]
    (d / 'engine.lnk').write_text(
        'system dos4g\noption map=engine.map\nname engine.exe\nlibpath .\n'
        'file ' + ','.join(objects) + '\nlibrary graph.lib\n', encoding='ascii')
    commands = ['@echo off', 'set WATCOM=C:']
    for key in ('host', *sources):
        opt = '' if key == 'disp' else '/or'
        commands.extend([f'wcc386 {key}.c /4r /s {opt} /bt=dos /fo={key}.obj > {key}.log',
                         'if errorlevel 1 goto end'])
    run_dos(d, commands + ['wlink @engine.lnk > link.log', 'if errorlevel 1 goto end'])
    return d


def measured(d, rekit, path, link_map=None, *, doors=False, actors=False):
    game = ['tick.obj']
    if doors:
        # Check the default sector object separately against Fate. A stack
        # discrepancy is not a complete historical object match.
        game.extend(key + '.obj' for key in DOOR_MODULES if key != 'door' or link_map is not None)
    if actors:
        game.extend(key + '.obj' for key in ACTOR_MODULES if key == 'disp' or link_map is not None)
    modules = (*game, *BUILD)
    scan = report(rekit, 'omf-candidates', path, *(d / key for key in modules), '--companions', '--fold-case')
    require(not scan['correlations']['conflicts'] and not scan['correlations']['competing_starts'],
            'Conflicting Build symbols or placements')
    definitions, references, rows = {}, {}, {}
    code = data = virtual = 0
    for key, source in zip(modules, scan['inputs'], strict=True):
        require(len(source['matches']) == 1, f'{key} CODE not found')
        match, = source['matches']
        pos, = match['placements']
        unit = match['segment']
        bases = {unit['segment']: (scan['object'], pos['offset'])}
        if key in BUILD:
            require(BUILD[key] == match['sha256'], f'{key} changed during link')
            code += unit['size']
        for sibling in pos['companions']:
            segment = sibling['segment']
            if segment['name'] == '_BSS':
                require(sibling['status'] == 'virtual_reservation', 'Unexpected BSS materialization')
                virtual += segment['size']
            else:
                require(sibling['status'] == 'bytes_equal', f"{key} {segment['name']} differs")
                data += segment['size']
            bases[segment['segment']] = (sibling['object'], sibling['offset'])
        for pub in match['publics']:
            if not pub['local']:
                obj, start = bases[pub['segment']]
                symbol = pub['name'].casefold()
                address = (obj, start + pub['offset'])
                require(definitions.setdefault(symbol, address) == address, f'Duplicate {symbol}')
        for fix in pos['bindings']:
            target = fix['target']
            if 'external' in target and not target['local']:
                symbol = target['external'].casefold()
                address = fix['object'], fix['inferred_base']
                require(references.setdefault(symbol, address) == address, f'Inconsistent {symbol}')
        rows[key] = dict(sha256=match['sha256'], code_address=pos['address'], code_bytes=unit['size'],
                         references=len(pos['bindings']), companions=pos['companions'])
    require((code, data, virtual) == (132731, 2688, 1107510), 'Unexpected Build coverage')
    totals = (457, 435)
    if doors:
        totals = (463, 461) if link_map is not None else (462, 446)
    if actors:
        totals = (462, 496) if link_map is not None else (458, 461)
    require((len(definitions), len(references)) == totals, 'Unexpected symbol totals')
    for symbol in definitions.keys() & references.keys():
        require(definitions[symbol] == references[symbol], f'Wrong internal target {symbol}')
    if link_map is not None:
        symbols = {name.casefold(): (int(obj, 16), int(off, 16)) for obj, off, name in
                   re.findall(r'^([0-9a-f]+):([0-9a-f]+)[+* ]*\s+(\w+)\s*$', link_map, re.I | re.M)}
        for name, address in (definitions | references).items():
            require(symbols.get(name) == address, f'Wrong linked public or binding {name}')
        if actors:
            require(symbols['_palette'][1] + 768 == symbols['_sector'][1], 'Palette/sector adjacency')
            require(sum(row['references'] for row in rows.values()) == 7979, 'Actor fixup count')
    else:
        check_other_symbols(d, rekit, path, scan['base'],
                            {k: v for k, v in references.items() if k not in definitions}, doors=doors, actors=actors)
    print(f'{path.name}: {code} Build CODE, {data} stored DATA, {virtual} virtual BSS, '
          f'{len(definitions)} public definitions, {len(references)} referenced names')
    return rows


def check_other_symbols(d, rekit, path, code_base, outside, *, doors=False, actors=False):
    """Only used after linking, against the pinned reference."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
    aliases = {'_disable_': 'disable_interrupts_', '_enable_': 'enable_interrupts_',
               'atexit_': 'register_exit_callback_'}
    established = {name.casefold(): (1, value - code_base) for name, value in FUNCTION_ADDRESSES.items()}
    established.update({name.casefold(): (2, value) for name, value in DATA_OFFSETS.items()})
    runtime = report(rekit, 'omf-candidates', path, d / 'clib3r.lib', '--segment', '_TEXT')
    for match in runtime['inputs'][0]['matches']:
        if len(match['placements']) != 1:
            continue
        base = match['placements'][0]['offset']
        for pub in match['publics']:
            if not pub['local'] and pub['segment'] == match['segment']['segment']:
                name = pub['name'].casefold()
                if name in outside:
                    pos = 1, base + pub['offset']
                    require(established.setdefault(name, pos) == pos, f'Inconsistent runtime name {name}')
    require(len(outside) == (73 if actors else 57 if doors else 47), 'Unexpected external names')
    for name, address in outside.items():
        require(established.get(aliases.get(name, name)) == address, f'Wrong reference target {name}')


def check_door(d, rekit, path):
    """Diagnose the single-object gap strictly after the independent link."""
    from le_fixups import read_le_fixups
    from sector_activation import ENTRY, LENGTH
    from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES,
                               bind_leaf_details, verify_leaf_relocations)

    original = path.read_bytes()
    raw, _ = LEAVES['sector_activation_entry_']
    blob = (d / 'door.obj').read_bytes()
    code, bindings = bind_leaf_details(blob, 'activate_sector_', DATA_OFFSETS,
                                       address=ENTRY, functions=FUNCTION_ADDRESSES)
    require(len(code) == LENGTH and len(bindings) == 141, 'Unexpected door layout')
    verify_leaf_relocations(code, bindings, read_le_fixups(original)['pointers'], ENTRY)
    with tempfile.TemporaryDirectory(dir=d) as folder:
        left, right = Path(folder) / 'expected.bin', Path(folder) / 'compiled.bin'
        left.write_bytes(original[raw:raw + LENGTH])
        right.write_bytes(code)
        result = subprocess.run([sys.executable, rekit, 'diff', left, right, '--arch', 'x86',
                                 '--base', hex(ENTRY), '--runs', '12'], capture_output=True)
        require(result.returncode == 1, 'Expected a diagnosed single-object mismatch')
        delta = json.loads(result.stdout)['instruction_runs']['stack_displacements']
    require(delta['only_differences'] and delta['changed_bytes'] == 6
            and sorted((p['expected'], p['actual'], p['uses']) for p in delta['pairs'])
            == [(44, 48, 4), (48, 44, 2)], 'Unexpected stack discrepancy')
    print('door.obj differs at six stack displacements. All 141 absolute bindings agree.')
    return dict(sha256=sha(blob), bytes_equal=False, stack_displacements=delta,
                verified_le_fields=len(bindings))


def check_actors(d, rekit, reference, linked):
    """Post-link comparison of the nonmatching complete compiler outputs."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from actor_profile_one import BASE, SIZE
    import actor_profile_one_ranged as first
    import actor_profile_two_ranged as second
    import actor_profile_two_movement as movement
    from check_start_hook import DS
    from le_fixups import read_le_fixups
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details

    original = reference.read_bytes()
    fields = read_le_fixups(original)['pointers']
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    modules = {'close.obj': (BASE, SIZE, 156, 23),
               'ranged.obj': (first.ENTRY, first.LENGTH, 89, 14),
               'walk.obj': (movement.ENTRY, movement.LENGTH, 132, 21),
               'pursuit.obj': (second.ENTRY, second.LENGTH, 83, 12)}
    files = [d / key for key in modules]
    outcome = {}
    negative = report(rekit, 'omf-candidates', reference, *files)
    require(not any(source['matches'] for source in negative['inputs']), 'Recheck actor layout')
    actual = report(rekit, 'omf-candidates', d / 'engine.exe', *files)
    for key, source in zip(modules, actual['inputs'], strict=True):
        start, size, data_count, call_count = modules[key]
        match, = source['matches']
        place, = match['placements']
        require(match['sha256'] == linked[key]['sha256'], f'{key} drift')
        data, calls = [], []
        for fix in sorted(place['bindings'], key=lambda x: x['site']):
            symbol = fix['target']['external']
            if fix['relative']:
                calls.append(FUNCTION_ADDRESSES[symbol] + fix['addend'])
            else:
                data.append(DS + DATA_OFFSETS[symbol] + fix['addend'])
        code = original[0x25600 + start:0x25600 + start + size]
        target_calls = [int(args, 0) for _, _, op, args in md.disasm_lite(code, start) if op == 'call']
        targets = [target for _, target in fields.between(start, start + size)]
        require(len(calls) == call_count and calls == target_calls, f'{key} call sequence')
        require(len(data) == data_count and Counter(data) == Counter(targets), f'{key} data references')
        outcome[key] = dict(bytes_equal=False, original_bytes=size, compiled_bytes=linked[key]['code_bytes'],
                            data_target_multiset=data_count, ordered_calls=call_count)
        if key in ('pursuit.obj', 'walk.obj'):
            public, expected = (('profile_two_mode_one_', 1010) if key == 'walk.obj' else
                                (second.PUBLICS['act2m2'][0], 40))
            # Same size as the original. Verify the entire compiler context
            # and count literal differences after independent symbol binding.
            body, refs = bind_leaf_details((d / key).read_bytes(), public,
                                           DATA_OFFSETS, address=start, functions=FUNCTION_ADDRESSES)
            require(len(body) == size and len(refs) == data_count, f'Unexpected {key} extent')
            differences = sum(x != y for x, y in zip(body, code, strict=True))
            require(differences == expected, f'Recheck {key} register and stack layout')
            outcome[key]['different_bytes'] = differences
    # These two seven-byte members have identical instructions. Do not
    # promote either occurrence to a unique historical assignment.
    runtime = report(rekit, 'omf-candidates', reference, d / 'clib3r.lib',
                     '--segment', '_TEXT', '--min-literal-bytes', '7')
    locations = {}
    for match in runtime['inputs'][0]['matches']:
        for pub in match['publics']:
            name = pub['name']
            if name in ('abs_', 'labs_', 'rand_') and not pub['local']:
                locations[name] = sorted(t['address'] + pub['offset'] for t in match['placements'])
    require(locations['abs_'] == locations['labs_'] ==
            sorted([FUNCTION_ADDRESSES['abs_'], FUNCTION_ADDRESSES['labs_']]), 'Ambiguous abs/labs sites')
    require(locations['rand_'] == [FUNCTION_ADDRESSES['rand_']], 'Unique rand entry')
    print('Dispatcher matches. Four behaviors differ in layout. DATA targets and call order agree.')
    return dict(behaviors=outcome, runtime_candidates=locations)


def verify(d, rekit, reference=None, doors=False, actors=False):
    image = d / 'engine.exe'
    summary = report(rekit, 'le-summary', image)
    records, digest = (6873, '464207c560bf888ee2429bf136000c3f358baf9d5ae16ad05652510c513a8264')
    if doors:
        records, digest = (7041, 'fc428a3f1e000d32bf36838f504e75e1bf4e400a84eea65fec7eb23c43b19be4')
    if actors:
        records, digest = (7360, 'ea0711625bb50ff5a7a4eedacfa49b691fc98c465a08f2dc1c2e9c9966014884')
    require(not summary['issues'] and summary['records'] == records, 'Unexpected control fixups')
    require(summary['sha256'] == digest, 'Unexpected control output')
    linked = measured(d, rekit, image, (d / 'engine.map').read_text(encoding='ascii'),
                      doors=doors, actors=actors)
    if doors:
        require(linked['door.obj']['references'] == 170, 'Unexpected door fixup count')
    audit = dict(control=summary, linked=linked)
    if reference:
        sys.path.insert(0, str(ROOT / 'tools'))
        from compare_exe import TARGET_SHA256
        require(sha(reference.read_bytes()) == TARGET_SHA256, 'Wrong comparison image')
        original = measured(d, rekit, reference, doors=doors, actors=actors)
        if actors:
            audit["actor_comparison"] = check_actors(d, rekit, reference, linked)
        if doors:
            audit['near_match'] = check_door(d, rekit, reference)
            require(linked['door.obj']['sha256'] == audit['near_match']['sha256'], 'Door object drift')
        for key in original:
            require(linked[key]['sha256'] == original[key]['sha256'], f'Member drift {key}')
        audit.update(target_sha256=TARGET_SHA256, reference=original)
    (d / 'build-comparison.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='ascii')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('watcom', type=Path)
    parser.add_argument('objects', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, help='Optional post-link comparison only')
    extra = parser.add_mutually_exclusive_group()
    extra.add_argument('--actors', action='store_true',
                       help='Also compile the actor dispatcher and four behavior modules')
    extra.add_argument('--doors', action='store_true',
                       help='Also compile sector activation, animation and interpolation')
    args = parser.parse_args()
    stage_dir = build(args.watcom, args.objects, args.doors, args.actors)
    verify(stage_dir, args.rekit, args.reference, args.doors, args.actors)
