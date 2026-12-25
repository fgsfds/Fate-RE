"""Verify the 25 board route dispatch entries and their shared continuation."""
import argparse
from pathlib import Path
from struct import pack, unpack_from

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from bind_sprite_routes import BASE, ENTRY, LOOKUP, PREFIX, SIZE, bind
from check_runtime_copy_interiors import mutate_code, mutate_external
from le_fixups import read_le_fixups
from match_objects import read_object
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, SPRITE_PATH_BOARDS, verify_leaf_relocations

FIRST_CASE = ENTRY + 92
RESOLVE = FUNCTION_ADDRESSES['resolve_route_sectors_']
STACK = 0x3f0000
ARGUMENT_REGISTERS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
ARGUMENTS = tuple(DATA_OFFSETS[name] for name in (
    '_route_last_zone', '_route_zone_routes', '_route_zone_bounds', '_route_records',
))


def check_dispatch(code, destinations):
    emulator = Uc(UC_ARCH_X86, UC_MODE_32)
    emulator.mem_map(0x10000, 0x30000)
    emulator.mem_map(STACK - 0x1000, 0x1000)
    emulator.mem_write(FIRST_CASE, code)
    initializers = [FUNCTION_ADDRESSES[name] for name in reversed(SPRITE_PATH_BOARDS)]
    for address in initializers:
        emulator.mem_write(address, b'\xc3')
    called = []

    def record_call(cpu, address, size, user_data):
        called.append((address, tuple(cpu.reg_read(reg) for reg in ARGUMENT_REGISTERS)))

    emulator.hook_add(UC_HOOK_CODE, record_call, begin=min(initializers), end=max(initializers))
    for case, (destination, initializer) in enumerate(zip(destinations, initializers), 1):
        called.clear()
        emulator.reg_write(UC_X86_REG_ESP, STACK)
        emulator.emu_start(destination, RESOLVE, count=12)
        assert emulator.reg_read(UC_X86_REG_EIP) == RESOLVE, case
        assert emulator.reg_read(UC_X86_REG_ESP) == STACK, case
        assert called == [(initializer, ARGUMENTS)], (case, called)


def check_route_cache(code, destinations):
    find_sprite = FUNCTION_ADDRESSES['route_find_actor_sprite_']
    dispatch = BASE - 0x10000
    loaded_board = DATA_OFFSETS['_route_loaded_board']
    current_board = DATA_OFFSETS['_route_current_board']
    cache = DATA_OFFSETS['_actor_route_cache']
    seed = pack('<II', 17, 23)
    cleared = pack('<II', 0xffffffff, 23)
    for loaded, current, target in (
        (1, 1, find_sprite),
        (2, 1, destinations[0]),
        (1, 25, destinations[-1]),
        (1, 0, RESOLVE),
        (1, 26, RESOLVE),
        (1, -1, RESOLVE),
    ):
        emulator = Uc(UC_ARCH_X86, UC_MODE_32)
        emulator.mem_map(0, 0x100000)
        emulator.mem_map(STACK - 0x1000, 0x1000)
        emulator.mem_write(ENTRY, code)
        emulator.mem_write(dispatch, pack('<25I', *destinations))
        emulator.mem_write(loaded_board, pack('<h', loaded))
        emulator.mem_write(current_board, pack('<b', current))
        emulator.mem_write(cache, seed * 501)
        emulator.reg_write(UC_X86_REG_ESP, STACK)
        emulator.emu_start(ENTRY, target, count=4000)
        assert emulator.reg_read(UC_X86_REG_EIP) == target, (loaded, current)
        assert emulator.reg_read(UC_X86_REG_ESP) == STACK - 0x48
        assert emulator.mem_read(loaded_board, 2) == pack('<h', current)
        expected_cache = seed if loaded == current else cleared
        assert emulator.mem_read(cache, 501 * len(seed)) == expected_cache * 500 + seed


def checked_route(executable, obj):
    restored, data, refs, calls = bind(obj)
    assert (len(data), len(refs), len(calls)) == (150, 26, 34)
    raw = BASE + 0x25600
    expected = executable[raw:raw + SIZE]
    assert restored == expected
    pointers = read_le_fixups(executable)['pointers']
    verify_leaf_relocations(restored, data | refs, pointers, BASE, code_bindings=refs)
    return expected, restored


def reject_changes(obj):
    text = read_object(obj)[0][1]['data']
    # Table, last scan edge, first actor lookup, frame size and return.
    for offset in (0, LOOKUP - 1, LOOKUP, SIZE - 5, SIZE - 1):
        try:
            bind(mutate_code(obj, offset, text[offset] ^ 1))
        except ValueError as error:
            assert 'actor route compiler context' in str(error)
        else:
            raise AssertionError(f'Accepted changed route CODE at {offset:#x}')
    # Both initializers have valid targets. Only one is the right callee.
    try:
        bind(mutate_external(obj, b'initialize_sprite_path_board_01_', b'initialize_sprite_path_board_02_'))
    except ValueError as error:
        assert 'actor route OMF records' in str(error)
    else:
        raise AssertionError('Accepted a different board initializer')


def check(executable, obj):
    for code in checked_route(executable, obj):
        destinations = [offset + 0x10000 for offset in unpack_from('<25I', code)]
        assert destinations[0] == FIRST_CASE and len(set(destinations)) == 25
        assert all(FIRST_CASE <= dest < RESOLVE for dest in destinations)
        check_dispatch(code[FIRST_CASE - BASE:RESOLVE - BASE], destinations)
        check_route_cache(code[PREFIX:FIRST_CASE - BASE], destinations)
    reject_changes(obj)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
    print(f'PASS: {SIZE} exact bytes including the actor lookup and return, 176 LE relocations, '
          '25 dispatch and 6 cache cases per image, 6 rejected OMF mutations')


if __name__ == '__main__':
    main()
