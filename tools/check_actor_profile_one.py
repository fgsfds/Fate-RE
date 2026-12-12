"""Compare whole C actor behavior with the linked routine and validate each placement."""
import argparse
from collections import Counter
from pathlib import Path
from struct import calcsize, pack, pack_into, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn import x86_const as reg

from actor_profile_one import BASE, PUBLIC, COMPILED_SIZE, SIZE, placements
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from omf_fixups import read_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


STACK, STOP = 0x3ff000, 0x3fff00
ACTOR, SLOT, TILE = 17, 37, 1200
SCRATCH = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (*SCRATCH[2:], reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
CALLEES = ('rand', 'play_sound', 'ksqrt', 'getangle', 'abs', 'adjust_status_value',
           'clipmove', 'changespritesect', 'route_actor_toward_target', 'labs')


def data(name):
    return DS + DATA_OFFSETS['_' + name]


def cases():
    yield dict(kind=3)
    for kind in (0, 1, 4):
        yield dict(tile=64, kind=kind)
    for kind in (4, 5):
        for defer, roll in ((1, 0), (0, 1), (0, 3)):
            yield dict(kind=kind, defer=defer, rolls=(roll, 3))
    for tile in (69, 70):
        for age in (60, 61, 200, 201):
            yield dict(tile=tile, age=age)
        yield dict(tile=tile, force=1)
        for horizon in (79, 84, 99, 101, 116, 121):
            yield dict(tile=tile, horizon=horizon, age=180)
    for tile in (59, 60, 61, 63, 65, 66, 67, 68):
        for age in (10, 11, 20, 21):
            yield dict(tile=tile, age=age)
    for dest, rise, tag in ((-1, 0, 0), (2, 0, 0), (4, 3071, 0),
                            (4, 3072, 0), (4, -1, 0x8000)):
        for action in (0, 1, 2):
            yield dict(tile=55 if action else 65, action=action, dest=dest, rise=rise, tag=tag)
    for action in (1, 2):
        for age in (49, 50):
            yield dict(action=action, age=age)
    for distance in (285, 286, 384, 385, 400, 401, 600, 601, 849, 850):
        for roll in (0, 1, 15, 16):
            yield dict(distance=distance, advance=1, rolls=(roll, 16))
    for delta_z in (4999, 5000):
        for strike in (15, 16, 30, 31):
            for roll in (0, 1):
                yield dict(distance=285, advance=1, delta_z=delta_z, rolls=(63, strike, roll, 7))
    for angle in (59, 60, 1024, 1987, 1988, 2047):
        for timer in (-1, 0):
            yield dict(distance=280, advance=1, angle=angle, timer=timer, rolls=(31, 31))


def execute(memory, routine):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(BASE, routine)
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

    for case in cases():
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
        put(data('actor_action') + 2*ACTOR, 'h', case.get('action', 0))
        put(data('actor_last_frame_clock') + 4*ACTOR, 'I', (3-case.get('age', 5)) & 0xffffffff)
        put(data('actor_clock'), 'i', 3)
        put(data('actor_z_offset') + 4*ACTOR, 'i', -72)
        put(data('player_x'), 'i', 1750)
        put(data('player_y'), 'i', -400)
        put(data('player_z'), 'i', 30000 - case.get('delta_z', 101))
        put(data('player_sector'), 'h', 7)
        put(data('player_angle'), 'h', 0)
        put(data('player_horizon'), 'i', case.get('horizon', 100))
        put(data('player_hit_timer'), 'h', case.get('timer', 0))
        put(data('force_attack_frame'), 'h', case.get('force', 0))
        put(data('defer_mode_change'), 'h', case.get('defer', 0))
        put(data('advance_clock'), 'h', case.get('advance', 0))
        put(data('ticks_per_step'), 'i', 4)
        put(sprite, 'iii', 1800, -701, 30000)
        put(sprite + 14, 'h', TILE + case.get('tile', 55))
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
        cpu.emu_start(BASE, STOP, count=2000)
        assert read(reg.UC_X86_REG_EIP) == STOP and read(sp) == STACK+4, case
        assert all(read(r) == 0xdead0100+n for n, r in enumerate(SAVED)), case
        yield case, tuple(calls), {p: get(p, 'B') for p in dirty}
    assert visited == set(CALLEES), visited


def check(executable, build):
    memory = image(executable)
    obj = (build/'act1m1.obj').read_bytes()
    code, refs = bind_leaf_details(obj, PUBLIC, DATA_OFFSETS, address=BASE, functions=FUNCTION_ADDRESSES)
    assert len(code) == COMPILED_SIZE and len(read_fixups(obj)) == 179
    pointers = read_le_fixups(executable)['pointers']
    original = memory[BASE:BASE+SIZE]
    all_data = Counter(v for p, v in pointers.items() if BASE <= p < BASE + SIZE)
    assert len(refs) == 156 and Counter(v+DS for v in refs.values()) == all_data
    candidate = bytearray(code)
    for site, target in refs.items():
        pack_into('<I', candidate, site, DS + target)

    def targets(block):
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        return [int(ops, 0) for _, _, mnemonic, ops in md.disasm_lite(block, BASE) if mnemonic == 'call']

    assert len(targets(original)) == 23 and targets(original) == targets(candidate)
    nbytes = nsites = 0
    for symbol, address, size, _, _ in placements():
        part, fields = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                         functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert part == executable[start:start+size], symbol
        verify_leaf_relocations(part, fields, pointers, address)
        nbytes += size
        nsites += len(fields)
    assert (nbytes, nsites) == (1947, 129)
    count = 0
    for left, right in zip(execute(memory, original), execute(memory, bytes(candidate)), strict=True):
        assert left == right, (left, right)
        count += 1
    print(f'PASS: {count} complete actor cases per image, {nbytes} placed C bytes and {nsites} LE sites')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
