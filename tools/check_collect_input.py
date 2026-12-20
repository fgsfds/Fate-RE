"""Exercise collect_input as a single call using the five phase models."""
import argparse
from pathlib import Path
from random import Random
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

import check_input_actions as actions
import check_input_cursor as cursor
import check_input_motion as motion
import check_input_mouse as mouse
import check_input_selection as selection
from check_input_selection import DATA_BASE as DATA, GENERAL, REG, SIZE, START
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

STACK, STOP = 0x3f0000, 0x3ff000
GET, SCALE, LIGHT = (FUNCTION_ADDRESSES[k] for k in ('getmousevalues_', 'scale_mouse_', 'setbrightness_'))
MOUSE = ('mouse_dx', 'mouse_dy', 'mouse_buttons')
MOVEMENT = ('strafe', 'left', 'right', 'toggle_word', 'reset_view')
DIRECTIONS = ('forward', 'backward', 'strafe_left', 'strafe_right')
ENABLED = tuple(f'selection_{i}_enabled' for i in range(1, 8))
STOCK = tuple(f'selection_{i}_stock' for i in range(2, 8))


def location(name):
    return DATA + DATA_OFFSETS['_' + name]


def little_endian(value, size):
    return (value & ((1 << (8 * size)) - 1)).to_bytes(size, 'little')


def scenario(seed):
    """Include aliased keys, signed limits, index wrap and mouse-history underflow."""
    rng = Random(START + seed)
    memory = bytearray(0x86000)

    def put(name, size, value):
        offset = DATA_OFFSETS['_' + name]
        memory[offset:offset + size] = little_endian(value, size)

    for name, (offset, size, *_) in {**cursor.FIELDS, **actions.FIELDS}.items():
        put(name, size, rng.randrange(1 << (8 * size)))
        assert location(name) == DATA + offset
    for name in (*ENABLED, *STOCK, 'selection_2_alternate_stock', 'toggled_word'):
        put(name, 2, rng.choice((-1, 0, 1, 1, 1, 2)))
    for name in ('keyboard_turn', 'keyboard_forward', 'keyboard_strafe', 'view_adjustment'):
        put(name, 4, rng.choice((-0x80000000, -128, -120, -36, -1, 0, 1, 6, 36, 111, 127, 200, 0x7fffffff)))
    put('strafe_step', 4, rng.choice((4, -4, 32, 0x40000000)))
    put('strafe_limit', 4, rng.choice((127, 64, -1, -0x80000000)))
    put('map_scale_or_y', 2, rng.choice((1, 256, 512, 1024, 2048)))
    put('map_x', 2, rng.choice((-2048, 0, 2048)))
    put('selection', 4, rng.randrange(8))
    put('toggled_mode', 1, seed)
    put('input_mode', 1, int(seed % 5 == 0))
    put('cursor_mode', 1, int(seed % 8 == 1))
    put('map_mode', 2, int(seed % 8 in (2, 3)))
    put('mouse_motion_disabled', 2, int(seed % 8 == 4))
    put('mouse_history_index', 2, rng.choice((-32768, -2, -1, 0, 1, 2, 3, 32767)))
    put('adjust_view_held', 1, rng.choice((0, 0, 1, 255)))
    put('brightness', 2, rng.choice((-1, 0, 7, 8, 32767)))
    put('prior_action_word', 2, rng.choice((0, 0x2000)))
    for name in ('button_alternate', 'primary_button_latch', 'secondary_button_latch', 'button_latch_disabled'):
        put(name, 2, int(rng.randrange(4) == 1))
    put('key_fifo_read', 1, 62)
    put('key_fifo_write', 1, rng.choice((62, 0, 4, 12)))
    put('mouse_history', 8, rng.getrandbits(64))
    keys = bytes(rng.choice((0, 0, 1, 1, 2, 255)) for _ in range(256))
    start = DATA_OFFSETS['_key_state']
    memory[start:start + 256] = keys
    bindings = ['key_' + k for k in (*MOVEMENT, *DIRECTIONS, 'adjust_view', 'toggle_mode')]
    for index, name in enumerate(bindings + list(actions.KEY_FIELDS)):
        put(name, 1, rng.choice((index + 40, 2, 0x57, 255)) if seed % 7 == 0 else index + 40)
    raw = (rng.getrandbits(16), rng.getrandbits(16), (seed // 8) % 4)
    scaled = tuple(rng.choice((-32768, -100, -1, 0, 1, 99, 32767)) for _ in range(2))
    if seed in (197, 198):
        # Reach both view limits with independent turn and strafe bindings.
        put('view_adjustment', 4, 0 if seed == 197 else 200)
        for binding, value in (('strafe', 0), ('reset_view', 0), ('adjust_view', 1)):
            memory[start + memory[DATA_OFFSETS['_key_' + binding]]] = value
        scaled = (0, -1 if seed == 197 else 1)
    return memory, raw, scaled


def predict(memory, raw, scaled):
    """Feed the effects of each phase into the next, including writes through aliases."""
    memory = bytearray(memory)
    events = []

    def apply(writes):
        for address, size, value in writes:
            if address == 'key_state':
                address, size = selection.KEYS + size, 1
            elif isinstance(address, str):
                address = location(address)
            events.append((address, size, value))
            memory[address - DATA:address - DATA + size] = little_endian(value, size)

    def read(name, size=1, signed=False):
        offset = DATA_OFFSETS['_' + name]
        return int.from_bytes(memory[offset:offset + size], 'little', signed=signed)

    def keys():
        start = selection.KEYS - DATA
        return bytes(memory[start:start + 256])

    def bindings(names):
        return tuple(read('key_' + k) for k in names)

    _, writes = selection.model(selection.Case(
        read('input_mode'), read('key_toggle_mode'), keys(), read('toggled_mode'), read('selection', 4),
        tuple(read(k, 2, True) for k in ENABLED), tuple(read(k, 2, True) for k in STOCK),
        read('selection_2_alternate_stock', 2, True), {}, 0))
    apply(writes)
    step, limit = read('strafe_step', 4), read('strafe_limit', 4)
    (_, turn, strafe, _, _), writes = motion.model(motion.Case(
        keys(), bindings(MOVEMENT), read('keyboard_turn', 4), read('keyboard_strafe', 4),
        step, limit, read('toggled_word', 2), read('view_adjustment', 4)))
    apply(writes)
    result, writes = mouse.model(mouse.Case(
        keys(), bindings(DIRECTIONS), read('keyboard_forward', 4), strafe, turn, step, limit,
        read('active_mouse_buttons', 2), raw, scaled, read('cursor_mode')))
    apply(writes[:1])
    events.extend((GET, SCALE))
    # The callbacks supply the samples. The cursor phase owns the shared turn store.
    apply(writes[1:-1])
    state = {n: read(n, size, signed) for n, (_, size, signed) in cursor.FIELDS.items()}
    state.update(zip(MOUSE, result[-1]))
    history = tuple(int.from_bytes(memory[i:i + 2], 'little') for i in range(cursor.HISTORY, cursor.HISTORY + 8, 2))
    movement = cursor.model(cursor.Case(state, keys(), history, result[3][2]))
    assert movement.writes[0] == (location('input_turn'), *writes[-1][1:])
    apply(movement.writes)
    state = {n: read(n, size) for n, (_, size) in actions.FIELDS.items()}
    tail = actions.model(actions.Case(state, {n: read(n) for n in actions.KEY_FIELDS}, keys()))
    assert tail.terminates
    events.extend(tail.writes)
    return events, tail.calls, tail.fifo_reads


def exercise(entry, body, count=200, *, candidate=False):
    instructions = selection.decode(body)
    if candidate:
        # Complete, uncut 10.5 objects have a different instruction count.
        assert (len(body), len(instructions)) in {(3062, 759), (3068, 763), (3055, 755)}
    else:
        assert len(body) == SIZE and len(instructions) == 776
    visited = set()
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x400000 - 0x10000)
    cpu.mem_write(entry, body)
    for callback in (GET, SCALE, LIGHT):
        cpu.mem_write(callback, b'\xc3')
    pointers = tuple(location(name) for name in MOUSE)

    def on_pc(uc, pc, size, _):
        if entry <= pc < entry + len(body):
            assert instructions[pc - entry].size == size
            visited.add(pc - entry)
            return
        assert uc.reg_read(REG['esp']) == STACK - 28
        args = tuple(uc.reg_read(REG[k]) for k in ('eax', 'edx', 'ebx'))
        if pc == LIGHT:
            brightness.append((motion.s32(args[0]), args[1]))
        else:
            assert pc in (GET, SCALE) and args[:2] == pointers[:2]
            if pc == GET:
                assert args[2] == pointers[2] and uc.mem_read(args[2], 2) == bytes(2)
            else:
                assert all(uc.mem_read(p, 2) == little_endian(v, 2) for p, v in zip(pointers, raw))
            for pointer, value in zip(pointers, raw if pc == GET else scaled):
                uc.mem_write(pointer, little_endian(value, 2))
            events.append(pc)
        uc.reg_write(REG['eax'], 0xa531abcd ^ seed)

    def on_write(uc, access, address, size, value, _):
        if not STACK - 28 <= address < STACK:
            events.append((address, size, value))

    def on_read(uc, access, address, size, value, _):
        assert size == 1
        indices.append(address)

    cpu.hook_add(UC_HOOK_CODE, on_pc)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    cpu.hook_add(UC_HOOK_MEM_READ, on_read, begin=location('key_fifo_write'), end=location('key_fifo_read'))
    for seed in range(count):
        memory, raw, scaled = scenario(seed)
        expected, calls, reads = predict(memory, raw, scaled)
        events, brightness, indices = [], [], []
        cpu.mem_write(DATA, bytes(memory))
        cpu.mem_write(STACK, pack('<I', STOP))
        cpu.reg_write(REG['esp'], STACK)
        registers = {k: (0xa512beef + i * 0x10203) ^ seed for i, k in enumerate(GENERAL)}
        for name, value in registers.items():
            cpu.reg_write(REG[name], value)
        cpu.reg_write(REG['eflags'], 0x202 | (seed & 0xd5))
        cpu.emu_start(entry, STOP, count=2000)
        assert cpu.reg_read(REG['eip']) == STOP and cpu.reg_read(REG['esp']) == STACK + 4
        assert all(cpu.reg_read(REG[k]) == registers[k] for k in GENERAL if k != 'eax')
        if events != expected:
            first = next((i for i, pair in enumerate(zip(events, expected)) if pair[0] != pair[1]),
                         min(len(events), len(expected)))
            raise AssertionError((seed, first, events[first:first + 3], expected[first:first + 3]))
        assert brightness == calls and indices == reads, (seed, brightness, calls, indices, reads)
    missing = sorted(set(instructions) - visited)
    assert not missing, missing
    print(f'PASS: {count} input records at {entry:#x}, {len(visited)} instructions')


def check_generated(module, blob):
    for entry in (START, 0x340000):
        body, data, code, calls = module.bind(blob, base=entry, loaded=True)
        assert (len(data), len(code), len(calls)) == (278, 0, 3)
        assert tuple(calls[site] for site in sorted(calls)) == (GET, SCALE, LIGHT)
        exercise(entry, body)


def check_objects(executable, build):
    import input_collection_layout as collector
    from check_placed_code import check_placements
    check_placements(
        executable, build, collector, replay=0x340000,
        earlier={'inpsel', 'inpcurs', 'inpacts', 'inpfifo', 'inpclamp'},
        calls=(GET, SCALE, LIGHT), shape=(215, 146), frame=(6, 7),
        sites_expected=116, data_sites=278, call_count=3, exercise=exercise,
        check_candidate=lambda entry, body: exercise(entry, body, candidate=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--build', type=Path)
    args = parser.parse_args()
    executable = args.exe.read_bytes()
    if args.build:
        check_objects(executable, args.build)
    else:
        from check_start_hook import image
        exercise(START, image(executable)[START:START + SIZE])
