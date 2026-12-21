"""Run the startup group on the demo and compiled code with recording callees."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
    verify_leaf_relocations,
)

CALLBACK, MAIN, END = 0x10010, 0x1002c, 0x10120
STACK, STOP = 0x3ff000, 0x3fff00
SELECTION = STACK - 88  # Two saved registers and an 80-byte map name.
DATA = {key: DS + offset for key, offset in DATA_OFFSETS.items()}


def bind(exe, obj):
    pointers = read_le_fixups(exe)['pointers']
    group = bytearray()
    for symbol, entry, limit in (('main_prepare_callback_', CALLBACK, MAIN), ('main_', MAIN, END)):
        raw, size = LEAVES[symbol]
        absolute = {}
        code, refs = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=entry,
                                       functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS,
                                       code_bindings=absolute)
        assert size == limit - entry and code == exe[raw:raw + size]
        assert absolute == ({6: 16} if entry == MAIN else {})
        assert len(refs) == (15 if entry == MAIN else 2)
        verify_leaf_relocations(code, refs, pointers, entry, code_bindings=absolute)
        loaded = bytearray(code)
        for site in refs:
            pack_into('<I', loaded, site, pointers[entry + site])
        group.extend(loaded)
    return bytes(group)


def scenario(code, custom, failed, players):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(CALLBACK, code)

    def put(address, fmt, *values):
        cpu.mem_write(address, pack('<' + fmt, *values))

    def word(key):
        return int.from_bytes(cpu.mem_read(DATA[key], 4), 'little')

    zeros = ('_main_state_a', '_main_state_b', '_main_state_c', '_main_before_players')
    for key in zeros:
        put(DATA[key], 'I', 0xffffffff)
    put(DATA['_connecthead'], 'h', players[0] if players else -1)
    for player, following in zip(players, players[1:] + [-1]):
        put(DATA['_connectpoint2'] + 2 * player, 'h', following)
    # Both arrays leave index zero untouched and update indices 1 through 501.
    indices = b'\x55\x55' * 503
    records = b''.join(pack('<HH', i * 101, 0x1999) for i in range(503))
    cpu.mem_write(DATA['_main_indices'], indices)
    cpu.mem_write(DATA['_main_records'], records)
    cpu.mem_write(SELECTION, b'\xab' * 80)
    put(STACK, 'I', STOP)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EDI, 0x12345678)
    cpu.reg_write(UC_X86_REG_EBX, 0x3456789a)

    calls = []
    expected = ['register_exit_callback_', 'init_object_sequences_', 'initgroupfile_',
                'parse_startup_arguments_', 'main_load_selection_']
    if custom and failed:
        expected.append('report_game_error_')
    expected.extend(['initialize_game_subsystems_', 'initialize_board_actors_',
                     'main_install_resource_', 'initialize_game_menus_'])
    expected.extend('initialize_board_entry_' for player in players)
    expected.extend(['main_reset_timer_', 'main_step_d_', 'broadcast_network_ready_',
                     'show_intro_', 'main_run_'])
    entries = {FUNCTION_ADDRESSES[k]: k for k in set(expected)}
    arguments = {
        'register_exit_callback_': CALLBACK, 'initgroupfile_': DATA['_main_group_name'],
        'parse_startup_arguments_': SELECTION,
        'main_load_selection_': SELECTION if custom else DATA['_main_default_selection'],
        'report_game_error_': DATA['_main_load_error'], 'main_install_resource_': DATA['_main_resource'],
    }
    visited = []

    def record(machine, address, size, context):
        if CALLBACK <= address < END:
            return
        assert address in entries
        name = entries[address]
        eax = machine.reg_read(UC_X86_REG_EAX)
        if name in arguments:
            assert eax == arguments[name]
        if name == 'parse_startup_arguments_':
            assert machine.mem_read(SELECTION, 2) == b'\0\xab'
            if custom:
                machine.mem_write(SELECTION, b'CUSTOM.MAP\0')
        if name == 'main_load_selection_':
            machine.reg_write(UC_X86_REG_EAX, int(failed))
        if name == 'initialize_board_entry_':
            assert word('_main_before_players') == 0
            visited.append(eax)
        if name == 'main_run_':
            assert word('_main_finished') == 0
        calls.append(name)

    for address in entries:
        cpu.mem_write(address, b'\xc3')
    cpu.hook_add(UC_HOOK_CODE, record)
    cpu.emu_start(MAIN, STOP, count=8000)
    assert calls == expected and visited == players
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.reg_read(UC_X86_REG_EDI) == 0x12345678 and cpu.reg_read(UC_X86_REG_EBX) == 0x3456789a
    assert all(word(key) == 0 for key in zeros) and word('_main_finished') == 1
    assert cpu.mem_read(DATA['_main_indices'], 1006) == indices[:2] + b'\xff\xff' * 501 + indices[-2:]
    updated = bytearray(records)
    for i in range(1, 502):
        updated[i * 4 + 2:i * 4 + 4] = updated[i * 4:i * 4 + 2]
    assert cpu.mem_read(DATA['_main_records'], 2012) == updated
    return calls, visited


def exercise(code):
    cases = product((False, True), (False, True), [[], [0], [3, 0, 5]])
    return [scenario(code, *case) for case in cases]


def check(exe, obj):
    original = image(exe)[CALLBACK:END]
    generated = bind(exe, obj)
    oracle = exercise(original)
    assert len(oracle) == 12 and exercise(generated) == oracle
    # Lose the custom load failure, skip the last record or leave completion clear.
    for address, expected, wrong in ((0x10063, b'\x85\xc0', b'\x31\xc0'),
                                     (0x100f5, b'\xf4\x01', b'\xf3\x01'),
                                     (0x1010b, b'\x01', b'\x00')):
        offset = address - CALLBACK
        broken = bytearray(generated)
        assert broken[offset:offset + len(expected)] == expected
        broken[offset:offset + len(expected)] = wrong
        try:
            exercise(bytes(broken))
        except AssertionError:
            continue
        raise AssertionError(f'Undetected startup error at {address:#x}')
    print('PASS: startup group, 272 bytes, 17 LE sites, 12 cases per implementation, three mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
