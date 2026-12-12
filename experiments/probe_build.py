"""Link the unchanged historical Build objects and a restored game callback."""
import argparse
from pathlib import Path
import re
import json
import sys
import shutil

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


def build(watcom, external):
    d = stage(watcom)
    for name, pin in BUILD.items():
        payload = (external / name).read_bytes()
        require(sha(payload) == pin, f'Wrong historical object {name}')
        (d / name).write_bytes(payload)
    (d / 'host.c').write_text(HOST, encoding='ascii')
    shutil.copyfile(ROOT / 'src/fate/faketimerhandler.c', d / 'tick.c')
    (d / 'engine.lnk').write_text(
        'system dos4g\noption map=engine.map\nname engine.exe\nlibpath .\n'
        'file host.obj,tick.obj,' + ','.join(BUILD) + '\nlibrary graph.lib\n', encoding='ascii')
    run_dos(d, ['@echo off', 'set WATCOM=C:', 'wcc386 host.c /4r /s /or /bt=dos /fo=host.obj > host.log',
                'if errorlevel 1 goto end', 'wcc386 tick.c /4r /s /or /bt=dos /fo=tick.obj > tick.log',
                'if errorlevel 1 goto end', 'wlink @engine.lnk > link.log', 'if errorlevel 1 goto end'])
    return d


def measured(d, rekit, path, link_map=None):
    modules = ('tick.obj', *BUILD)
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
    require(len(definitions) == 457 and len(references) == 435, 'Unexpected symbol totals')
    for symbol in definitions.keys() & references.keys():
        require(definitions[symbol] == references[symbol], f'Wrong internal target {symbol}')
    if link_map is not None:
        symbols = {name.casefold(): (int(obj, 16), int(off, 16)) for obj, off, name in
                   re.findall(r'^([0-9a-f]+):([0-9a-f]+)[+* ]*\s+(\w+)\s*$', link_map, re.I | re.M)}
        for name, address in (definitions | references).items():
            require(symbols.get(name) == address, f'Wrong linked public or binding {name}')
    else:
        check_other_symbols(d, rekit, path, scan['base'],
                            {k: v for k, v in references.items() if k not in definitions})
    print(f'{path.name}: {code} Build CODE, {data} stored DATA, {virtual} virtual BSS, '
          f'{len(definitions)} public definitions, {len(references)} referenced names')
    return rows


def check_other_symbols(d, rekit, path, code_base, outside):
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
    require(len(outside) == 47, 'Unexpected external names')
    for name, address in outside.items():
        require(established.get(aliases.get(name, name)) == address, f'Wrong reference target {name}')


def verify(d, rekit, reference=None):
    image = d / 'engine.exe'
    summary = report(rekit, 'le-summary', image)
    require(not summary['issues'] and summary['records'] == 6873, 'Unexpected control fixups')
    require(summary['sha256'] == '464207c560bf888ee2429bf136000c3f358baf9d5ae16ad05652510c513a8264',
            'Unexpected control output')
    linked = measured(d, rekit, image, (d / 'engine.map').read_text(encoding='ascii'))
    audit = dict(control=summary, linked=linked)
    if reference:
        sys.path.insert(0, str(ROOT / 'tools'))
        from compare_exe import TARGET_SHA256
        require(sha(reference.read_bytes()) == TARGET_SHA256, 'Wrong comparison image')
        original = measured(d, rekit, reference)
        for key in linked:
            require(linked[key]['sha256'] == original[key]['sha256'], f'Member drift {key}')
        audit.update(target_sha256=TARGET_SHA256, reference=original)
    (d / 'build-comparison.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='ascii')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('watcom', type=Path)
    parser.add_argument('objects', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, help='Optional post-link comparison only')
    args = parser.parse_args()
    verify(build(args.watcom, args.objects), args.rekit, args.reference)
