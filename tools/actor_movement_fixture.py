"""Exercise both actor movement routines with the original register ABI."""
from struct import calcsize, pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES


STACK, STOP = 0x3ff000, 0x3fff00
ACTOR, SLOT, TILE = 17, 37, 1200
SCRATCH = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (*SCRATCH[2:], reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
CALLEES = ('rand', 'play_sound', 'ksqrt', 'getangle', 'abs', 'adjust_status_value',
           'clipmove', 'changespritesect', 'route_actor_toward_target', 'labs')


def data(name):
    return DS + DATA_OFFSETS['_' + name]


def execute(memory, routine, entry, scenarios, *, profile='actor', idle=55, coverage=None,
            ordered_stores=False):
    """The two profiles share the sprite, but own separate timers and actions."""
    action = data(profile + '_action') + 2 * ACTOR
    last_frame = data(profile + '_last_frame_clock') + 4 * ACTOR
    frame_counter = data(profile + '_frame_counter') + 4 * ACTOR
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(entry, routine)
    read, write = cpu.reg_read, cpu.reg_write
    eax, edx, ebx, ecx = SCRATCH
    sp = reg.UC_X86_REG_ESP
    sprite = data('sprite') + 44 * SLOT
    dirty, calls, visited = set(), [], set()

    def put(ptr, fmt, *values):
        cpu.mem_write(ptr, pack('<'+fmt, *values))

    def get(ptr, fmt):
        return unpack('<'+fmt, cpu.mem_read(ptr, calcsize('<'+fmt)))[0]

    def capture(machine, access, address, size, value, user):
        dirty.update(range(address, address + size))
        if ordered_stores:
            calls.append(('store', address, size, value & ((1 << (size * 8)) - 1)))

    def record(machine, address, size, name):
        visited.add(name)
        args = tuple(read(r) for r in SCRATCH)
        if name == 'rand':
            value = next(rolls)
            calls.append((name, value))
            write(eax, value)
        elif name in ('abs', 'labs'):
            value = args[0] if args[0] < 0x80000000 else args[0] - 0x100000000
            calls.append((name, value))
            write(eax, abs(value))
        elif name == 'ksqrt':
            calls.append((name, args[0]))
            write(eax, distance)
        elif name == 'getangle':
            calls.append((name, *args[:2]))
            write(eax, 0xcafe0000 | angle)
        elif name == 'clipmove':
            x, y, z, sector = args
            coords = (get(x, 'i'), get(y, 'i'), get(z, 'i'), get(sector, 'h'))
            stack = unpack('<6I', cpu.mem_read(read(sp)+4, 24))
            assert coords == (1800, -701, 30000, 2) and stack[2:] == (52, 7296, 3648, 0)
            calls.append((name, coords, stack))
            put(x, 'i', 1822)
            put(y, 'i', -906)
            put(z, 'i', 30500)
            put(sector, 'h', dest)
        elif name == 'changespritesect':
            calls.append((name, *args[:2]))
        elif name == 'adjust_status_value':
            calls.append((name, args[0]))
        elif name == 'route_actor_toward_target':
            calls.append((name, *args, get(data('actor_target'), 'h')))
        else:
            assert name == 'play_sound'
            calls.append((name, *args))

    cpu.hook_add(UC_HOOK_MEM_WRITE, capture, begin=DS, end=0x31ffff)
    for name in CALLEES:
        at = FUNCTION_ADDRESSES[name + '_']
        cpu.mem_write(at, b'\xc2\x18\x00' if name == 'clipmove' else b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, record, user_data=name, begin=at, end=at)

    if coverage is not None:
        def instruction(machine, address, size, user):
            coverage.add(address)

        cpu.hook_add(UC_HOOK_CODE, instruction, begin=entry, end=entry + len(routine) - 1)

    for case in scenarios():
        angle = case.get('angle', 22)
        distance = case.get('distance', 851)
        dest = case.get('dest', 4)
        rolls = iter(case.get('rolls', (17, 19, 3, 2)))
        for ptr in dirty:
            cpu.mem_write(ptr, memory[ptr:ptr+1])
        dirty.clear()
        calls.clear()
        put(data('actor_sprite_index') + 2*ACTOR, 'h', SLOT)
        put(data('actor_kind') + ACTOR, 'B', case.get('kind', 0))
        put(action, 'h', case.get('action', 0))
        put(last_frame, 'I', (3-case.get('age', 5)) & 0xffffffff)
        put(data('actor_clock'), 'i', 3)
        put(frame_counter, 'i', case.get('counter', 0))
        put(data('actor_z_offset') + 4*ACTOR, 'i', -72)
        put(data('player_x'), 'i', case.get('px', 1750))
        put(data('player_y'), 'i', case.get('py', -400))
        put(data('player_z'), 'i', 30000 - case.get('delta_z', 101))
        put(data('player_sector'), 'h', 7)
        put(data('player_angle'), 'h', 0)
        put(data('player_horizon'), 'i', case.get('horizon', 100))
        put(data('player_hit_timer'), 'h', case.get('timer', 0))
        put(data('force_attack_frame'), 'h', case.get('force', 0))
        put(data('defer_mode_change'), 'h', case.get('defer', 0))
        put(data('advance_clock'), 'h', case.get('advance', 0))
        put(data('ticks_per_step'), 'i', case.get('ticks', 4))
        put(sprite, 'iii', 1800, -701, 30000)
        put(sprite + 14, 'h', TILE + case.get('tile', idle))
        put(sprite + 18, 'B', 13)
        put(sprite + 21, 'B', 19)
        put(sprite + 24, 'hhh', 2, 1, 1801)
        put(data('sintable') + 2*((1801 + 1024) & 2047), 'h', 900)
        put(data('sintable') + 2*((1801 + 512) & 2047), 'h', -671)
        put(data('tilesizy') + 2*TILE, '72h', *range(16, 88))
        for number in (-1, 2, 4):
            sector = data('sector') + 40*number
            put(sector + 8, 'i', 31000 + (case.get('rise', 0) if number == dest else 0))
            put(sector + 36, 'H', case.get('tag', 0))
        for n, r in enumerate(SAVED):
            write(r, 0xdead0100 + n)
        write(eax, 0xbeef0000 | ACTOR)
        write(edx, 0x12340000 | TILE)
        cpu.mem_write(STACK-128, b'\xcc'*128)
        put(STACK, 'I', STOP)
        write(sp, STACK)
        cpu.emu_start(entry, STOP, count=2000)
        assert read(reg.UC_X86_REG_EIP) == STOP and read(sp) == STACK+4, case
        assert all(read(r) == 0xdead0100+n for n, r in enumerate(SAVED)), case
        yield case, tuple(calls), {p: get(p, 'B') for p in dirty}
    assert visited == set(CALLEES), visited
