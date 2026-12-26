"""Link the unchanged historical Build objects and restored game functions."""
import argparse
from collections import Counter
from pathlib import Path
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
#ifdef VIEW_CONTROL
unsigned char packet[546];
#else
unsigned long last_tick;
unsigned char timer_enabled, network_enabled;
#ifndef BOARD_ENTRY_CONTROL
unsigned char packet[546];
#endif
#endif
Input local_input, previous_local_input, second_player_input;
Input current_input[16], previous_input[16];
#ifndef VIEW_CONTROL
long event_write_index, event_read_index;
#endif
short event_queue[256];
volatile unsigned char key_state[256];
long second_player_selection, second_player_forward, second_player_strafe, second_player_turn;
#ifndef INPUT_CONTROL
void receive_packets(void) {}
void collect_input(void) {}
void snapshot_input(void) {}
#endif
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

INPUT_MODULES = {'input': 'collect_input', 'snapshot': 'input_snapshot', 'mscale': 'mouse_scale',
                 'mdefault': 'mouse_defaults', 'rx': 'receive_packets'}

DOOR_MODULES = {'door': 'sector_activation', 'anim': 'animation', 'interp': 'interpolation'}

ACTOR_MODULES = {'disp': 'actor_dispatch', 'close': 'actor_profile_one_mode_one',
                 'ranged': 'actor_profile_one_mode_two', 'walk': 'actor_profile_two_mode_one',
                 'pursuit': 'actor_profile_two_mode_two'}

PATROL_UNITS = {f'patrol{profile}{mode}': (profile, mode)
                for profile, modes in ((1, (3, 4, 5, 6)), (2, (3, 4, 5))) for mode in modes}
PATROL_MODULES = {'actmove': 'actor_movement', **dict.fromkeys(PATROL_UNITS, 'actor_patrol')}

PICKUP_MODULES = {'statadj': 'adjust_status_value', 'reclook': 'record_lookups',
                  'gamerr': 'game_error', 'pickup': 'sprite_interaction',
                  'distime': 'dispatch_timing', 'itemsel': 'text_selection',
                  'frameprf': 'frame_prefix', 'crushvw': 'crush_view'}


BOARD_MODULES = {'interp': 'interpolation', 'panreg': 'pan_sector_registration',
                 'boardset': 'board_setup', 'destload': 'board_loader'}

MOTION_MODULES = {'event': 'append_sprite_event', 'playproj': 'player_projectile',
                  'actshot': 'actor_projectile', 'movphys': 'moving_sprite_physics'}

# The control deliberately shares these C declarations across source files.
# This contains no placement data. Check their addresses only after the link.
BOARD_ENTRY_NAMES = {
    'board_player_sprites': 'sprite', 'board_sprite_visibility': 'show2dsprite',
    'board_player_positions': 'frame_sprite_positions',
    'board_player_x': 'player_x', 'board_player_y': 'player_y', 'board_player_z': 'player_z',
    'board_player_angle': 'player_angle', 'board_player_sector': 'player_sector',
    'board_player_sprite': 'player_sprite',
}
MOTION_NAMES = {
    'sprite_visibility': 'show2dsprite',
    'sprite_old_positions': 'frame_sprite_positions',
}
EVENT_NAMES = {
    'sprite_event_error_buffer': 'error_buffer',
    'format_sprite_event_error': 'sprintf',
    'report_sprite_event_error': 'report_game_error',
}

FRAME_HOST = """\
unsigned long last_frame_tick;
volatile short weapon_animation_state, selected_weapon, weapon_tile;
volatile short frame_direction, animation_limit, requested_weapon, projectile_frame, projectile_type;
short weapon_x_offset, weapon_y_offset;
"""

FRAME_NAMES = {
    'game_clock': 'totalclock',
    'displayed_weapon': 'projectile_selected_weapon',
}


SEQUENCE_MODULES = {'startseq': 'start_sequence', 'advance': 'advance_sequences',
                    'add': 'add_listed_sprite', 'initseq': 'init_object_sequences'}
SEQUENCE_NAMES = {
    'startseq': {
        'start_sequence_sprites': 'sprite', 'start_sequence_sectors': 'sector',
        'start_sequence_rows': 'object_sequence_definitions',
        'start_sequence_count': 'active_sequence_count',
        'start_sequence_list': 'active_sequence_sprites',
        'start_sequence_tile_heights': 'tilesizy', 'start_sequence_error_buffer': 'error_buffer',
        'sequence_random': 'rand', 'sequence_sound': 'play_sound',
        'format_sequence_error': 'sprintf', 'report_sequence_error': 'report_game_error',
        'sequence_spawn': 'spawn_sprite_at_position', 'sequence_move': 'set_sprite_motion',
        'sequence_append_movement': 'add_listed_sprite',
    },
    'advance': {'sequence_sprites': 'sprite', 'object_sequences': 'object_sequence_definitions',
                'sequence_remove_sprite': 'remove_listed_sprite'},
    'add': {'listed_sprite_records': 'sprite', 'listed_sprite_error_buffer': 'error_buffer',
            'format_listed_sprite_error': 'sprintf', 'report_listed_sprite_error': 'report_game_error'},
}

SEQUENCE_HOST = """\
short active_sequence_count, active_sequence_sprites[512];
short object_sequence_definitions[256][60];
"""


TELEPORT_MODULES = {
    'telterm': 'teleport_terminals', 'savboard': 'save_board_sprites',
    'spawnpos': 'find_spawn_position', 'telepdst': 'resolve_teleport_destination',
}
TELEPORT_NAMES = {
    'telterm': {
        'absolute_long': 'labs', 'current_level': 'current_board', 'moving_sprite_count': 'listed_sprite_count',
        'terminal_projectiles': 'projectile_list', 'remove_engine_sprite': 'deletesprite',
        'terminal_special_case': 'quit_requested',
    },
    'savboard': {
        'first_player_sprite': 'player_sprite', 'holding_sprite': 'map_mode', 'actor_sprite': 'actor_sprite_index',
        'restore_addresses': 'animateptr', 'restore_values': 'animategoal', 'save_build_map': 'saveboard',
    },
}

TELEPORT_HOST = """\
long destination_x, destination_y, terminal_special_counter;
short float_sprite_count, destination_entry;
unsigned char destination_level;
void apply_terminal_special_case(void) {}
unsigned char actor_active[501], actor_level[501];
long saved_actor_positions[501][3], *animateptr[1024], animategoal[1024];
short saved_actor_lotag[501];
const char save_error[] = "save", teleport_sound_name[] = "teleport";
void play_positioned_sound(const char *name, int hz, int gain, long *x, long *y, int follow) {}
"""


VIEW_MODULES = {'sprview': 'sprite_view', 'procfram': 'process_gameplay_frame'}
VIEW_NAMES = {
    'sprview': {'sprite_old_positions': 'frame_sprite_positions'},
    'procfram': {'sprite_old_positions': 'frame_sprite_positions'},
}

VIEW_HOST = """\
long smoothratio, recorded_frame_count;
unsigned long processed_frame_count;
Input frame_recorded_input[16384][2], input_history[256][16];
int checksum_gameplay_state(void) { return 0; }
void update_player_motion(int player) {}
void do_animations(void) {}
void update_board_environment(void) {}
void rotate_network_lead_player(void) {}
"""


def build(watcom, external, doors=False, actors=False, pickups=False, boards=False,
          motion=False, frames=False, sequences=False, teleports=False, sprite_view=False, patrols=False, blast=False, inputs=False, board_entry=False):
    require(sum((doors, actors, pickups, boards, motion, frames, sequences, teleports, sprite_view, patrols, blast, inputs, board_entry)) <= 1,
            'Select one control at a time')
    actors = actors or patrols
    sprite_view = sprite_view or blast
    teleports = teleports or sprite_view
    sequences = sequences or teleports
    frames = frames or sequences
    motion = motion or frames
    boards = boards or motion or board_entry
    d = stage(watcom)
    for name, pin in BUILD.items():
        payload = (external / name).read_bytes()
        require(sha(payload) == pin, f'Wrong historical object {name}')
        (d / name).write_bytes(payload)
    extra = DOOR_HOST if doors else ''
    if actors:
        extra = Path(__file__).with_name('actor_host.c').read_text(encoding='ascii')
    if patrols:
        extra = '#define PATROL_CONTROL\n' + extra
        for name in ('actstate.h', 'acttempl.h'):
            shutil.copyfile(ROOT / 'src/fate' / name, d / name)
    if pickups or boards:
        extra = Path(__file__).with_name('pickup_host.c').read_text(encoding='ascii')
    if boards:
        extra = '#define BOARD_CONTROL\n' + extra + Path(__file__).with_name(
            'board_host.c').read_text(encoding='ascii')
    if motion:
        extra += Path(__file__).with_name('motion_host.c').read_text(encoding='ascii')
    if frames:
        extra += FRAME_HOST
        shutil.copyfile(ROOT / 'src/fate/animrow.h', d / 'animrow.h')
    if sequences:
        extra = '#define SEQUENCE_CONTROL\n' + extra + SEQUENCE_HOST
        shutil.copyfile(ROOT / 'src/fate/seqctx.h', d / 'seqctx.h')
        shutil.copyfile(ROOT / 'src/fate/objseq.h', d / 'objseq.h')
    if teleports:
        extra = '#define TELEPORT_CONTROL\n' + extra + TELEPORT_HOST
        shutil.copyfile(ROOT / 'src/fate/terminal.h', d / 'terminal.h')
    host = HOST + extra
    if board_entry:
        host = '#define BOARD_ENTRY_CONTROL\n' + host
    if inputs:
        state = Path(__file__).with_name('input_host.c').read_text(encoding='ascii')
        host = '#define INPUT_CONTROL\n' + host + state
    if sprite_view:
        host = '#define VIEW_CONTROL\n' + host + VIEW_HOST
    if blast:
        host = '#define BLAST_CONTROL\n' + host + 'unsigned char actor_kind[501];\n'
    (d / 'host.c').write_text(host, encoding='ascii')
    shutil.copyfile(ROOT / 'src/fate/syncin.h', d / 'syncin.h')
    sources = {'tick': 'faketimerhandler'}
    if inputs:
        sources.update(INPUT_MODULES)
    if doors:
        sources.update(DOOR_MODULES)
    if actors:
        sources.update(ACTOR_MODULES)
    if patrols:
        sources.update(PATROL_MODULES, actstate='actor_initial_state')
    if pickups or boards or motion:
        shutil.copyfile(ROOT / 'src/fate/sprtmpl.h', d / 'sprtmpl.h')
    if pickups or boards:
        sources.update(PICKUP_MODULES)
        shutil.copyfile(ROOT / 'src/engine/bgeom.h', d / 'bgeom.h')
        includes = [('subsys.h', 'subsys.h'), ('shutdown.c', 'shutdown.c'), ('selmap.c', 'select_map.c'),
                    ('gameloop.c', 'game_loop.c'), ('dosio.h', 'dosio.h'),
                    ('lookup.c', 'lookup_record_value.c'), ('type.c', 'lookup_type_index.c')]
        for short_name, source_name in includes:
            shutil.copyfile(ROOT / 'src/fate' / source_name, d / short_name)
    if boards:
        sources.update(BOARD_MODULES)
    if motion:
        sources.update(MOTION_MODULES)
    if frames:
        sources.update(wanim='weapon_animation', framedat='level_animation_data')
    if sequences:
        sources.update(SEQUENCE_MODULES, seqtexts='sequence_messages')
    if teleports:
        sources.update(TELEPORT_MODULES, termdata='terminal_and_inventory_defaults')
    if sprite_view:
        shutil.copyfile(ROOT / 'src/engine/bsprite.h', d / 'bsprite.h')
        sources.update(VIEW_MODULES, cfgdata='interaction_configuration')
    overrides = {'event': EVENT_NAMES, 'wanim': FRAME_NAMES, **SEQUENCE_NAMES, **TELEPORT_NAMES}
    if board_entry:
        sources['boardent'] = 'initialize_board_entry'
        sources['boardfin'] = 'finalize_board_state'
        overrides['boardent'] = BOARD_ENTRY_NAMES
    # Keep the board loader's pragma aux declarations intact. Only the
    # frame unit needs alternate spellings for these shared callbacks.
    overrides['frameprf'] = {'shutdown_game_audio': 'shutdown_step_b',
                             'shutdown_game_timer': 'shutdown_step_d',
                             'restore_keyboard_interrupt': 'shutdown_step_e'}
    if boards:
        overrides['frameprf']['holding_sprite'] = 'map_mode'
    if sprite_view:
        overrides.update(VIEW_NAMES)
    if blast:
        sources.update(blast='sprite_blast', forcecon='nearby_force_constants')
    for dest, source in sources.items():
        path = ROOT / f'src/fate/{source}.c'
        if dest == 'boardfin':
            # Build the buffer definitions and their queue user in one module.
            shutil.copyfile(path, d / 'visible.c')
            shutil.copyfile(ROOT / 'src/fate/board_buffers.c', d / 'buffers.c')
            (d / 'boardfin.c').write_text(
                '#pragma aux floorpanninglist "_floor_pan_sectors";\n'
                '#pragma aux dragsectorlist "_drag_sectors";\n'
                '#pragma aux sector_queue "_board_sector_queue";\n'
                '#define board_sector_queue sector_queue\n'
                '#include "visible.c"\n#include "buffers.c"\n', encoding='ascii')
        elif (motion and dest in MOTION_MODULES) or dest in overrides:
            macros = overrides.get(dest, MOTION_NAMES)
            # The engine exports sprite and sector. Preserve local variables
            # with those names by changing only the external spelling.
            aliases = ''.join(f'#pragma aux {key} "_{value}";\n' if value in ('sprite', 'sector')
                              else f'#define {key} {value}\n' for key, value in macros.items())
            (d / f'{dest}.c').write_text(aliases + path.read_text(encoding='ascii'), encoding='ascii')
        else:
            shutil.copyfile(path, d / f'{dest}.c')
    objects = ['host.obj', *(key + '.obj' for key in sources), *BUILD]
    # Keep the historical input control's runtime providers in demand order.
    # Pure compound assignment no longer requests floating-point formatting.
    input_runtime = 'reference _cstart_\nreference __CHP\nreference _fltused_\n' if inputs else ''
    (d / 'engine.lnk').write_text(
        'system dos4g\noption map=engine.map\nname engine.exe\nlibpath .\n'
        'file ' + ','.join(objects) + '\nlibrary graph.lib\n' +
        ('library math387r.lib\n' if blast else '') + input_runtime, encoding='ascii')
    commands = ['@echo off', 'set WATCOM=C:']
    for key in ('host', *sources):
        opt = '' if key == 'disp' else '/or'
        if key == 'blast':
            # Emit x87 instructions and request the math archive explicitly.
            # Suppress the extra automatic NOEMU387 search for this unit.
            opt += ' /fpi87 /zl'
        if key in PATROL_UNITS:
            profile, mode = PATROL_UNITS[key]
            opt += f' /dPROFILE={profile} /dMODE={mode}'
        if key in ('frameprf', 'reclook'):
            opt += ' /dFATE_DOS_SHORT_NAMES'
        if key == 'reclook':
            opt += ' /dmoving_sprite_count=listed_sprite_count'
        commands.extend([f'wcc386 {key}.c /4r /s {opt} /bt=dos /fo={key}.obj > {key}.log',
                         'if errorlevel 1 goto end'])
    run_dos(d, commands + ['wlink @engine.lnk > link.log', 'if errorlevel 1 goto end'])
    return d


def scalar_table(d, rekit, path, link_map, name, size, *, paired=None, count=10):
    """Locate one complete scalar block independently of any CODE placement."""
    blob = d / name
    if paired is None:
        extra = ['--wlink-map', link_map] if link_map else []
        scan = report(rekit, 'omf-candidates', path, blob, '--object', '2', '--data',
                      '--fold-case', *extra)
        require(scan['object_kind'] == 'data', 'Expected DATA scan')
    else:
        scan = paired
    source, = (row for row in scan['inputs'] if Path(row['path']) == blob)
    match, = source['matches']
    placement, = match['placements']
    require(source['data_object'] == 2
            and match['sha256'] == sha(blob.read_bytes())
            and match['literal_bytes'] == match['segment']['size'] == size
            and not placement['bindings'], f'Expected one initialized scalar block in {name}')
    if link_map:
        require(placement['wlink']['supported'] and (paired is not None or scan['wlink_map']['public_names'] == count),
                f'Missing DATA map evidence for {name}')
    base = placement['offset']
    publics = {p['name']: base + p['offset'] for p in match['publics']
               if p['segment'] == match['segment']['segment'] and not p['local']}
    require(len(publics) == len(set(publics.values())) == count, f'Duplicate or missing {name} publics')
    return dict(object=blob.name, sha256=match['sha256'], data_bytes=size, offset=base,
                publics=publics, map=scan.get('wlink_map'))


def sequence_tables(d, rekit, path, link_map, code, *, paired=None):
    """Verify the data provider independently of the CODE placements."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from verify_sequence_messages import CONSUMERS, SIZE, check_consumer, verify

    # This control still compiles the original two objects independently.
    consumers = CONSUMERS.copy()
    creation = consumers.pop('sprmake')
    # The first diagnostic belongs to the event writer, the rest to lookups.
    consumers.update(event=creation[:1], reclook=creation[1:])
    row = scalar_table(d, rekit, path, link_map, 'seqtexts.obj', SIZE, paired=paired)
    publics = row['publics']
    require(set(publics) == {sym for names in CONSUMERS.values() for sym in names},
            'Missing diagnostic definitions')
    if not link_map:
        checked = verify(path.read_bytes(), (d / row['object']).read_bytes())
        require({name: int(value, 16) for name, value in checked['publics'].items()} == publics,
                'Reference diagnostic placement')
    used = {}
    for key, pos in code.items():
        unit = Path(key).stem
        actual = []
        for fix in pos['bindings']:
            symbol = fix['target'].get('external')
            if symbol in publics:
                require(not fix['relative'] and not fix['addend']
                        and (fix['object'], fix['inferred_base']) == (2, publics[symbol]),
                        f'Wrong diagnostic provider {symbol}')
                actual.append(symbol)
        require(tuple(actual) == consumers.get(unit, ()), f'Unexpected {key} diagnostics')
        if actual:
            check_consumer(unit, (d / key).read_bytes(), consumers=consumers)
            used[key] = actual
    expected = (8 if link_map else 5) + int('telterm.obj' in code)
    require(sum(map(len, used.values())) == expected, 'Diagnostic reference count')
    return dict(row, consumers=used)


def frame_tables(d, rekit, path, link_map, code, *, paired=None):
    """Resolve both array bases from the compiled DATA object independently."""
    row = scalar_table(d, rekit, path, link_map, 'framedat.obj', 1076, paired=paired)
    base, publics = row['offset'], row['publics']
    require(publics['_board7_trigger_sectors'] + 32 == publics['_weapon_frame_tail']
            and publics['_weapon_animations'] + 8 * 24 == base + 1076, 'Frame table layout')
    fields = code['bindings']
    calls = [f['target'].get('external') for f in fields if f['relative']]
    require(calls == ['fire_player_projectile_'] and len(fields) == 120,
            'Frame call or DATA count')
    buttons = [(fix['site'], fix['object'], fix['addend']) for fix in fields
               if not fix['relative'] and fix['target'].get('external') == '_frame_current_input']
    require(buttons == [(59, 2, 3)], 'Weapon buttons must use the shared packed input record')
    table_refs = []
    for fix in fields:
        name = fix['target'].get('external')
        if name in publics:
            require(not fix['relative'] and (fix['object'], fix['inferred_base']) == (2, publics[name]),
                    f'Wrong frame DATA provider {name}')
            table_refs.append((name, fix['addend']))
    fields_used = Counter(offset for name, offset in table_refs if name == '_weapon_animations')
    require([offset for name, offset in table_refs if name == '_board7_trigger_sectors'] == [30, 32]
            and fields_used == Counter([*range(0, 24, 2), 0, 2, 2, 16])
            and len(table_refs) == 18, 'Frame shared word or definition references')
    if not link_map:
        from verify_animation_defaults import verify_frames
        from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
        for local, shared in FRAME_NAMES.items():
            require(DATA_OFFSETS['_' + local] == DATA_OFFSETS['_' + shared],
                    f'Conflicting frame alias {shared}')
        report_data = verify_frames(path.read_bytes(), (d / row['object']).read_bytes())
        require({name: int(value, 16) for name, value in report_data['publics'].items()} == publics,
                'Reference table placement')
        require(code['address'] == FUNCTION_ADDRESSES['update_weapon_animation_'],
                'Reference animation function')
    return dict(row, table_references=table_refs)


def table_consumers(scan, code, table):
    """Verify a single public provider and every reported consumer site."""
    expected = table['publics']
    links = scan['correlations']['data_links']
    used = {}
    for item in links:
        symbol = item['symbol']
        if symbol not in expected:
            continue
        provider, = item['providers']
        source = scan['inputs'][provider['input'] - 1]
        require(Path(source['path']).name == table['object'] and item['object'] == 2
                and item['offset'] == expected[symbol], f'Conflicting provider for {symbol}')
        for ref in item['references']:
            module = Path(scan['inputs'][ref['input'] - 1]['path']).name
            sites = [f['site'] for f in code[module]['bindings'] if f['target'].get('external') == symbol]
            require(sites == ref['sites'], f'Operand evidence for {module} and {symbol}')
            used.setdefault(symbol, {})[module] = sites
    return used


def check_input_tables(d, rekit, image, link_map, scan, positions):
    """Verify the scale provider and keep competing byte matches available for inspection."""
    table = scalar_table(d, rekit, image, link_map, 'mdefault.obj', 8, paired=scan, count=2)
    expected = {'_mouse_x_scale': 0, '_mouse_y_scale': 4}
    require(table['publics'] == {name: table['offset'] + off for name, off in expected.items()},
            'Mouse scale layout')
    uses = table_consumers(scan, positions, table)
    require(uses == {'_mouse_x_scale': {'mscale.obj': [10]}, '_mouse_y_scale': {'mscale.obj': [36]}},
            'Mouse scale operands')
    source, = (item for item in scan['inputs'] if Path(item['path']).name == 'mdefault.obj')
    match, = source['matches']
    table['consumers'] = uses
    if link_map:
        require(scan['peer_data']['narrowed'] == 0 and 'peer_data' not in match, 'Control scale ambiguity')
    else:
        proof = match['peer_data']
        require(scan['peer_data']['narrowed'] == 1 and len(proof['rejected']) == 1,
                'Recheck repeated scale constants')
        require({(p['public'], p['public_offset'], p['site'], p['addend']) for p in proof['evidence']}
                == {('_mouse_x_scale', 0, 10, 0), ('_mouse_y_scale', 4, 36, 0)},
                'Independent scale references')
        table['peer_data'] = proof
    return table


def check_board_entry(scan, positions, definitions, references):
    """Check the public entry, seven palette arms and real engine providers."""
    key = 'boardent.obj'
    start = positions[key]['offset']
    binds = positions[key]['bindings']
    name = 'initialize_board_entry_'
    require(len(binds) == 33 and definitions[name] == (1, start + 28), 'Board initializer layout')
    local, calls, data = [], [], Counter()
    for f in binds:
        target = f['target']
        if 'segment' in target:
            require(not f['relative'] and f['object'] == 1 and target['segment'] == 1
                    and f['inferred_base'] == start, 'Palette reference outside initializer')
            local.append((f['site'], f['addend']))
        elif f['relative']:
            calls.append((target['external'], f['addend']))
        else:
            require(f['object'] == 2, 'Board initializer DATA binding')
            data[target['external'], f['addend']] += 1
    require(sorted(local) == [(0, 321), (4, 347), (8, 373), (12, 399), (16, 422),
                              (20, 445), (24, 468), (317, 0)], 'Palette switch targets')
    require(calls == [('insertsprite_', 0), ('makepalookup_', 0)], 'Initializer engine calls')
    expected = Counter({('_' + symbol, 0): 1 for symbol in BOARD_ENTRY_NAMES.values()})
    expected['_player_sprite', 0] = 5
    expected['_show2dsprite', 0] = 2
    expected['_board_player_palette', 0] = 2
    expected['_board_player_palette', 191] = 7
    require(data == expected, 'Player and palette bindings')
    engine, = (item for item in scan['inputs'] if Path(item['path']).name == 'engine.obj')
    exports = {p['name'].casefold() for p in engine['matches'][0]['publics'] if not p['local']}
    for symbol in ('_sprite', '_show2dsprite', 'insertsprite_', 'makepalookup_'):
        require(symbol in exports and definitions[symbol] == references[symbol],
                f'Initializer does not use the engine provider for {symbol}')
    if 'destload.obj' in positions:
        callers = [f for f in positions['destload.obj']['bindings']
                   if f['target'].get('external') == name]
        require(len(callers) == 1 and callers[0]['relative'] and not callers[0]['addend']
                and references[name] == definitions[name], 'Destination initializer call')
    return dict(entry_offset=28, local_pointers=sorted(local), data_operands=sum(data.values()),
                engine_calls=[s for s, _ in calls])


def check_board_visibility(scan, positions, definitions, references):
    """Cross-check the traversal, timer, engine and shared BSS after linking."""
    pos = positions['boardfin.obj']
    name = 'finalize_board_state_'
    require(definitions[name] == (1, pos['offset']), 'Board visibility entry')
    sibling, = pos['companions']
    size = sibling['segment']['size']
    require(sibling['status'] == 'virtual_reservation' and sibling['object'] == 2
            and size == 2754, 'Board buffers must stay uninitialized')
    start = sibling['offset']
    arrays = {'_floor_pan_sectors': 0, '_drag_sectors': 128, '_board_sector_queue': 160, '_packet': 2208}
    for key, offset in arrays.items():
        require(definitions[key] == (2, start + offset), f'Board storage order for {key}')
    require(references['_packet'] == definitions['_packet']
            and any(f['target'].get('external') == '_packet' for f in positions['tick.obj']['bindings']),
            'Timer packet disagrees with the visibility queue layout')
    fields, calls = Counter(), []
    for fix in pos['bindings']:
        symbol = fix['target']['external']
        if fix['relative']:
            calls.append((symbol, fix['addend']))
        else:
            require(fix['object'] == 2, f'Board visibility DATA target for {symbol}')
            fields[symbol, fix['addend']] += 1
    require(calls == [('loadtile_', 0)] * 6 and sum(fields.values()) == 38, 'Tile calls or DATA count')
    require(fields['_player_sprite', 0] == 1 and fields['_board_sector_queue', 0] == 2
            and fields['_board_sector_queue', -2] == 1, 'Sprite or sector queue references')
    engine, = (item for item in scan['inputs'] if Path(item['path']).name == 'engine.obj')
    exports = {p['name'].casefold() for p in engine['matches'][0]['publics'] if not p['local']}
    providers = {symbol for symbol, _ in fields} - {'_player_sprite', '_board_sector_queue'}
    require(providers == {'_numsectors', '_show2dsector', '_show2dwall', '_show2dsprite',
                          '_automapping', '_sector', '_wall', '_waloff'}, 'Board engine fields')
    for symbol in providers | {'loadtile_'}:
        require(symbol in exports and definitions[symbol] == references[symbol],
                f'Board visibility engine provider for {symbol}')
    for symbol in ('_show2dsector', '_show2dwall', '_show2dsprite'):
        require(fields[symbol, -1] == 1, f'Bitmap loop displacement for {symbol}')
    if 'boardset.obj' in positions:
        callers = [f for f in positions['boardset.obj']['bindings'] if f['target'].get('external') == name]
        require(len(callers) == 1 and callers[0]['relative'] and not callers[0]['addend']
                and references[name] == definitions[name], 'Board visibility caller')
        for loader in ('boardset.obj', 'destload.obj'):
            used = {f['target'].get('external') for f in positions[loader]['bindings']}
            require({'_floor_pan_sectors', '_drag_sectors'} <= used, f'Board lists in {loader}')
    return dict(buffer_bytes=size, offsets=arrays, engine_calls=len(calls), data_operands=sum(fields.values()))


def check_input_calls(code):
    """Match complete call order, including the packet reader in both images."""
    expected = {
        'tick.obj': ['receive_packets_', 'getoutputcirclesize_', 'collect_input_', 'sendpacket_',
                     'snapshot_input_', 'sendpacket_'],
        'input.obj': ['getmousevalues_', 'scale_mouse_', 'setbrightness_'],
        'snapshot.obj': [],
        'mscale.obj': ['__CHP', '__CHP'],
        'rx.obj': ['getpacket_', 'snapshot_input_', 'sendpacket_', 'rand_'],
    }
    for key, names in expected.items():
        calls = [(p['target'].get('external'), p['addend']) for p in code[key]['bindings'] if p['relative']]
        require(calls == [(name, 0) for name in names], f'Wrong input call sequence for {key}')


def patrol_tables(d, rekit, path, link_map, scan, code):
    """Resolve every shared actor-state field and check the calls from each patrol."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from verify_actor_initial_state import PUBLICS, SIZE, verify

    table = scalar_table(d, rekit, path, link_map, 'actstate.obj', SIZE, paired=scan, count=len(PUBLICS))
    require(table['publics'] == {name: table['offset'] + delta for name, delta in PUBLICS},
            'Actor state layout')
    if not link_map:
        check = verify(path.read_bytes(), (d / table['object']).read_bytes())
        require(int(check['ds_offset'], 16) == table['offset'], 'Wrong actor state placement')

    used = table_consumers(scan, code, table)
    expected = {'actmove.obj': [('_advance_clock', 0)]}
    if link_map:
        for name, count in (('close', 2), ('ranged', 3), ('walk', 2), ('pursuit', 2)):
            expected[name + '.obj'] = [('_advance_clock', 0)] * count
    for key, (_, mode) in PATROL_UNITS.items():
        fields = [('_advance_clock', 0)]
        if mode in (3, 6):
            fields.extend([('_patrol_points', 0), ('_patrol_points', 4)])
        expected[key + '.obj'] = fields + [('_player_action', 0)]
    for name, pos in code.items():
        fields, moves = [], 0
        for fix in pos['bindings']:
            symbol = fix['target'].get('external')
            if symbol in table['publics']:
                require(not fix['relative'] and fix['site'] in used[symbol][name]
                        and fix['inferred_base'] == table['publics'][symbol], f'{name} actor field')
                fields.append((symbol, fix['addend']))
            if symbol == 'move_actor_':
                require(fix['relative'] and not fix['addend'], f'{name} movement call')
                moves += 1
        require(fields == expected.get(name, []), f'{name} actor state references')
        caller = Path(name).stem in PATROL_UNITS or name in ('ranged.obj', 'pursuit.obj')
        require(moves == int(caller), f'{name} movement call count')
    require(not scan['correlations']['data_aliases'], 'Unresolved actor storage aliases')
    return dict(table, consumers=used)


def blast_providers(d, rekit, path, link_map, scan, code):
    """Trace the four float operands and all three conversion calls to their providers."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from verify_nearby_force_constants import SIZE, SYMBOLS, extract, verify

    table = scalar_table(d, rekit, path, link_map, 'forcecon.obj', SIZE, paired=scan, count=len(SYMBOLS))
    require(table['publics'] == {name: table['offset'] + delta for name, delta in SYMBOLS},
            'Force constant layout')
    blob = (d / table['object']).read_bytes()
    if link_map:
        extract(blob)
        caller, = (f for f in code['movphys.obj']['bindings']
                   if f['target'].get('external') == 'apply_sprite_blast_')
        require(caller['relative'] and not caller['addend'] and caller['object'] == 1
                and caller['offset'] == code['blast.obj']['offset'], 'Wrong motion target')
    else:
        check = verify(path, blob)
        require(int(check['data_object_offset'], 16) == table['offset'], 'Wrong force DATA placement')

    used = table_consumers(scan, code, table)
    fixes = code['blast.obj']['bindings']
    require(len(fixes) == 38 and sum(f['relative'] for f in fixes) == 14, 'Unexpected blast fixups')
    for symbol, offset in table['publics'].items():
        field, = (f for f in fixes if f['target'].get('external') == symbol)
        require(not field['relative'] and not field['addend'] and field['object'] == 2
                and field['offset'] == offset and used[symbol] == {'blast.obj': [field['site']]},
                f'Wrong force operand {symbol}')

    options = ['--wlink-map', link_map, '--fold-case'] if link_map else []
    math = report(rekit, 'omf-candidates', path, d / 'math387r.lib', '--segment', '_TEXT', *options)
    member, = (m for m in math['inputs'][0]['matches'] if m['member']['name'] == 'fchop')
    place, = member['placements']
    public, = member['publics']
    require(public['name'] == '__CHP' and public['offset'] == 0 and not public['local']
            and member['literal_bytes'] == member['segment']['size'] == 29 and not place['bindings']
            and (not link_map or place['wlink']['supported']), 'Unconfirmed x87 conversion helper')
    calls = [f for f in fixes if f['target'].get('external') == '__CHP']
    require(len(calls) == 3 and all(f['relative'] and not f['addend'] and f['object'] == 1
                                    and f['offset'] == place['offset'] for f in calls), 'Wrong __CHP calls')
    return dict(constants=dict(table, consumers=used),
                fchop=dict(sha256=member['sha256'], ordinal=member['member']['ordinal'], code_bytes=29,
                           code_address=place['address'], sites=[f['site'] for f in calls]))


def interaction_tables(d, rekit, path, link_map, scan, code, rows):
    """Confirm the gameplay tick, loop, interpolation and sprite view share configuration storage."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from verify_interaction_configuration import CONSUMERS, PUBLICS, SIZE, check_consumer, verify

    table = scalar_table(d, rekit, path, link_map, 'cfgdata.obj', SIZE, paired=scan, count=len(PUBLICS))
    require(table['publics'] == {name: table['offset'] + delta for name, delta in PUBLICS},
            'Interaction DATA layout')
    if not link_map:
        check = verify(path.read_bytes(), (d / table['object']).read_bytes())
        require(int(check['ds_offset'], 16) == table['offset'], 'Wrong configuration DATA placement')
    for key, size in [('sprview.obj', 895), ('procfram.obj', 732)]:
        require((rows[key]['code_bytes'], rows[key]['references']) == (size, 70), f'{key} extent or fixups')
    expected = {}
    for unit in ('faketick', 'procfram', 'sprview', 'interp'):
        name = 'tick.obj' if unit == 'faketick' else unit + '.obj'
        check_consumer(unit, (d / name).read_bytes())
        expected[name] = Counter(symbol for symbol, _ in CONSUMERS[unit])
    expected['frameprf.obj'] = Counter(_timer_enabled=2, _viewed_player=1, _input_clock=1)
    if link_map:
        common = Counter(_board_state_3d02=1, _input_mode=1, _event_write_index=1,
                         _received_write_index=1, _event_read_index=1, _numinterpolations=1)
        expected['destload.obj'] = common
        expected['boardset.obj'] = common + Counter(_numinterpolations=1, _last_tick=1,
                                                   _input_clock=1, _startofdynamicinterpolations=1)
    used = table_consumers(scan, code, table)
    actual = {}
    for symbol, modules in used.items():
        for name, sites in modules.items():
            actual.setdefault(name, Counter())[symbol] = len(sites)
    require(actual == expected, 'Configuration DATA consumers')
    require(not scan['correlations']['data_aliases'], 'Unresolved storage aliases')
    return dict(table, consumers=used)


def terminal_tables(d, rekit, path, link_map, scan, code, rows):
    """Cross-check independently placed DATA, including the animation count shared by board saving."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from verify_terminal_defaults import CONSUMERS, PUBLICS, SIZE, check_consumer, verify

    table = scalar_table(d, rekit, path, link_map, 'termdata.obj', SIZE, paired=scan, count=len(PUBLICS))
    expected = {name: table['offset'] + delta for name, delta in PUBLICS}
    require(table['publics'] == expected, 'Terminal DATA layout')
    if not link_map:
        check = verify(path.read_bytes(), (d / table['object']).read_bytes())
        require(int(check['ds_offset'], 16) == table['offset'], 'Wrong terminal DATA placement')
    for unit in CONSUMERS:
        check_consumer(unit, (d / f'{unit}.obj').read_bytes())

    # The two table consumers and the adjacent spawn/teleport pair keep
    # their original order even though the two pairs move independently.
    for left, right in (('telterm.obj', 'savboard.obj'), ('spawnpos.obj', 'telepdst.obj')):
        require(rows[left]['code_address'] + rows[left]['code_bytes'] == rows[right]['code_address'],
                f'Unexpected gap between {left} and {right}')
    extents = {'telterm.obj': (334, 29), 'savboard.obj': (349, 33),
               'spawnpos.obj': (507, 18), 'telepdst.obj': (501, 26)}
    for name, layout in extents.items():
        require((rows[name]['code_bytes'], rows[name]['references']) == layout, f'{name} extent or fixups')
    used = table_consumers(scan, code, table)
    users = {'savboard.obj': 1}
    if link_map:
        users.update({'boardset.obj': 1, 'destload.obj': 1})
    require({name: {k: len(v) for k, v in calls.items()} for name, calls in used.items()} ==
            {'_animatecnt': users, '_teleport_terminals': {'telterm.obj': 6}}, 'Terminal DATA consumers')
    return dict(table, consumers=used)


def measured(d, rekit, path, link_map=None, *, doors=False, actors=False, pickups=False, boards=False,
             motion=False, frames=False, sequences=False, teleports=False, sprite_view=False, patrols=False, blast=False, inputs=False, board_entry=False):
    actors = actors or patrols
    sprite_view = sprite_view or blast
    teleports = teleports or sprite_view
    sequences = sequences or teleports
    frames = frames or sequences
    motion = motion or frames
    boards = boards or motion or board_entry
    game = ['tick.obj']
    if inputs:
        game.extend(key + '.obj' for key in INPUT_MODULES if key != 'mdefault')
    if doors:
        # Check the default sector object separately against Fate. A stack
        # discrepancy is not a complete historical object match.
        game.extend(key + '.obj' for key in DOOR_MODULES if key != 'door' or link_map is not None)
    if actors:
        game.extend(key + '.obj' for key in ACTOR_MODULES if key == 'disp' or link_map is not None)
    if patrols:
        game.extend(key + '.obj' for key in PATROL_MODULES)
    if pickups or boards:
        game.extend(key + '.obj' for key in PICKUP_MODULES)
    if boards:
        game.extend(key + '.obj' for key in BOARD_MODULES
                    if link_map is not None or key not in ('boardset', 'destload'))
    if motion:
        game.extend(key + '.obj' for key in MOTION_MODULES if link_map is not None or key == 'event')
    if frames:
        game.append('wanim.obj')
    if sequences:
        game.extend(key + '.obj' for key in SEQUENCE_MODULES if link_map is not None or key != 'startseq')
    if teleports:
        game.extend(key + '.obj' for key in TELEPORT_MODULES)
    if sprite_view:
        game.extend(key + '.obj' for key in VIEW_MODULES)
    if blast:
        game.append('blast.obj')
    if board_entry:
        game.extend(('boardent.obj', 'boardfin.obj'))
    modules = (*game, *BUILD)
    scan_options = ['--wlink-map', link_map] if link_map is not None else []
    if inputs:
        scan_options.extend(['--with-data', '2', d / 'mdefault.obj', '--peer-data'])
    if (blast or inputs or board_entry) and link_map is not None:
        scan_options.append('--require-clean-map')
    if teleports:
        for name in ('termdata.obj', 'seqtexts.obj', 'framedat.obj'):
            scan_options.extend(['--with-data', '2', d / name])
    if sprite_view:
        scan_options.extend(['--with-data', '2', d / 'cfgdata.obj'])
    if blast:
        # The compiler creates an empty CONST before this populated CONST.
        scan_options.extend(['--with-data-segment', '2', '5', d / 'forcecon.obj'])
    if patrols:
        scan_options.extend(['--with-data', '2', d / 'actstate.obj'])
    scan = report(rekit, 'omf-candidates', path, *(d / key for key in modules),
                  '--companions', '--fold-case', *scan_options)
    require(not scan['correlations']['conflicts'] and not scan['correlations']['competing_starts'],
            'Conflicting Build symbols or placements')
    definitions, references, rows, positions = {}, {}, {}, {}
    code = data = virtual = 0
    paired = scan if teleports else None
    tables = 5 if blast else 4 if sprite_view else 3 if teleports else int(patrols or inputs)
    require(len(scan['inputs']) == len(modules) + tables, 'Unexpected input count')
    for key, source in zip(modules, scan['inputs'][:len(modules)], strict=True):
        require(len(source['matches']) == 1, f'{key} CODE not found')
        match, = source['matches']
        pos, = match['placements']
        positions[key] = pos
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
        if key == 'itemsel.obj':
            addends = [f['addend'] for f in pos['bindings']
                       if f['target'].get('external') == '_text_archive_record']
            require(sorted(addends) == [0, 0, 4], 'Expected message view at record + 4')
        if boards and key in ('boardset.obj', 'destload.obj'):
            loads = sum(f['target'].get('external') == 'loadboard_' and f['relative']
                        for f in pos['bindings'])
            require(loads == (1 if key == 'boardset.obj' else 2), f'{key} engine map calls')
            backwards = Counter(f['addend'] for f in pos['bindings'] if f['addend'] < 0)
            require(backwards == ({} if key == 'boardset.obj' else {-4: 9, -2: 7}),
                    f'{key} player array displacements')
        rows[key] = dict(sha256=match['sha256'], code_address=pos['address'], code_bytes=unit['size'],
                         references=len(pos['bindings']), companions=pos['companions'])
        if key == 'wanim.obj':
            rows[key]['tables'] = frame_tables(d, rekit, path, link_map, pos, paired=paired)
    expected_bss = 1107510 + (2754 if board_entry else 0)
    # The text archive and map selection strings now travel with their
    # CODE objects. Both sets must resolve at the two verified placements.
    stored = 2688
    if pickups or boards:
        for name, size in (('itemsel.obj', 76), ('frameprf.obj', 10)):
            constants, = [s for s in rows[name]['companions'] if s['segment']['name'] == 'CONST']
            require(constants['segment']['size'] == size, f'{name} constants changed')
            stored += size
    require((code, data, virtual) == (132731, stored, expected_bss), 'Unexpected combined coverage')
    totals = (457, 435)
    if inputs:
        totals = (461, 526)
        game_bytes, records = 5550, 7765
        require(sum(rows[key]['code_bytes'] for key in game) == game_bytes, 'Input game coverage')
        require(sum(row['references'] for row in rows.values()) == records, 'Input fixup count')
        check_input_calls(positions)
        rows['mscale.obj']['tables'] = check_input_tables(d, rekit, path, link_map, scan, positions)
    if doors:
        totals = (463, 461) if link_map is not None else (462, 446)
    if actors:
        totals = (462, 496) if link_map is not None else (458, 461)
    if patrols:
        totals = (470, 501) if link_map else (466, 478)
        game_bytes, records = (21627, 8886) if link_map else (13594, 8356)
        require(sum(rows[key]['code_bytes'] for key in game) == game_bytes, 'Patrol game coverage')
        require(sum(row['references'] for row in rows.values()) == records, 'Patrol fixup count')
        rows['actmove.obj']['tables'] = patrol_tables(d, rekit, path, link_map, scan, positions)
        names = ('zero', 'one', 'two', 'three', 'four', 'five', 'six')
        calls = [fix['target'].get('external') for fix in positions['disp.obj']['bindings']
                 if fix['relative'] and not fix['addend']]
        providers = {'actmove': 'move_actor_'}
        for key, (profile, mode) in PATROL_UNITS.items():
            symbol = f'profile_{names[profile]}_mode_{names[mode]}_'
            require(calls.count(symbol) == 1, f'Missing or duplicate dispatcher call to {symbol}')
            providers[key] = symbol
        for key, symbol in providers.items():
            entry = rows[key + '.obj']['code_address'] - scan['base']
            require(definitions[symbol] == references[symbol] == (1, entry), f'Wrong actor provider {symbol}')
    if pickups:
        totals = (479, 529)
        require(sum(rows[key]['code_bytes'] for key in game) == 5226, 'Unexpected game coverage')
        require(sum(row['references'] for row in rows.values()) == 7670, 'Pickup fixup count')
    if boards and not motion:
        totals = (485, 628) if link_map is not None else (483, 539)
        game_bytes, records = (11960, 8255) if link_map is not None else (5499, 7699)
        if board_entry:
            totals = (491, 631) if link_map is not None else (489, 545)
            game_bytes += 541 + 723
            records += 33 + 44
            rows['boardfin.obj']['visibility'] = check_board_visibility(scan, positions, definitions, references)
            rows['boardent.obj']['initializer'] = check_board_entry(scan, positions, definitions, references)
        require(sum(rows[key]['code_bytes'] for key in game) == game_bytes, 'Board game coverage')
        require(sum(row['references'] for row in rows.values()) == records, 'Board fixup count')
        if link_map is not None:
            # ENGINE.OBJ publishes the loader. Verify both game objects use it.
            require(definitions['loadboard_'] == references['loadboard_'], 'Wrong map loader provider')
    if motion:
        totals = (489, 647) if link_map is not None else (484, 541)
        game_bytes, records = (16572, 8492) if link_map is not None else (5580, 7709)
        if frames:
            totals = (490, 661) if link_map is not None else (485, 557)
            game_bytes += 1307
            records += 120
            if link_map is not None:
                require(definitions['fire_player_projectile_'] == references['fire_player_projectile_'],
                        'Wrong animation callback provider')
        if sequences:
            totals = (494, 667) if link_map is not None else (488, 561)
            game_bytes, records = (37309, 10660) if link_map is not None else (25292, 9812)
            rows['add.obj']['messages'] = sequence_tables(d, rekit, path, link_map, positions, paired=paired)
            if link_map is not None:
                for name in ('start_sequence_', 'add_listed_sprite_', 'remove_listed_sprite_',
                             '_sprite', '_sector', '_tilesizy'):
                    require(definitions[name] == references[name], f'Wrong sequence provider {name}')
                starter = rows['startseq.obj']
                require(starter['code_bytes'] == 1025 and starter['references'] == 65
                        and starter['code_address'] + 1025 == rows['advance.obj']['code_address'],
                        'Unexpected sequence starter layout')
        if teleports:
            totals = (498, 689) if link_map is not None else (492, 592)
            game_bytes += 1691
            records += 106
            rows['telterm.obj']['tables'] = terminal_tables(d, rekit, path, link_map, scan, positions, rows)
            for symbol in ('saveboard_', 'deletesprite_', 'krand_', 'inside_', 'pushmove_', '_wall', '_sector',
                           'updatesector_', 'getangle_', 'report_game_error_'):
                require(definitions[symbol] == references[symbol], f'Wrong teleport provider {symbol}')
        if sprite_view:
            totals = (500, 702) if link_map is not None else (494, 615)
            game_bytes += 1627
            records += 140
            rows['procfram.obj']['tables'] = interaction_tables(d, rekit, path, link_map, scan, positions, rows)
            for symbol in ('process_gameplay_frame_', 'updateinterpolations_', '_numplayers', '_sprite',
                           '_tsprite', '_sector', '_spritesortcnt', '_picanm', 'getangle_'):
                require(definitions[symbol] == references[symbol], f'Wrong gameplay provider {symbol}')
        if blast:
            totals = (501, 707) if link_map is not None else (495, 626)
            game_bytes += 532
            records += 38
            require(rows['blast.obj']['code_bytes'] == 532, 'Unexpected blast size')
            rows['blast.obj']['providers'] = blast_providers(d, rekit, path, link_map, scan, positions)
            for symbol in ('ksqrt_', '_sprite', '_headspritestat', '_nextspritestat',
                           'adjust_status_value_', 'add_listed_sprite_'):
                require(definitions[symbol] == references[symbol], f'Wrong blast provider {symbol}')
            if link_map:
                for symbol in ('apply_sprite_blast_', 'start_sequence_'):
                    require(definitions[symbol] == references[symbol], f'Wrong blast call {symbol}')
        require(sum(rows[key]['code_bytes'] for key in game) == game_bytes, 'Motion game coverage')
        require(sum(row['references'] for row in rows.values()) == records, 'Motion fixup count')
        if link_map is not None:
            for name in ('loadboard_', 'hitscan_', 'updatesector_', 'ksqrt_', 'insertsprite_',
                         'clipmove_', 'getangle_', 'changespritesect_', 'getzrange_', '_show2dsprite',
                         'append_sprite_event_', 'report_game_error_', 'adjust_status_value_'):
                require(definitions[name] == references[name], f'Wrong motion provider {name}')
        else:
            from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
            require(definitions['_show2dsprite'] == (2, DATA_OFFSETS['_sprite_visibility']),
                    'Wrong engine visibility bitmap')
            require(rows['event.obj']['code_address'] == FUNCTION_ADDRESSES['append_sprite_event_'],
                    'Wrong event producer')
    require((len(definitions), len(references)) == totals, 'Unexpected symbol totals')
    for symbol in definitions.keys() & references.keys():
        require(definitions[symbol] == references[symbol], f'Wrong internal target {symbol}')
    if link_map is not None:
        proof = scan['wlink_map']
        require(not proof['unsupported_inputs'] and proof['supported_placements'] == len(scan['inputs'])
                and proof['public_names'] == totals[0] + (63 if blast else 59 if sprite_view else 31 if teleports else 13 if patrols else 2 if inputs else 0)
                and proof['referenced_names'] == totals[1], 'WLINK map evidence')
        if actors:
            require(definitions['_palette'][1] + 768 == definitions['_sector'][1], 'Palette/sector adjacency')
            if not patrols:
                require(sum(row['references'] for row in rows.values()) == 7979, 'Actor fixup count')
    else:
        outside = {k: v for k, v in references.items() if k not in definitions}
        check_other_symbols(d, rekit, path, scan['base'], outside,
                            doors=doors, actors=actors, pickups=pickups, boards=boards,
                            motion=motion, frames=frames, sequences=sequences, teleports=teleports,
                            sprite_view=sprite_view, patrols=patrols, blast=blast, inputs=inputs, board_entry=board_entry)
    print(f'{path.name}: {code} Build CODE, {data} stored DATA, {virtual} virtual BSS, '
          f'{len(definitions)} public definitions, {len(references)} referenced names')
    return rows


def check_other_symbols(d, rekit, path, code_base, outside, *, doors=False, actors=False, pickups=False, boards=False,
                        motion=False, frames=False, sequences=False, teleports=False, sprite_view=False, patrols=False, blast=False, inputs=False, board_entry=False):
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
    external_count = (132 if inputs else 213 if blast else 204 if sprite_view else 183 if teleports else
                      155 if sequences else 151 if frames else 135 if motion else 136 if board_entry else
                      133 if boards else 123 if pickups else 81 if patrols else 73 if actors else 57 if doors else 47)
    require(len(outside) == external_count, 'Unexpected external names')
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


def check_layouts(d, rekit, reference, linked, modules, extra_data=None, *, aliases=None, prefixes=None):
    """Compare external targets for complete objects with differing layouts."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from check_start_hook import DS
    from le_fixups import read_le_fixups
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

    original = reference.read_bytes()
    fields = read_le_fixups(original)['pointers']
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    files = [d / key for key in modules]
    outcome = {}
    negative = report(rekit, 'omf-candidates', reference, *files)
    require(not any(source['matches'] for source in negative['inputs']), 'Recheck complete object layout')
    actual = report(rekit, 'omf-candidates', d / 'engine.exe', *files)
    for key, source in zip(modules, actual['inputs'], strict=True):
        start, size, data_count, call_count = modules[key]
        match, = source['matches']
        place, = match['placements']
        require(match['sha256'] == linked[key]['sha256'], f'{key} drift')
        prefix = (prefixes or {}).get(key, 0)
        data, calls, local = [], [], []
        for fix in sorted(place['bindings'], key=lambda x: x['site']):
            if 'segment' in fix['target']:
                require(prefix and not fix['relative'] and fix['object'] == 1 and
                        fix['target']['segment'] == match['segment']['segment'] and
                        fix['inferred_base'] == place['offset'], f'{key} local binding')
                local.append((fix['site'], fix['addend']))
                continue
            symbol = fix['target']['external']
            symbol = (aliases or {}).get(symbol, symbol)
            if fix['relative']:
                calls.append(FUNCTION_ADDRESSES[symbol] + fix['addend'])
            else:
                data.append(DS + DATA_OFFSETS[symbol] + fix['addend'])
        code = original[0x25600 + start:0x25600 + start + size]
        target_calls = [int(args, 0) for _, _, op, args in md.disasm_lite(code, start) if op == 'call']
        sites = list(fields.between(start - prefix, start + size))
        targets = [target for _, target in sites if target >= DS]
        expected = [(site - start + prefix, target - start + prefix)
                    for site, target in sites if target < DS]
        require(local == expected, f'{key} local code pointers')
        require(len(calls) == call_count and calls == target_calls, f'{key} call sequence')
        required = Counter(targets)
        if extra_data and key in extra_data:
            required.update(extra_data[key])
        require(len(data) == data_count and Counter(data) == required, f'{key} data references')
        outcome[key] = dict(bytes_equal=False, original_bytes=size + prefix,
                            compiled_bytes=linked[key]['code_bytes'],
                            data_target_multiset=data_count, ordered_calls=call_count)
        if prefix:
            outcome[key]['local_code_refs'] = len(local)
    return outcome


def check_boards(d, rekit, reference, linked):
    """Use the Fate comparison only after WLINK has produced its own LE image."""
    import board_loader
    import board_setup
    from check_start_hook import DS
    from verify_c_leaf import DATA_OFFSETS, bind_leaf_details, FUNCTION_ADDRESSES

    modules = {'boardset.obj': (board_setup.ENTRY, board_setup.LENGTH, 243, 26),
               'destload.obj': (board_loader.ENTRY, board_loader.LENGTH, 260, 27)}
    reload = DS + DATA_OFFSETS['_rotating_sector_count']
    outcome = check_layouts(d, rekit, reference, linked, modules, {'destload.obj': [reload]})
    for unit, layout in (('boardset', board_setup), ('destload', board_loader)):
        key = unit + '.obj'
        # Watcom 10.0a and 10.5 have different object headers. Verify the
        # full code and symbolic records against the pinned source context.
        public, size, _ = layout.PUBLICS[unit]
        body, refs = bind_leaf_details((d / key).read_bytes(), public, DATA_OFFSETS,
                                       address=layout.ENTRY, functions=FUNCTION_ADDRESSES)
        require(len(body) == size and len(refs) == modules[key][2], f'{key} compiler output')
        outcome[key]['extra_data_targets'] = [reload] if unit == 'destload' else []
    print('Both board loaders call ENGINE.OBJ. Their layout differs. Destination reloads one count.')
    return outcome


def check_motion(d, rekit, reference, linked):
    """Check 10.0a against complete 10.5 contexts after the independent link."""
    import actor_projectile as actor
    import moving_sprite_motion as physics
    import player_projectile as player
    from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, context_record_digest,
                               context_records, parsed_leaf_object)

    aliases = {}
    for local, shared in {**MOTION_NAMES, **EVENT_NAMES}.items():
        event = local in EVENT_NAMES
        if local + '_' in FUNCTION_ADDRESSES:
            symbols = FUNCTION_ADDRESSES
            local, shared = local + '_', shared + '_'
        else:
            symbols = DATA_OFFSETS
            local, shared = '_' + local, '_' + shared
        if shared != '_show2dsprite':
            require(symbols[local] == symbols[shared], f'Conflicting motion alias {shared}')
        # measured() independently checks show2dsprite against ENGINE.OBJ.
        if not event:
            aliases[shared] = local

    modules = {'playproj.obj': (player.ENTRY, player.LENGTH, 40, 14),
               'actshot.obj': (actor.ENTRY, actor.LENGTH, 55, 20),
               'movphys.obj': (physics.ENTRY, physics.LENGTH, 80, 11)}
    outcome = check_layouts(d, rekit, reference, linked, modules,
                            aliases=aliases, prefixes={'actshot.obj': actor.SIZE})
    for key, layout in zip(modules, (player, actor, physics), strict=True):
        public, size, digest = layout.PUBLICS[Path(key).stem]
        prefix = actor.SIZE if layout is actor else 0
        blob = (d / key).read_bytes()
        segments, publics, externals, groups, fixups = parsed_leaf_object(blob)
        require(publics == ((1, prefix, public),), f'{key} public layout')
        code = segments[1]['data']
        require(len(code) == size + prefix and sha(code[prefix:]) == digest, f'{key} code drift')
        if prefix:
            require(sha(code[:prefix]) == actor.PREFIXES[public], 'Actor switch table drift')
        names = [aliases.get(name, name) for name in externals]
        records = context_records(names, groups, fixups)
        require(context_record_digest(records) == layout.RECORDS[public], f'{key} FIXUPP drift')
        outcome[key]['matches_compiler_context'] = True
    print('Three complete compiler contexts agree. Seven local switch targets and 45 calls agree.')
    return outcome


def check_sequences(d, rekit, reference, linked):
    """Compare the nonmatching 10.0a sequence starter after linking."""
    from check_start_hook import DS
    from check_start_sequence import ADDRESS, SIZE
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

    for names in SEQUENCE_NAMES.values():
        for local, shared in names.items():
            if local + '_' in FUNCTION_ADDRESSES:
                require(FUNCTION_ADDRESSES[local + '_'] == FUNCTION_ADDRESSES[shared + '_'],
                        f'Conflicting sequence callback {shared}')
            else:
                require(DATA_OFFSETS['_' + local] == DATA_OFFSETS['_' + shared],
                        f'Conflicting sequence data {shared}')
    flags = DS + DATA_OFFSETS['_sprite'] + 12
    outcome = check_layouts(d, rekit, reference, linked, {'startseq.obj': (ADDRESS, SIZE, 51, 14)},
                            extra_data={'startseq.obj': [flags]})
    outcome['startseq.obj']['extra_data_targets'] = [flags]
    print('Sequence starter differs in layout. All 14 calls agree. One extra sprite flag reference.')
    return outcome


def check_actors(d, rekit, reference, linked):
    """Post-link comparison of the nonmatching complete compiler outputs."""
    from actor_profile_one import BASE, SIZE
    import actor_profile_one_ranged as first
    import actor_profile_two_ranged as second
    import actor_profile_two_movement as movement
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details

    modules = {'close.obj': (BASE, SIZE, 156, 23),
               'ranged.obj': (first.ENTRY, first.LENGTH, 89, 14),
               'walk.obj': (movement.ENTRY, movement.LENGTH, 132, 21),
               'pursuit.obj': (second.ENTRY, second.LENGTH, 83, 12)}
    outcome = check_layouts(d, rekit, reference, linked, modules)
    original = reference.read_bytes()
    for key, (start, size, data_count, _) in modules.items():
        code = original[0x25600 + start:0x25600 + start + size]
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


def runtime_providers(d, rekit, path, *, boards=False, motion=False):
    """The map identifies providers for this link only. Retain weak matches."""
    result = report(rekit, 'omf-candidates', path, d / 'clib3r.lib', '--segment', '_TEXT',
                    '--wlink-map', d / 'engine.map', '--fold-case')
    source, = result['inputs']
    require(source['sha256'] == sha((d / 'clib3r.lib').read_bytes()), 'Runtime library drift')
    hits, unresolved = [], {}
    for match in source['matches']:
        member = match['member']
        for place in match['placements']:
            evidence = place['wlink']
            if evidence['supported']:
                hits.append(dict(name=member['name'], ordinal=member['ordinal'], sha256=match['sha256'],
                                 code_address=place['address'], code_bytes=match['segment']['size']))
            else:
                unresolved[member['name']] = evidence['issues']
    expected = (63, 66) if motion else (58, 61) if boards else (57, 60)
    require((len(hits), source['counts']['placements']) == expected and
            set(unresolved) == {'cstrt386', 'noefgfmt', 'nomem'}, 'Recheck control runtime members')
    return dict(map=result['wlink_map'], library_sha256=source['sha256'], counts=source['counts'],
                corroborated=hits, unresolved=unresolved)


def verify(d, rekit, reference=None, doors=False, actors=False, pickups=False, boards=False,
           motion=False, frames=False, sequences=False, teleports=False, sprite_view=False, patrols=False, blast=False, inputs=False, board_entry=False):
    actors = actors or patrols
    sprite_view = sprite_view or blast
    teleports = teleports or sprite_view
    sequences = sequences or teleports
    frames = frames or sequences
    motion = motion or frames
    boards = boards or motion or board_entry
    image = d / 'engine.exe'
    summary = report(rekit, 'le-summary', image)
    records, digest = (6873, '464207c560bf888ee2429bf136000c3f358baf9d5ae16ad05652510c513a8264')
    if inputs:
        records, digest = (7713, '0067ee0a501fe4f13225b17df2eeaea74fb77664aead11e6060f1fc37c5d5a0b')
        require(summary['unique_sites'] == 7709 and image.stat().st_size == 250269, 'Input layout')
    if doors:
        records, digest = (7041, 'fc428a3f1e000d32bf36838f504e75e1bf4e400a84eea65fec7eb23c43b19be4')
    if actors:
        records, digest = (7360, 'ea0711625bb50ff5a7a4eedacfa49b691fc98c465a08f2dc1c2e9c9966014884')
    if patrols:
        records, digest = (8082, '20507898d08995a7f68963ceb5870f60e8f67d2c66a52bfde670cdb1b0fbd8ba')
        require(summary['unique_sites'] == 8077 and image.stat().st_size == 255365, 'Patrol layout')
    if pickups:
        records, digest = (7083, '9aca0bbbdaeaffea1be1eea5f069b41252412fdb67715987c04d9b763a7b6a57')
        require(summary['unique_sites'] == 7077 and image.stat().st_size == 228441, 'Pickups layout')
    if boards and not (motion or board_entry):
        records, digest = (7611, 'd2c9462baed6f2cc8c84c5e369bd7e2e1e15546df54c0fd6651ddedb706eee71')
        require(summary['unique_sites'] == 7608 and image.stat().st_size == 241753, 'Boards layout')
    if board_entry:
        records, digest = (7685, '9e3f8ceab6c2f0dd37dae2dbbe85fc8720c3ac6a741a57236279df9be75f2b41')
        require(summary['unique_sites'] == 7677 and image.stat().st_size == 242265, 'Board entry layout')
    if blast:
        records, digest = (10662, 'ca0e3fe76e0c85f7ff235433a40f7b9427032faa3ada083dcac6dcffc3ec5090')
        require(summary['unique_sites'] == 10652 and image.stat().st_size == 316239, 'Blast layout')
    elif sprite_view:
        records, digest = (10639, 'c2dc76b55140c78fb7fb62cb46abb3cf29224890e0cd41b8b063d05b4cc65e13')
        require(summary['unique_sites'] == 10628 and image.stat().st_size == 315711, 'Sprite view layout')
    elif teleports:
        records, digest = (10502, '14007e00816fc53c01d1b5511958af71eec4463d1f5ab1dc93251eaa177f5ee0')
        require(summary['unique_sites'] == 10495 and image.stat().st_size == 310823, 'Teleports layout')
    elif sequences:
        records, digest = (10423, 'a47130152e5b5b4b1e6485461ce5b5d40e33b8363235089cd5ceae90a89579b5')
        require(summary['unique_sites'] == 10410 and image.stat().st_size == 301839, 'Sequences layout')
    elif frames:
        records, digest = (8385, 'ba1ed046aef7a2e08984d1b406b332baf94efed9857a9ae486fea6f8fa3438c1')
        require(summary['unique_sites'] == 8379 and image.stat().st_size == 270735, 'Frames layout')
    elif motion:
        records, digest = (8264, '2ce03d3f02ab7554f98d65ae73baa9d87afab4ad428d6cf3c2e474314cca475f')
        require(summary['unique_sites'] == 8260 and image.stat().st_size == 264027, 'Motion layout')
    require(not summary['issues'] and summary['records'] == records, 'Unexpected control fixups')
    require(summary['sha256'] == digest, 'Unexpected control output')
    linked = measured(d, rekit, image, d / 'engine.map',
                      doors=doors, actors=actors, pickups=pickups, boards=boards,
                      motion=motion, frames=frames, sequences=sequences, teleports=teleports,
                      sprite_view=sprite_view, patrols=patrols, blast=blast, inputs=inputs, board_entry=board_entry)
    if doors:
        require(linked['door.obj']['references'] == 170, 'Unexpected door fixup count')
    audit = dict(control=summary, linked=linked)
    if pickups or boards:
        audit['control_runtime'] = runtime_providers(d, rekit, image, boards=boards, motion=motion)
    if reference:
        sys.path.insert(0, str(ROOT / 'tools'))
        from compare_exe import TARGET_SHA256
        require(sha(reference.read_bytes()) == TARGET_SHA256, 'Wrong comparison image')
        original = measured(d, rekit, reference, doors=doors, actors=actors, pickups=pickups,
                            boards=boards, motion=motion, frames=frames, sequences=sequences,
                            teleports=teleports, sprite_view=sprite_view, patrols=patrols, blast=blast, inputs=inputs, board_entry=board_entry)
        if inputs:
            require(original['mscale.obj']['tables']['sha256'] == linked['mscale.obj']['tables']['sha256'],
                    'Mouse defaults object drift')
        if boards:
            audit["board_comparison"] = check_boards(d, rekit, reference, linked)
        if board_entry:
            from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
            require(FUNCTION_ADDRESSES['initialize_board_entry_']
                    == original['boardent.obj']['code_address'] + 28, 'Board entry placement')
            for key, shared in BOARD_ENTRY_NAMES.items():
                require(DATA_OFFSETS['_' + key] == DATA_OFFSETS['_' + shared], f'Wrong alias {key}')
            info = original['boardfin.obj']['visibility']
            require(linked['boardfin.obj']['visibility'] == info and
                    original['boardfin.obj']['code_address'] == FUNCTION_ADDRESSES['finalize_board_state_'],
                    'Visibility binding drift')
            start = original['boardfin.obj']['companions'][0]['offset']
            for key, offset in info['offsets'].items():
                require(DATA_OFFSETS[key] == start + offset, f'Board buffer position for {key}')
            require(linked['boardent.obj']['initializer'] == original['boardent.obj']['initializer'],
                    'Initializer binding drift')
        if motion:
            audit["motion_comparison"] = check_motion(d, rekit, reference, linked)
        if sequences:
            audit["sequence_comparison"] = check_sequences(d, rekit, reference, linked)
            require(original['add.obj']['messages']['sha256'] == linked['add.obj']['messages']['sha256'],
                    'Diagnostic DATA object drift')
        if actors:
            audit["actor_comparison"] = check_actors(d, rekit, reference, linked)
        if patrols:
            require(original['actmove.obj']['tables']['sha256'] == linked['actmove.obj']['tables']['sha256'],
                    'Actor DATA object drift')
        if doors:
            audit['near_match'] = check_door(d, rekit, reference)
            require(linked['door.obj']['sha256'] == audit['near_match']['sha256'], 'Door object drift')
        for key in original:
            require(linked[key]['sha256'] == original[key]['sha256'], f'Member drift {key}')
        if frames:
            require(original['wanim.obj']['tables']['sha256'] == linked['wanim.obj']['tables']['sha256'],
                    'Frame DATA object drift')
        if teleports:
            require(original['telterm.obj']['tables']['sha256'] == linked['telterm.obj']['tables']['sha256'],
                    'Terminal DATA object drift')
        if sprite_view:
            require(original['procfram.obj']['tables']['sha256'] == linked['procfram.obj']['tables']['sha256'],
                    'Configuration DATA object drift')
        if blast:
            for name in ('constants', 'fchop'):
                require(original['blast.obj']['providers'][name]['sha256'] ==
                        linked['blast.obj']['providers'][name]['sha256'], f'Blast {name} drift')
        audit.update(target_sha256=TARGET_SHA256, reference=original)
    (d / 'build-comparison.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='ascii')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('watcom', type=Path)
    parser.add_argument('objects', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, help='Optional post-link comparison only')
    extra = parser.add_mutually_exclusive_group()
    extra.add_argument('--inputs', action='store_true',
                       help='Link the timer, keyboard and mouse input, snapshots and packet reader')
    extra.add_argument('--blast', action='store_true',
                       help='Include sprite blast, its four floats and the x87 runtime in the view control')
    extra.add_argument('--sprite-view', action='store_true',
                       help='Include gameplay frame processing, sprite view and shared interaction state')
    extra.add_argument('--teleports', action='store_true',
                       help='Include terminal and board saving, spawn, teleport destinations and their data')
    extra.add_argument('--sequences', action='store_true',
                       help='Extend the frame control with object sequences and diagnostic arrays')
    extra.add_argument('--frames', action='store_true',
                       help='Extend the motion control with animation CODE and its compiled tables')
    extra.add_argument('--motion', action='store_true',
                       help='Extend the board control with sprite setup, motion and event handling')
    extra.add_argument('--board-entry', action='store_true',
                       help='Link the board loaders with player initialization, visibility and shared buffers')
    extra.add_argument('--boards', action='store_true',
                       help='Link the pickup control, both map loaders, interpolation and pan registration')
    extra.add_argument('--pickups', action='store_true',
                       help='Also link inventory, text, frame and sprite record modules')
    extra.add_argument('--patrols', action='store_true',
                       help='Use actor movement, seven patrol functions and initialized actor state in the actor control')
    extra.add_argument('--actors', action='store_true',
                       help='Also compile the actor dispatcher and four behavior modules')
    extra.add_argument('--doors', action='store_true',
                       help='Also compile sector activation, animation and interpolation')
    args = parser.parse_args()
    modes = (args.doors, args.actors, args.pickups, args.boards, args.motion, args.frames,
             args.sequences, args.teleports, args.sprite_view, args.patrols, args.blast, args.inputs, args.board_entry)
    stage_dir = build(args.watcom, args.objects, *modes)
    verify(stage_dir, args.rekit, args.reference, *modes)
