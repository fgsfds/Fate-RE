"""Verify exact waypoint-sector setup and actor zone selection."""
import argparse
from pathlib import Path
from struct import pack, pack_into, unpack_from

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

import bind_sprite_routes as routes
from check_sprite_route_dispatch import ARGUMENT_REGISTERS, ARGUMENTS, checked_route
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details

START = FUNCTION_ADDRESSES['resolve_route_sectors_']
STOP = routes.BASE + routes.LOOKUP
# Addresses inside the one public for isolated emulator checks.
CHOOSE = STOP + 219
CROSS = CHOOSE + 108
EXIT = CROSS + 319
RESTORE = routes.BASE + routes.SIZE - 7
FORMAT = FUNCTION_ADDRESSES['format_route_error_']
REPORT = FUNCTION_ADDRESSES['report_route_error_']
UPDATE = FUNCTION_ADDRESSES['updatesector_']
SPRITE_SECTOR, SPRITE_EXTRA = 24, 42
STACK, WAYPOINTS, SECTORS = 0x3f0000, 0x100000, 0x101000


def scan(code, zones):
    emulator = Uc(UC_ARCH_X86, UC_MODE_32)
    emulator.mem_map(0, 0x110000)
    emulator.mem_map(STACK - 0x1000, 0x2000)
    emulator.mem_write(START, code)
    for target in (UPDATE, FORMAT, REPORT):
        emulator.mem_write(target, b'\xc3')
    emulator.reg_write(UC_X86_REG_ESP, STACK)
    emulator.mem_write(DATA_OFFSETS['_route_last_zone'], pack('<h', len(zones) - 1))
    calls, logs, reports = [], [], []

    def update(cpu, address, size, user_data):
        x = cpu.reg_read(UC_X86_REG_EAX)
        y = cpu.reg_read(UC_X86_REG_EDX)
        output = cpu.reg_read(UC_X86_REG_EBX)
        assert output == STACK + 0x24
        calls.append((x, y))
        cpu.mem_write(output, pack('<h', -1 if x == 99 else x + y))

    def format_error(cpu, address, size, user_data):
        pointer = cpu.reg_read(UC_X86_REG_ESP) + 4
        _, message, zone = unpack_from('<III', cpu.mem_read(pointer, 12))
        logs.append((message, zone))
        if message == DATA_OFFSETS['_route_bad_waypoint']:
            assert tuple(unpack_from('<III', cpu.mem_read(pointer + 12, 12))) == (0, 99, 3)

    def report_error(cpu, address, size, user_data):
        reports.append(cpu.reg_read(UC_X86_REG_EAX))

    for index, points in enumerate(zones):
        waypoints = WAYPOINTS + index * 512
        sectors = SECTORS + index * 128
        record = DATA_OFFSETS['_route_records'] + index * 22
        emulator.mem_write(record, pack('<II', waypoints, sectors))
        emulator.mem_write(waypoints, b''.join(pack('<ii', *point) for point in points))
        emulator.mem_write(sectors, pack('<h', -3) * 52)
    for hook, target in ((update, UPDATE), (format_error, FORMAT), (report_error, REPORT)):
        emulator.hook_add(UC_HOOK_CODE, hook, begin=target, end=target)

    emulator.emu_start(START, STOP, count=4000)
    assert emulator.reg_read(UC_X86_REG_EIP) == STOP
    assert emulator.reg_read(UC_X86_REG_ESP) == STACK
    assert reports == [DATA_OFFSETS['_route_error_buffer']] * len(logs)
    output = [unpack_from('<52h', emulator.mem_read(SECTORS + i * 128, 104))
              for i in range(len(zones))]
    return calls, logs, output


def zone_selection(code, actor, destination, bounds, expected, *, scripted=False):
    emulator = Uc(UC_ARCH_X86, UC_MODE_32)
    emulator.mem_map(0, 0x300000)
    emulator.mem_map(STACK - 0x1000, 0x2000)
    emulator.mem_write(STOP, code)
    emulator.reg_write(UC_X86_REG_ESP, STACK)
    x, y = destination
    emulator.mem_write(STACK + 4, pack('<iii', y, x, 2))
    emulator.mem_write(STACK + 0x2c, pack('<ii', -1, 0))
    emulator.mem_write(STACK + 0x34, pack('<i', -1))
    emulator.mem_write(DATA_OFFSETS['_route_actor_sprite'] + 4, pack('<h', 3))
    emulator.mem_write(DATA_OFFSETS['_route_actor_sequence'] + 2, b'\x19')
    sprite = 44 * 3
    emulator.mem_write(DATA_OFFSETS['_sprite'] + sprite, pack('<ii', *actor))
    emulator.mem_write(DATA_OFFSETS['_sprite'] + SPRITE_EXTRA + sprite, pack('<h', 0x4000 if scripted else 0))
    emulator.mem_write(DATA_OFFSETS['_route_zone_bounds'], pack('<I', WAYPOINTS))
    emulator.mem_write(DATA_OFFSETS['_route_last_zone'], pack('<h', len(bounds) - 1))
    emulator.mem_write(WAYPOINTS, b''.join(pack('<iiii', *row) for row in bounds))
    end = RESTORE if scripted else CHOOSE
    emulator.emu_start(STOP, end, count=1000)
    assert emulator.reg_read(UC_X86_REG_EIP) == end
    assert emulator.reg_read(UC_X86_REG_ESP) == STACK
    assert unpack_from('<h', emulator.mem_read(STACK + 0x28, 2))[0] == 3
    selection = (unpack_from('<i', emulator.mem_read(STACK + 0x2c, 4))[0],
                 unpack_from('<i', emulator.mem_read(STACK + 0x34, 4))[0])
    assert selection == expected, selection
    if not scripted:
        assert emulator.mem_read(STACK + 0x38, 1) == b'\x19'


def zone_crossing(code, x, y, expected, *, point_index=0):
    abs_long = FUNCTION_ADDRESSES['absolute_long_']
    change_sector = FUNCTION_ADDRESSES['changespritesect_']
    emulator = Uc(UC_ARCH_X86, UC_MODE_32)
    emulator.mem_map(0, 0x300000)
    emulator.mem_map(STACK - 0x1000, 0x2000)
    emulator.mem_write(STOP, code)
    for routine in (abs_long, change_sector):
        emulator.mem_write(routine, b'\xc3')
    emulator.reg_write(UC_X86_REG_ESP, STACK)
    emulator.reg_write(UC_X86_REG_EBX, 1)
    emulator.reg_write(UC_X86_REG_EDX, x)
    for offset, value in ((0x0c, 2), (0x1c, y), (0x28, 3), (0x2c, 0), (0x34, 1)):
        emulator.mem_write(STACK + offset, pack('<i', value))

    data = DATA_OFFSETS
    route_table = WAYPOINTS + 0x400
    emulator.mem_write(data['_route_zone_routes'], pack('<I', route_table))
    emulator.mem_write(route_table + 3, bytes((1, 2, point_index + 1)))
    emulator.mem_write(data['_route_last_zone'], pack('<h', 1))
    # The destination's point list has stride eight but its sectors have
    # stride two. Index zero alone would accept both an incorrect scale
    # and a lookup that ignored the point index entirely.
    destinations = ((1000, 1100, 7, 8000), (-290, 340, 19, 1200), (1750, -910, 23, 4000))
    dest_x, dest_y, dest_sector, floor = destinations[point_index]
    emulator.mem_write(WAYPOINTS, pack('<ii', 400, 500))
    emulator.mem_write(SECTORS, pack('<h', 3))
    emulator.mem_write(data['_route_records'], pack('<II', WAYPOINTS, SECTORS))
    emulator.mem_write(data['_route_records'] + 22, pack('<II', WAYPOINTS + 32, SECTORS + 32))
    for index, (px, py, sector, height) in enumerate(destinations):
        emulator.mem_write(WAYPOINTS + 32 + index * 8, pack('<ii', px, py))
        emulator.mem_write(SECTORS + 32 + index * 2, pack('<h', sector))
        emulator.mem_write(data['_route_sector_floor_z'] + sector * 40, pack('<i', height))
    sprite = 3 * 44
    emulator.mem_write(data['_sprite'] + sprite, pack('<iii', x, y, 780))
    emulator.mem_write(data['_sprite'] + SPRITE_SECTOR + sprite, pack('<h', 3))
    emulator.mem_write(data['_route_sector_floor_z'] + 3 * 40, pack('<i', 4000))
    cache = data['_actor_route_cache'] + 2 * 8
    emulator.mem_write(cache, pack('<ii', 23, 25))
    changes = []

    def get_absolute(cpu, address, size, user_data):
        value = cpu.reg_read(UC_X86_REG_EAX)
        signed = value - 0x100000000 if value & 0x80000000 else value
        cpu.reg_write(UC_X86_REG_EAX, abs(signed))

    def set_sector(cpu, address, size, user_data):
        changes.append((cpu.reg_read(UC_X86_REG_EAX), cpu.reg_read(UC_X86_REG_EDX)))

    emulator.hook_add(UC_HOOK_CODE, get_absolute, begin=abs_long, end=abs_long)
    emulator.hook_add(UC_HOOK_CODE, set_sector, begin=change_sector, end=change_sector)
    end = RESTORE if expected else EXIT
    emulator.emu_start(CROSS, end, count=500)
    assert emulator.reg_read(UC_X86_REG_EIP) == end
    assert emulator.reg_read(UC_X86_REG_ESP) == STACK
    assert changes == ([(3, dest_sector)] if expected else [])
    expected_position = (dest_x, dest_y, 780 + floor - 4000) if expected else (x, y, 780)
    assert unpack_from('<iii', emulator.mem_read(data['_sprite'] + sprite, 12)) == expected_position
    assert unpack_from('<ii', emulator.mem_read(cache, 8)) == ((-1, 25) if expected else (23, 25))


def path_arguments(code, *, same):
    select = FUNCTION_ADDRESSES['select_sprite_path_target_']
    return_address = 0x22000
    emulator = Uc(UC_ARCH_X86, UC_MODE_32)
    emulator.mem_map(0, 0x110000)
    emulator.mem_map(STACK - 0x1000, 0x2000)
    emulator.mem_write(STOP, code)
    emulator.mem_write(select, bytes((0xc2, 36, 0)))
    emulator.reg_write(UC_X86_REG_ESP, STACK)
    slots = (
        (0, 8), (4, 92), (8, 32), (0x0c, 2), (0x20, 6), (0x28, 3),
        (0x2c, 1), (0x34, 1 if same else 0), (0x38, 19),
        (0x3c, 0x765), (0x40, 0x456), (0x44, 0x123), (0x48, return_address),
    )
    for offset, value in slots:
        emulator.mem_write(STACK + offset, pack('<i', value))
    record = DATA_OFFSETS['_route_records'] + 22
    emulator.mem_write(record, pack('<IIIhii', WAYPOINTS, SECTORS, SECTORS + 512, 8, 440, 380))
    captured = []

    def record_args(cpu, address, size, user_data):
        registers = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
        captured.append((tuple(cpu.reg_read(reg) for reg in registers),
                         unpack_from('<9i', cpu.mem_read(cpu.reg_read(UC_X86_REG_ESP) + 4, 36))))

    emulator.hook_add(UC_HOOK_CODE, record_args, begin=select, end=select)
    emulator.emu_start(CHOOSE if same else EXIT, return_address, count=150)
    expected = (-1 if same else 6, WAYPOINTS, SECTORS, SECTORS + 512, 8, 440, 380,
                19, DATA_OFFSETS['_actor_route_cache'] + 16)
    assert captured == [((3, 32, 92, 8), expected)]
    assert emulator.reg_read(UC_X86_REG_EIP) == return_address
    assert emulator.reg_read(UC_X86_REG_ESP) == STACK + 0x4c
    assert tuple(emulator.reg_read(reg) for reg in (UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI)) == (
        0x765, 0x456, 0x123,
    )


def run_route(code, *, cached, scripted, delta=None):
    """Enter with four register arguments, leave through the real shared RET."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x400000)
    cpu.mem_write(routes.BASE, code)
    ret = 0x3e1000
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', ret))
    saved = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
    for reg, value in zip(saved, (0x123, 0x456, 0x765)):
        cpu.reg_write(reg, value)
    for reg, value in zip(ARGUMENT_REGISTERS, (2, 32, 92, 8)):
        cpu.reg_write(reg, value)
    data = {name: address + 0x80000 for name, address in DATA_OFFSETS.items()}
    sprite = data['_sprite'] + 44 * 3
    cache = data['_actor_route_cache'] + 16
    bounds = WAYPOINTS + 0x800
    cpu.mem_write(data['_route_current_board'], b'\x01')
    cpu.mem_write(data['_route_loaded_board'], pack('<h', int(cached)))
    cpu.mem_write(data['_route_actor_sprite'] + 4, pack('<h', 3))
    cpu.mem_write(data['_route_actor_sequence'] + 2, b'\x13')
    cpu.mem_write(sprite, pack('<ii', 3, 4))
    # The scripted flag belongs to extra (+42), not hitag (+40).
    cpu.mem_write(sprite + 40, pack('<HH', 0 if scripted else 0x4000, 0x4000 if scripted else 0))
    cpu.mem_write(cache, pack('<ii', 23, 25))
    cpu.mem_write(data['_route_zone_bounds'], pack('<I', bounds))
    cpu.mem_write(bounds, pack('<iiii', 100, 100, 0, 0))
    cpu.mem_write(data['_route_records'], pack('<IIIhii', WAYPOINTS, SECTORS, SECTORS + 512, 8, 440, 380))
    cpu.mem_write(WAYPOINTS, pack('<iiii', 4, 7, -1, 123))
    cpu.mem_write(SECTORS, pack('<hh', -3, -3))
    board = FUNCTION_ADDRESSES['initialize_sprite_path_board_25_']
    select = FUNCTION_ADDRESSES['select_sprite_path_target_']
    absolute = FUNCTION_ADDRESSES['absolute_long_']
    change = FUNCTION_ADDRESSES['changespritesect_']
    calls = []
    crossing = False
    if delta is not None:
        # Actor in zone 0, target in zone 1. Both point indices are nonzero.
        assert cached and not scripted
        dx, dy = delta
        crossing = abs(dx) < 256 and abs(dy) < 256
        hops = WAYPOINTS + 0x400
        cpu.mem_write(data['_route_last_zone'], pack('<h', 1))
        cpu.mem_write(data['_route_zone_routes'], pack('<I', hops))
        cpu.mem_write(bounds, pack('<8i', 10, 10, 0, 0, 12, 80, 40, 100))
        cpu.mem_write(hops + 3, bytes((2, 2, 2)))
        cpu.mem_write(WAYPOINTS + 8, pack('<ii', 3 + dx, 4 + dy))
        cpu.mem_write(data['_route_records'] + 22, pack('<II', WAYPOINTS + 32, SECTORS + 32))
        cpu.mem_write(WAYPOINTS + 40, pack('<ii', -290, 340))
        cpu.mem_write(SECTORS + 34, pack('<h', 19))
        cpu.mem_write(sprite + 8, pack('<i', 780))
        cpu.mem_write(data['_sprite'] + SPRITE_SECTOR + 44 * 3, pack('<h', 3))
        for sector, height in ((3, 4000), (19, 1200)):
            cpu.mem_write(data['_route_sector_floor_z'] + 40 * sector, pack('<i', height))

    def observe(machine, address, size, context):
        args = tuple(machine.reg_read(reg) for reg in ARGUMENT_REGISTERS)
        calls.append(address)
        if address == absolute:
            value, = unpack_from('<i', pack('<I', args[0]))
            assert value == delta[calls.count(absolute) - 1]
            machine.reg_write(UC_X86_REG_EAX, abs(value))
            return
        if address == change:
            assert args[:2] == (3, 19)
            machine.reg_write(UC_X86_REG_EAX, 0xdeadbeef)
            machine.reg_write(UC_X86_REG_EDX, 0xdeadbeef)
            return
        if address == board:
            assert args == tuple(value + 0x80000 for value in ARGUMENTS)
        elif address == UPDATE:
            assert args[:3] == (4, 7, STACK - 0x48 + 0x24)
            machine.mem_write(args[2], pack('<h', 12))
        else:
            assert args == (3, 32, 92, 8)
            assert unpack_from('<9i', machine.mem_read(STACK - 0x48 - 36, 36)) == (
                -1 if delta is None else 1, WAYPOINTS, SECTORS, SECTORS + 512, 8, 440, 380, 19, cache)
        # updatesector preserves the inner loop counter in ECX.
        for reg in ARGUMENT_REGISTERS[:3 if address == UPDATE else 4]:
            machine.reg_write(reg, 0xdeadbeef)

    for target in (board, UPDATE, select, absolute, change):
        cpu.mem_write(target, b'\xc2\x24\x00' if target == select else b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, observe, begin=target, end=target)
    cpu.emu_start(routes.ENTRY, ret, count=5000)
    assert cpu.reg_read(UC_X86_REG_EIP) == ret
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(cpu.reg_read(reg) for reg in saved) == (0x123, 0x456, 0x765)
    if delta is None:
        assert calls == ([] if cached else [board, UPDATE]) + ([] if scripted else [select])
    else:
        assert calls == [absolute] * (1 if abs(dx) >= 256 else 2) + [change if crossing else select]
        expected = (-290, 340, 780 + 1200 - 4000) if crossing else (3, 4, 780)
        assert unpack_from('<iii', cpu.mem_read(sprite, 12)) == expected
    assert cpu.mem_read(SECTORS, 4) == pack('<hh', -3 if cached else 12, -3)
    assert cpu.mem_read(cache, 8) == pack('<ii', 23 if cached and not crossing else -1, 25)


def check_frame(executable, obj, model):
    """Run the original, complete matching unit and independent typed model."""
    raw = routes.BASE + 0x25600
    original = bytearray(executable[raw:raw + routes.SIZE])
    pointers = read_le_fixups(executable)['pointers']
    for address, value in pointers.between(routes.BASE, routes.BASE + routes.SIZE):
        pack_into('<I', original, address - routes.BASE, value)
    reconstructed, *_ = routes.bind(obj, loaded=True)
    assert reconstructed == original
    # Check the control's complete context and all its OMF records before
    # binding the full model, including its distinct one-byte-longer tail.
    setup, _ = bind_leaf_details(model, 'sprite_route_setup_control_', DATA_OFFSETS,
                                 address=routes.ENTRY, functions=FUNCTION_ADDRESSES, code_bindings={})
    assert len(setup) == STOP - routes.ENTRY
    typed, *_ = routes.bind_switch_group(
        model, base=routes.BASE, loaded=True, symbol=routes.PUBLIC, prefix_size=routes.PREFIX,
        data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
    assert typed[:routes.LOOKUP] == reconstructed[:routes.LOOKUP]
    for code in (bytes(original), reconstructed, typed):
        for cached in (False, True):
            for scripted in (False, True):
                run_route(code, cached=cached, scripted=scripted)
        for delta in ((0, 0), (255, -255), (-255, 255), (256, 0), (-256, 0), (0, 256), (0, -256)):
            run_route(code, cached=True, scripted=False, delta=delta)


def check(executable, obj, model):
    expected, actual = checked_route(executable, obj)
    original, restored = (image[START - routes.BASE:routes.LOOKUP] for image in (expected, actual))
    assert len(original) == STOP - START
    sites = sum(1 for _ in read_le_fixups(executable)['pointers'].between(START, routes.BASE + routes.SIZE))
    for body in (original, restored):
        calls, logs, output = scan(body, [[(4, 7), (2, 9), (-1, 0)], [(3, 5), (-1, 0)]])
        assert calls == [(4, 7), (2, 9), (3, 5)] and not logs
        assert output == [(11, 11) + (-3,) * 50, (8,) + (-3,) * 51]
        calls, logs, output = scan(body, [[(99, 3), (-1, 0)]])
        assert calls == [(99, 3)] and logs == [(DATA_OFFSETS['_route_bad_waypoint'], 0)]
        assert output == [(-1,) + (-3,) * 51]
        calls, logs, output = scan(body, [[(i, 1) for i in range(51)]])
        assert calls == [(i, 1) for i in range(51)]
        assert logs == [(DATA_OFFSETS['_route_missing_terminator'], 0)]
        assert output == [tuple(range(1, 52)) + (-3,)]
    old_tail, new_tail = (image[routes.LOOKUP:] for image in (expected, actual))
    bounds = [(10, 10, 0, 0), (7, 7, 20, 20)]
    low, high = -(1 << 31), (1 << 31) - 1
    wide = [(high, -9, low, 9)]
    for body in (old_tail, new_tail):
        zone_selection(body, (1, 1), (15, 15), bounds, (0, 1))
        zone_selection(body, (8, 8), (10, 10), bounds, (1, 1))
        zone_selection(body, (-1, 0), (2, -1), bounds, (-1, -1))
        zone_selection(body, (1, 1), (15, 15), bounds, (-1, -1), scripted=True)
        zone_selection(body, (low, 0), (high, 0), wide, (0, 0))
        zone_selection(body, (-2, high), (2, low), [(-2, high, 2, low)], (0, 0))
        zone_selection(body, (-7, 8), (-7, 7), [(-7, 8, -7, 8)], (0, -1))
        zone_selection(body, (3, 4), (4, 3), [], (-1, -1))
        zone_crossing(body, 145, 755, True)
        zone_crossing(body, 144, 500, False)
        zone_crossing(body, 400, 756, False)
        zone_crossing(body, 400, 500, True, point_index=1)
        zone_crossing(body, 655, 245, True, point_index=2)
        path_arguments(body, same=True)
        path_arguments(body, same=False)
    # Check that unsigned bounds and incorrect X/sector strides cannot pass.
    for offset, address, wrong in (
        (0x62, b'\x7d', 0x73),
        (CROSS - STOP + 0xb5, b'\x8b\x34\xdf', 0x9f),
        (CROSS - STOP + 0xc5, b'\x66\x8b\x04\x50', 0x10),
    ):
        altered = bytearray(new_tail)
        assert altered[offset:offset + len(address)] == address
        altered[offset + len(address) - 1] = wrong
        try:
            if offset < CHOOSE - STOP:
                zone_selection(bytes(altered), (low, 0), (high, 0), wide, (0, 0))
            else:
                zone_crossing(bytes(altered), 400, 500, True, point_index=1)
        except AssertionError:
            pass
        else:
            raise AssertionError(f'Route mutation at {offset:#x} escaped')
    check_frame(executable, obj, model)
    size = len(original) + len(old_tail)
    print(f'PASS: {size} exact bytes, {sites} LE relocations, '
          '18 isolated cases, 11 full calls each on original, restored and typed code, '
          '3 rejected mutations')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('model', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes(), args.model.read_bytes())


if __name__ == '__main__':
    main()
