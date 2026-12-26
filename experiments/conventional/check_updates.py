"""Verify WLINK's board updates, engine calls and initialized DATA. Never run the image."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import re
from pathlib import Path

import check_defaults
import check_runtime_io
from check_storage import check_data, data_scopes, signature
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
PLAYBACK = {
    'playrec': (475, 1, 40, 13, 0x2e350),
    'boardvp': (209, 1, 9, 7, 0x2e52b),
    'spawnpos': (507, 1, 15, 3, 0x2e5fc),
    'telepdst': (501, 1, 20, 6, 0x2e7f7),
    'telepspr': (182, 1, 7, 2, 0x2e9ec),
    'ripinit': (181, 1, 8, 2, 0x2eaa2),
    'ripflow': (855, 1, 37, 2, 0x2eb57),
}
SLOTS = {
    'loadslot': (5432, 1, 254, 244, 0x2f46b),
    'saveslot': (5409, 1, 253, 242, 0x309a3),
}
RECIPROCAL = {'krecip': (60, 1, 5, 0, 0x4ca6e)}
DIRECT = {
    **{k: v for k, v in check_defaults.UNITS.items() if k not in ('animstep', 'anim', 'prestep')},
    'inpsnap': (129, 1, 15, 0, 0x2d1bd),
    **ENTRY, **PLAYBACK, 'animstep': check_defaults.UNITS['animstep'], 'anim': check_defaults.UNITS['anim'],
    **INPUT, **SLOTS, 'prestep': check_defaults.UNITS['prestep'], **check_defaults.DIRECT,
    'frmtime': (145, 2, 7, 1, 0x4c036),
    'clbox': (235, 1, 2, 0, 0x4c0c7),
    'krand': (20, 1, 2, 0, 0x562e5),
    'inside': (189, 1, 6, 0, 0x4c88f),
    'getangle': (236, 1, 2, 0, 0x4c94c),
    'ksqrt': (54, 1, 2, 0, 0x4ca38),
    **RECIPROCAL,
    'sprlists': (1152, 9, 72, 17, 0x507e3),
    'updsect': (184, 1, 5, 3, 0x542c4),
    'randcrt': (58, 3, 1, 2, 0x602ca),
}
# DOS stub length, LE pages, fixups, cross-page pairs, host size, return block, image.
IMAGES = {
    CLIB105: (11392, 26, 6383, 3, 333, 0x23e20,
              '484c33d15c62ebbc9ef92373664836ea8a6592cbf669ea5f0addcdb809c4783e'),
    LEGACY: (10832, 26, 6387, 3, 339, 0x23e24,
             '1e56cdaa6ce6875633dfb59a2f5cdf98ac9b1d06ed5cc5b213e25b734bfdffa3'),
}
PROVIDERS = {
    CLIB105: """
        disable enable fwrite fread exit outp sprintf strlen cstrt386 strcat fopen
        fclose printf seterrno ioalloc qwrit errno flush fputc qread fgetc prtf crwd386 cmain386
        inirt386 seg386 tolower iob open allocfp fseek chktty stinit gtpid ftell lseek
        _clse nfree remove nmalloc iomode dosret flushall gtche itoa ltoa toupper
        stack386 cinit ___argc isatt umaskval set386 tell initfile ioexit memalloc
        heapmod unlnk grownear nmemneed amblksiz __stos minreal heapen sbrk386
        enterdb
    """,
    LEGACY: """
        disable enable fwrite fread exit outp sprintf strlen cstrt386 strcat fopen
        fclose printf seterrno ioalloc write flush fputc qread fgetc prtf crwd386 cmain386
        inirt386 seg386 tolower iob open allocfp fseek chktty stinit gtpid ftell lseek
        _clse nfree remove errno nmalloc iomode dosret stack386 stk386 qwrit flushall
        gtche itoa ltoa toupper cinit ___argc isatt umaskval set386 tell
        initfile ioexit memalloc heapmod unlnk grownear nmemneed amblksiz __stos
        minreal heapen sbrk386 enterdb
    """,
}
CODE_SIGNATURE = 'ff0116d9248dcd33cfe720a383930aaacbf6aaf45f440af0c84b1e9664d54e2f'
DATA_SIGNATURE = 'bb5e15df6e14b0e4fbcdadd1090ea06dc084077804cbc41798b5ae4cc6bccc49'
ALIAS_SIGNATURE = '082a97c6ff5b98328ba55dfef2f3234d37eb0c118b847e64700c78e21acee80a'
MESSAGE_SIGNATURE = '9d2acaec648d5e182066ab243bca34ac6557848950828bbc157800a707d094e0'
MESSAGES = {'vidmsgs': (696, 4, 0x1944)}
# Segment size, WLINK object 2 offset, demo object 2 offset.
DATA = {
    'animdefs': (13, 0x310, 0x12d84), 'framedat': (1076, 0x320, 0x127f4),
    'actstate': (2431, 0x754, 0x225d), 'svtext': (63, 0x10d4, 0x5dc),
    'sprdefs': (4112, 0x1114, 0x2bdc), 'cfgdata': (280, 0x2124, 0x3bec),
}


def check_slot_calls(fields):
    common = Counter({'sprintf_': 1, 'strcat_': 1, 'fopen_': 1, 'fclose_': 1, 'strlen_': 1})
    expected = {
        'loadslot': common + Counter({'fread_': 236, 'read_crusher_state_': 1, 'initialize_board_entry_': 2}),
        'saveslot': common + Counter({'fwrite_': 236, 'write_crusher_state_': 1}),
        'playrec': Counter('prepare_loaded_board_ initialize_board_entry_ reset_playback_timer_ '
                           'snapshot_playback_input_ process_playback_frame_ render_playback_frame_ '
                           'uninitmultiplayers_ shutdown_step_b_ shutdown_step_d_ shutdown_step_e_ '
                           'shutdown_engine_ uninitgroupfile_ exit_'.split()),
        'boardvp': Counter({'initialize_video_mode_': 1, 'outp_': 4, 'setview_': 1, 'draw_view_border_': 1}),
        'spawnpos': Counter({'krand_': 1, 'inside_': 1, 'pushmove_': 1}),
        'telepdst': Counter({'updatesector_': 1, 'getangle_': 1, 'krand_': 2, 'play_positioned_sound_': 2}),
        'telepspr': Counter({'resolve_teleport_destination_': 1, 'changespritesect_': 1}),
        'ripinit': Counter({'ksqrt_': 2}),
        'ripflow': Counter({'random_value_': 2}),
        'randcrt': Counter({'initrandnext_': 2}),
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


def check_playback(fields):
    def references(unit, symbol, addends=None):
        refs = [f for f in fields[unit] if f['target'].get('external') == symbol]
        require(refs and all(f['object'] == 2 and not f['relative'] for f in refs),
                f'{unit} lost its DATA references to {symbol}')
        if addends is not None:
            require([f['addend'] for f in refs] == addends, f'{unit} changed fields in {symbol}')
        bases = {f['inferred_base'] for f in refs}
        require(len(bases) == 1, f'{unit} has conflicting bases for {symbol}')
        return bases.pop()

    offsets = [0, 1, 2, 3]
    references('playrec', '_frame_recorded_input', offsets)
    references('inpsnap', '_input_history', offsets)
    require(references('playrec', '_current_input', offsets) ==
            references('inpsnap', '_current_input', offsets), 'Replay and snapshot inputs diverged')
    require(references('telepspr', '_sprite', [24, 0]) ==
            references('boardent', '_board_player_sprites'), 'Teleport sector left the sprite array')
    for symbol in ('_radial_sample_count', '_radial_x_offsets', '_radial_y_offsets',
                   '_ripple_speed', '_ripple_frame', '_ripple_count'):
        require(references('ripinit', symbol) == references('ripflow', symbol),
                f'Rings and table initialization disagree on {symbol}')


def check_edges(code, fields, scopes, data, aliases, epilogue):
    check_slot_calls(fields)
    check_playback(fields)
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
            elif target in data:
                require(field['object'] == 2 and not field['relative'] and base == data[target],
                        f'{unit} missed {name}')
                reads[target] += 1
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
                      'stopinterpolation_': 2, 'testneighborsectors_': 1, 'warpsprite_': 1},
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
        '_inventory_grid': 4, '_weapon_animation_state': 12, '_selected_weapon': 5, '_weapon_tile': 28,
        '_displayed_weapon': 10, '_weapon_action': 4, '_button_latch_disabled': 4, '_map_mode': 3,
        '_close_hit_tile': 2, '_moving_sprite_count': 2, '_pan_sector_count': 2, '_float_sprite_count': 2,
        '_projectile_count': 2, '_map_x': 2, '_map_scale_or_y': 2, '_map_offset_y': 2,
        '_held_sprite': 2, '_mouse_motion_disabled': 2, '_cursor_mode': 2, '_trigger_count': 2,
        '_viewed_player': 7, '_numinterpolations': 7, '_last_tick': 4, '_input_clock': 3,
        '_session_key_bindings': 2, '_saved_mouse_buttons': 2, '_brightness': 2,
        '_frame_status_mask': 1, '_timer_enabled': 1, '_frame_recording_mode': 1,
        '_network_enabled': 1, '_event_read_index': 1, '_received_write_index': 1,
        '_event_write_index': 1, '_startofdynamicinterpolations': 1, '_frame_rate_format': 1,
    }, 'Changed references to initialized DATA')


def verify(stage, rekit, reference=None, controls=None, *, crt=None, control=None):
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
    require(len(aliases) == 79 and signature(aliases) == ALIAS_SIGNATURE, 'Unexpected response aliases')
    support = {'uphost.obj': (host, 0x23cd0), 'sprret.obj': (10, restore)}
    trial = Archive('updates', UNITS, tuple(PROVIDERS[runtime].split()),
                    support, (39, 100, 510), direct=DIRECT, aliases=aliases)
    scopes = batch_scopes(rekit, stage / 'updates.lib', UNITS, controls, direct=DIRECT)
    require(signature(list(scopes.values())) == CODE_SIGNATURE, 'Changed board update objects')
    storage = data_scopes(stage, rekit, controls, DATA, DATA_SIGNATURE)

    messages = data_scopes(stage, rekit, controls, MESSAGES, MESSAGE_SIGNATURE,
                           segment='CONST', unique_nonempty=True)

    def compare(info):
        require(info['equal'] and info['control_sha256'] == expected and
                (info['external_names'], info['providers']) == (508, 439),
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
        require(cursor == (0x2b3ed if demo else 0x23cd0), 'Unexpected end of game code')
        # This entire subsequence has the same order and adjacency in both images.
        sequence = (*ENTRY, *PLAYBACK, 'animstep', 'anim', *INPUT, *SLOTS)
        for left, right in zip(sequence, sequence[1:]):
            require(code[left] + DIRECT[left][0] == code[right], f'Gap after {left} before {right}')
        require(code['saveslot'] + SLOTS['saveslot'][0] - code['boardent'] == 15761,
                'Board entry through the slot writer changed extent')
        # The sprite list exits enter four bytes into the verified ten-byte restore.
        epilogue = (0x4abbf if demo else restore + 4) - 0x10000
        data = check_data(stage, rekit, executable, storage, demo, DATA)
        data.update(check_data(stage, rekit, executable, messages, demo, MESSAGES, segment='CONST'))
        check_edges(code, fields, scopes, data, aliases, epilogue)
        return code

    result = dict(sha256=expected, records=records, code=inspect(image, False))
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        if runtime == LEGACY:
            require(image.read_bytes()[:offset] == reference.read_bytes()[:offset], 'DOS stub differs')
        result['demo'] = inspect(reference, True)
    result['runtime'] = check_runtime_io.verify(stage, rekit, reference, controls, runtime, expected,
                                                crt=crt, control=control)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build with all 49 CODE and DATA objects')
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--repeat', type=Path, help='Second clean WMAKE stage')
    parser.add_argument('--compare-crt', type=Path, help='Watcom 10.0a DOS CLIB3R archive')
    parser.add_argument('--compare-updates', type=Path, help='Board trial before introducing rtsrc.lib')
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls,
                    crt=args.compare_crt, control=args.compare_updates)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require((result['code'], result['sha256']) == (other['code'], other['sha256']),
                'Board update placement changed')
        require(result['runtime'] == other['runtime'], 'Changed runtime placements')
        result['runtime_archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'rtsrc.lib')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'updates.lib')
    print(json.dumps(result, indent=2))
