"""Replay tile preload, subsystem setup and teardown, map selection and a game tick."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_INTR

from check_start_hook import DS, image
from differential import Contract, Machine, Region, bind_bodies
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details


# Link both the code and its DATA operands at a second location for each replay.
STACK, STOP = 0x3f0000, 0x3fff00
FLAGS = 'network audio cd timer keyboard video group text'.split()
CLEANUP = ('uninitmultiplayers', 'shutdown_game_audio', 'shutdown_cd_audio', 'shutdown_game_timer',
           'restore_keyboard_interrupt', 'uninitengine', 'uninitgroupfile', 'close_text_archive')


class Game(Machine):
    def __init__(self, entry, code, ds, initial, written):
        self.ds = ds
        regions = [Region(name, self.address(name), size) for name, size in written.items()]
        super().__init__(Contract(entry, STOP, STACK, 4), code, regions)
        self.write(ds, initial)

    def address(self, name):
        return self.ds + DATA_OFFSETS['_' + name]

    def store(self, name, fmt, *values):
        self.write(self.address(name), pack('<' + fmt, *values))

    def hook(self, name, action=None):
        def callback(machine):
            machine.record(name)
            return action(machine) if action else {'eax': 0x1255aa77}
        self.stub(FUNCTION_ADDRESSES[name + '_'], callback)

    def execute(self, eax=0):
        self.run(dict(eax=eax, ebx=0xa1234567, ecx=0xcd678901, edx=0x123498ab,
                      esi=0x17283941, edi=0x5a5a1234, ebp=0x98769524))
        return [call[0] for call in self.calls]


def preload(make):
    common = [(0x2fe, 0x32a), (0x3e5, 0x3fb), (0x5ab, 0x5ad)]
    for board in (-1, 0, 3, 4, 5, 6, 7, 8):
        guest = make({})
        guest.store('current_board', 'b', board)
        ranges = common.copy()
        if board in (4, 5, 7):
            ranges.append((0x8f8, 0x9b6))
        if board in (6, 7):
            ranges.append((0x9b8, 0xa6f))
        if board == 5:
            ranges.append((0xa70, 0xadd))
        tiles = [i for lo, hi in ranges for i in range(lo, hi + 1)]
        cached = set(tiles[1::5])
        for index in cached:
            guest.write(guest.address('waloff') + 4 * index, pack('<I', 0x1000))
        loaded = []
        guest.hook('loadtile', lambda m: loaded.append(m.register('eax')))
        guest.execute()
        assert loaded == [i for i in tiles if i not in cached]
    return 8


def setup(make):
    sequence = [
        'load_sound_archive', 'initialize_sound_slots', 'reset_mouse_driver',
        'initialize_video_console', 'load_video_settings', 'save_video_settings',
        'print_video_settings_help', 'restore_text_video_mode', 'install_keyboard_interrupt',
        'initialize_game_timer', 'initialize_network', 'initialize_game_audio',
        'load_art_files', 'allocate_permanent_tile', 'open_text_archive', 'initialize_ripple_tables',
    ]
    for allocated in (0, 1):
        guest = make({'shutdown_network': 8, 'pskyoff': 4, 'pskybits_fate': 2})
        guest.store('network_enabled', 'B', 0x87)
        guest.store('network_settings', 'B', 0xe1)
        guest.store('pskyoff', 'hh', -1, -2)
        guest.store('pskybits_fate', 'h', -3)
        guest.store('shutdown_cd', 'B', 1)
        guest.store('shutdown_group', 'B', 0x47)

        def check(m):
            name = m.calls[-1][0]
            eax, edx, ebx = (m.register(reg) for reg in ('eax', 'edx', 'ebx'))
            if name in ('load_video_settings', 'save_video_settings'):
                assert eax == 0
            if name == 'initialize_network':
                assert (eax, edx, ebx) == (0x87, 0xe1, 0)
                return dict(eax=0xaa112233, ebx=0xbb8899ff, edx=0x717277cc)
            if name == 'load_art_files':
                assert eax == m.address('art_archive_filename') and m.read(eax, 13) == b'tiles000.art\0'
                assert m.read(m.address('pskyoff'), 4) == bytes(4)
                assert m.read(m.address('pskybits_fate'), 2) == b'\x01\x00'
            if name == 'allocate_permanent_tile':
                assert (eax, edx, ebx) == (0x122, 128, 128)
                return {'eax': allocated}
            if name == 'report_game_error':
                assert eax == m.address('slime_allocation_error')
            return {'eax': 0x88771133}

        expected = sequence.copy()
        # A returning error handler also checks the fallthrough after the diagnostic.
        if not allocated:
            expected.insert(-2, 'report_game_error')
        for name in expected:
            guest.hook(name, check)
        assert guest.execute() == expected
        assert guest.read(guest.address('shutdown_network'), 8) == bytes((1, 1, 0, 1, 1, 1, 0x47, 1))
    return 2


def shutdown(make):
    masks = [0, 255] + [1 << i for i in range(8)] + [255 ^ (1 << i) for i in range(8)]
    for mask in masks:
        guest = make({'shutdown_network': 8})
        expected = []
        for bit, (flag, function) in enumerate(zip(FLAGS, CLEANUP, strict=True)):
            guest.hook(function)
            if mask & (1 << bit):
                guest.store('shutdown_' + flag, 'B', 0x80)
                expected.append(function)
                if flag == 'video':
                    expected.extend(['bios', 'printf'])

        def video(cpu, number, _):
            assert number == 0x10 and guest.register('eax') == 3
            guest.record('bios')

        def message(m):
            pointer, = unpack('<I', m.read(m.register('esp') + 4, 4))
            assert pointer == m.address('shutdown_message')
            assert m.read(pointer, 17) == b'Fate Game Over.\n\0'

        guest.cpu.hook_add(UC_HOOK_INTR, video)
        guest.hook('printf', message)
        assert guest.execute() == expected
        assert guest.read(guest.address('shutdown_network'), 8) == bytes(8)
    return len(masks)


def selection(make):
    # The stored TERM entry is one past the scan limit. Also test an early terminator.
    for name, stop, index in ((b'NUKELAND', False, 0), (b'tst08', False, 8),
                              (b'DoOrS', False, 25), (b'TERM', False, -1),
                              (b'missing', False, -1), (b'tst08', True, -1)):
        guest = make({'board_filename': 32, 'current_board': 1, 'loaded_level': 1})
        source = 0x360000
        guest.write(source, name + b'\0')
        guest.store('loaded_level', 'b', -7)
        if stop:
            guest.write(guest.address('level_names') + 20, b'TERM\0')

        def string(pointer):
            raw = guest.read(pointer, 32)
            assert b'\0' in raw
            return raw.split(b'\0')[0]

        def text(m):
            left, right = m.register('eax'), m.register('edx')
            action = m.calls[-1][0]
            if action == 'stricmp':
                return {'eax': int(string(left).lower() != string(right).lower())}
            assert left == m.address('board_filename')
            result = string(right)
            if action == 'strcat':
                assert right == m.address('selection_extension')
                result = string(left) + result
            m.write(left, result + b'\0')
            return {'eax': left}

        for function in ('strcpy', 'strcat', 'stricmp'):
            guest.hook(function, text)
        calls = guest.execute(source)
        assert string(guest.address('board_filename')) == name + (b'.map' if index >= 0 else b'')
        assert guest.register('eax') == (0 if index >= 0 else 0xffffffff)
        assert guest.read(guest.address('loaded_level'), 1) == pack('<b', index if index >= 0 else -7)
        assert guest.read(guest.address('current_board'), 1) == bytes([1 if stop else 26 if index < 0 else index])
        assert calls.count('stricmp') == (4 if stop else 52 if index < 0 else index * 2 + 1)
    return 6


def loop(make):
    for frames, holding, action in ((0, 0, 0), (1, 1, 1), (3, 0, 1), (2, 1, 0)):
        guest = make({'timer_enabled': 1, 'special_sector': 2, 'trigger_count': 2, 'weapon_action': 2,
                      'alternate_fire_requested': 2, 'player_action': 2, 'action_latch': 2,
                      'loop_last_tick': 4, 'ticks_per_step': 4})
        guest.store('player_action', 'h', action)
        guest.store('action_latch', 'h', int(frames == 3))
        guest.store('input_frame', 'I', frames)
        guest.store('input_clock', 'I', 0xfffffffe)
        guest.store('totalclock', 'I', 3)
        guest.store('holding_sprite', 'h', holding)
        guest.store('player_sector', 'h', 4)
        guest.store('viewed_player', 'h', 7)
        guest.write(guest.address('sector') + 4 * 40, pack('<hh', 9, 3))
        for index, sector in enumerate((6, -1, 15), 9):
            guest.write(guest.address('wall') + index * 32 + 12, pack('<h', sector))
        sectors = []

        def update(m):
            count = m.calls.count(('process_gameplay_frame',))
            m.store('input_read_index', 'I', count)
            if count == 2:
                m.store('weapon_action', 'h', 3)

        def interact(m):
            assert m.register('eax') == 0
            sectors.append(m.register('edx'))

        def render(m):
            assert m.register('eax') == 7 and m.register('edx') == 5 * 21845

        guest.hook('update_mouse_held_sprite')
        guest.hook('process_gameplay_frame', update)
        guest.hook('spawn_counted_player_effect')
        guest.hook('interact_with_sector_sprites', interact)
        guest.hook('update_gameplay')
        guest.hook('render_playback_frame', render)
        guest.hook('loop_finish', lambda m: m.store('quit_requested', 'B', 1))
        calls = guest.execute()
        assert calls.count('process_gameplay_frame') == frames
        assert calls.count('spawn_counted_player_effect') == int(frames >= 2)
        assert sectors == ([] if holding else [4, 6, 15])
        assert calls[-3:] == ['update_gameplay', 'render_playback_frame', 'loop_finish']
        assert guest.read(guest.address('timer_enabled'), 1) == b'\0'
        assert guest.read(guest.address('ticks_per_step'), 4) == pack('<I', frames)
        assert guest.read(guest.address('loop_last_tick'), 4) == pack('<I', 3)
        assert guest.read(guest.address('action_latch'), 2) == pack('<h', int(frames == 1))
    return 4


ROUTINES = (
    ('gameinit', 'preload_game_tiles_', 0x3b14b, 295, 11, preload),
    ('gameinit', 'initialize_game_subsystems_', 0x3b272, 219, 14, setup),
    ('frameprf', 'main_run_', 0x3b34d, 183, 17, shutdown),
    ('frameprf', 'main_load_selection_', 0x3b404, 146, 13, selection),
    ('frameprf', 'game_loop_', 0x3b496, 371, 30, loop),
)


def check(exe, directory):
    initial = image(exe)[DS:DS + 0x20000]
    for unit, symbol, entry, size, count, test in ROUTINES:
        obj = (directory / (unit + '.obj')).read_bytes()
        reference, bound, sites = bind_bodies(exe, obj, symbol, entry, size, DATA_OFFSETS, FUNCTION_ADDRESSES)
        assert reference == bound and sites == count
        moved, data = 0x340000, 0x90000
        alternate, refs = bind_leaf_details(obj, symbol,
                                            {k: data + v for k, v in DATA_OFFSETS.items()},
                                            address=moved, functions=FUNCTION_ADDRESSES)
        assert len(refs) == count
        for start, code, base in ((entry, reference, DS), (moved, alternate, data)):
            cases = test(lambda regions: Game(start, code, base, initial, regions))
            print(f'PASS: {symbol} at {start:#x}, {cases} cases, {sites} LE sites')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.reference.read_bytes(), args.build)
