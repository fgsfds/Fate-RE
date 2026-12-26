"""Differential checks for the complete main-menu C object."""
import argparse
import hashlib
import itertools
import json
import struct
from pathlib import Path

from bind_main_menu import BASE, DATA as D, ENTRY, FUNCTIONS, SIZE
from bind_menus import bind, function_view
from check_start_hook import DS, image
from fixture_guest import FixtureGuest
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations

DS_SIZE = 3538944
STACK, STOP = 0x3ff000, 0x3fff00
PINNED_SHA256 = '61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f'

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

NAMES = ('reset_menu_animation_clock', 'cache_menu_tiles', 'run_menu_loop',
         'run_options_menu', 'run_save_game_menu', 'run_load_game_menu',
         'confirm_menu_action', 'new_game_disabled', 'run_help_menu',
         'run_difficulty_menu', 'preload_game_tiles', 'nextpage',
         'rotatesprite', 'clearview', 'draw_menu_text')
CALLS = {FUNCTIONS[name + '_']: name for name in NAMES}
ARGREGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)


def exercise(memory, body, case, *, guest=None):
    game, active, choice, confirm, disabled, difficulty, loaded, stop_options = case
    if guest is None:
        cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0, len(memory))
        cpu.mem_write(0, memory)
        cpu.mem_write(BASE, body)
    else:
        cpu = guest.reset(memory, code=(BASE, body))

    def put(name, fmt, value):
        cpu.mem_write(DS + D['_' + name], struct.pack('<' + fmt, value))

    for name, value in (('game_in_progress', game), ('menu_dispatch_active', active),
                        ('totalclock', 0x1234567), ('menu_saved_tick', -34567),
                        ('menu_animation_clock', 128), ('main_menu_selection', 7),
                        ('presentation_width', 640),
                        ('presentation_height', 480), ('loaded_game_ready', -4),
                        ('menu_loop_state', 99)):
        put(name, 'i', value)
    cpu.mem_write(DS + D['_small_text_character_widths'], struct.pack('<iii', 7, 25, 11))
    put('new_game_requested', 'h', -3)
    put('difficulty_divisor', 'h', 7)
    trace, menus = [], 0

    def hook(engine, address, size, data):
        nonlocal menus
        name = CALLS.get(address)
        if name is None:
            return
        sp, pop, ret, args = engine.reg_read(UC_X86_REG_ESP), 0, 0, ()
        if name == 'run_menu_loop':
            pop = 4
            args = tuple(engine.reg_read(r) for r in ARGREGS) + (
                struct.unpack('<I', engine.mem_read(sp + 4, 4))[0],)
            expected = (DS + D['_main_menu_selection'], 8, 0x820,
                        DS + D['_main_menu_title'],
                        DS + D['_pause_entries' if game else '_main_entries'])
            assert args == expected, (args, expected)
            if menus == 0 and choice is not None:
                put('main_menu_selection', 'I', choice)
                ret = 1
            menus += 1
            assert menus <= 3
        elif name in ('rotatesprite', 'draw_menu_text'):
            pop = 32 if name == 'rotatesprite' else 4
            args = tuple(engine.reg_read(r) for r in ARGREGS) + struct.unpack(
                '<' + 'I' * (pop // 4), engine.mem_read(sp + 4, pop))
        elif name == 'clearview':
            args = (engine.reg_read(UC_X86_REG_EAX),)
        elif name == 'confirm_menu_action':
            ret = confirm
        elif name == 'new_game_disabled':
            ret = disabled
        elif name == 'run_difficulty_menu':
            ret = difficulty
        elif name == 'run_load_game_menu':
            ret = loaded
        elif name == 'run_options_menu' and stop_options:
            put('menu_dispatch_active', 'i', 0)
        elif name == 'reset_menu_animation_clock':
            put('menu_animation_clock', 'i', 0)
        trace.append((name, args))
        # Deliberately hostile callees check both saved clock values are restored.
        put('totalclock', 'i', 10000 + len(trace))
        put('menu_saved_tick', 'i', -10000 - len(trace))
        regs = ARGREGS if name in ('run_menu_loop', 'rotatesprite', 'draw_menu_text') else ARGREGS[:1]
        for register in regs:
            engine.reg_write(register, 0xa5c3f17e)
        engine.reg_write(UC_X86_REG_EAX, ret & 0xffffffff)
        target = struct.unpack('<I', engine.mem_read(sp, 4))[0]
        engine.reg_write(UC_X86_REG_ESP, sp + 4 + pop)
        engine.reg_write(UC_X86_REG_EIP, target)

    handle = cpu.hook_add(UC_HOOK_CODE, hook)
    for i, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0xabcd1230 + i)
    sentinel = b'\x5a' * 16
    cpu.mem_write(STACK, struct.pack('<I', STOP) + sentinel)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    try:
        cpu.emu_start(ENTRY, STOP, count=3000)
    finally:
        cpu.hook_del(handle)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert bytes(cpu.mem_read(STACK + 4, 16)) == sentinel
    assert all(cpu.reg_read(r) == 0xabcd1230 + i for i, r in enumerate(SAVED))
    ds_state = bytes(cpu.mem_read(DS, DS_SIZE) if guest is None else guest.ram[:DS_SIZE])
    assert len(ds_state) == DS_SIZE
    assert struct.unpack_from('<i', ds_state, D['_totalclock'])[0] == 0x1234567, \
        'totalclock was not restored'
    assert struct.unpack_from('<i', ds_state, D['_menu_saved_tick'])[0] == -34567, \
        'menu_saved_tick was not restored'
    return cpu.reg_read(UC_X86_REG_EAX), trace, ds_state


def cases():
    basic = [(g, a, c, q, n, d, l, False)
             for g, a, c, q, n, d, l in itertools.product(
                 (0, 1), (0, 1), (None, 0, 1, 2, 3, 4, 5, 6, 7, 8),
                 (0, 1), (0, 1, -1), (0, 1, 3), (0, -1))]
    basic += [(g, 1, 1, 1, 0, 0, 0, True) for g in (0, 1)]
    return basic


def bind_fixture(exe_bytes, object_bytes):
    if hashlib.sha256(exe_bytes).hexdigest() != PINNED_SHA256:
        raise ValueError('Unsupported pinned FATE.EXE hash')
    code, data, refs, calls = function_view(bind(object_bytes), 'dispatch_main_menu_')
    pointers = read_le_fixups(exe_bytes)['pointers']
    verify_leaf_relocations(code, data | refs, pointers, BASE, code_bindings=refs)
    group, _, _, loaded_calls = function_view(bind(object_bytes, loaded=True), 'dispatch_main_menu_')
    memory = image(exe_bytes)
    if group != memory[BASE:BASE + SIZE] or calls != loaded_calls:
        raise ValueError('Complete main menu differs from the loaded demo')
    return memory, group, sorted(BASE + site for site in data | refs)


def negative_controls(memory, group):
    # Wrong switch case target: case 0 is redirected to the case-1 target.
    wrong_case = bytearray(group)
    slot0, slot1 = struct.unpack_from('<II', wrong_case, 0)
    struct.pack_into('<I', wrong_case, 0, slot1)
    case = (0, 1, 0, 1, 0, 0, 0, False)
    assert exercise(memory, group, case) != exercise(memory, bytes(wrong_case), case), \
        'switch-target negative control escaped detection'

    # A wrong clock store must be caught by the mandatory restored-clock assertions.
    probe = bytearray(group)
    pattern = struct.pack('<I', DS + D['_menu_saved_tick'])
    store = group.rfind(pattern)
    if store < 0 or group.count(pattern) != 2:
        raise ValueError('Expected one menu_saved_tick load and one store')
    probe[store] ^= 1
    try:
        exercise(memory, bytes(probe), (0, 1, 8, 1, 0, 0, 0, False))
    except AssertionError as error:
        assert 'menu_saved_tick' in str(error) or 'totalclock' in str(error), error
    else:
        raise AssertionError('clock-store negative control escaped detection')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', required=True, help='Pinned source-built FATE.EXE')
    parser.add_argument('--build', required=True, help='menuunit.obj or its build directory')
    parser.add_argument('--output', required=True, help='JSON report destination')
    args = parser.parse_args()
    exe_bytes = Path(args.exe).read_bytes()
    object_path = Path(args.build)
    if object_path.is_dir():
        object_path /= 'menuunit.obj'
    obj = object_path.read_bytes()
    memory, group, le_sites = bind_fixture(exe_bytes, obj)
    negative_controls(memory, group)
    original = memory[BASE:BASE + SIZE]
    reference = FixtureGuest(memory, (BASE, original))
    candidate = FixtureGuest(memory, (BASE, group))
    scenarios = cases()
    assert len(scenarios) == 1442
    for index, case in enumerate(scenarios):
        if (exercise(memory, original, case, guest=reference) !=
                exercise(memory, group, case, guest=candidate)):
            raise AssertionError(f'Behavior mismatch in case {index}: {case!r}')
    report = {'status': 'PASS', 'cases': len(scenarios), 'sha256': PINNED_SHA256,
              'source_sha256': hashlib.sha256(object_path.with_suffix('.c').read_bytes()).hexdigest(),
              'object_sha256': hashlib.sha256(obj).hexdigest(),
              'group_bytes': SIZE, 'selected_bytes': len(group),
              'ds_bytes': DS_SIZE, 'selected_le_sites': le_sites, 'group_le_sites': len(le_sites),
              'negative_controls':
              {'clock_store': 'detected', 'switch_case_target': 'detected'},
              'scope': 'complete compiler-generated switch table and function'}
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
