"""Check one complete board update including interactions between its phases."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY, SIZE = 0x2a56e, 3579
STACK, STOP = 0x3ff000, 0x3fff00
FRAME = STACK - 24 - 44
MASK = 0xffffffff
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = ARGS[1:] + (reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
CALLS = dict(activatehitag=3, classify_sector_hit=1, handle_board_sector_event=1,
             warpsprite=1, dragpoint=2, setsprite=2, krand=2, wsayfollow=2,
             rotatepoint=3, testneighborsectors=1, clipinsidebox=1, stopinterpolation=2)


def cases():
    yield dict(empty=True)
    yield dict(tag=1, direction=-1, clock=100)
    yield dict(tag=2, clock=63, neighbor=True)
    yield dict(tag=10, clock=127)
    yield dict(tag=10, same=True)
    yield dict(tag=0, same=True, move=False)
    for speed, delta, pause, goal in (
            (12, 5000, 720, 1), (-12, -5000, 720, 1), (256, 4097, 123, 1),
            (-256, -4097, 122, 1), (3, 4096, 720, 1), (-3, -4096, 720, 1),
            (-3, 0, 120, 1), (3, 0, 119, 1), (2, 0, 720, 1),
            (1, 1, 3, 1), (-1, -1, 2, 0), (1, 0, 2, 2),
            (-1, 4, 0, 1), (1, -1, 0, 1), (0, 0, 0, 1),
            (2, 16, 122, 1), (-2, -16, 123, 1), (-1, 2048, 0, 1)):
        yield dict(train=(speed, delta, pause, goal))
    for door in ('idle', 'open', 'close', 'hit', 'hit twice', 'back to closed', 'back to open'):
        yield dict(door=door, neighbor=True)
    yield dict(door='hit', neighbor=False, forward=True, tag=10, direction=-1, train=(-4, -8, 121, 2))


def run(code, base, seen, *, empty=False, tag=0, same=False, move=True, clock=17, direction=1,
        train=(5, 9, 720, 1), door='moving', neighbor=False, forward=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(base, bytes(code))

    def addr(name):
        return DS + DATA_OFFSETS['_' + name]

    def put(location, fmt, *values):
        cpu.mem_write(location, pack('<' + fmt, *values))

    def get(location, fmt):
        return unpack('<' + fmt, cpu.mem_read(location, dict(i=4, h=2, B=1)[fmt]))[0]

    def short(name, value, i=0):
        put(addr(name) + 2 * i, 'h', value)

    def long(name, value, i=0):
        put(addr(name) + 4 * i, 'i', value)

    def sector(i):
        return addr('sector') + 40 * i

    def wall(i):
        return addr('wall') + 32 * i

    def sprite(i):
        return addr('sprite') + 44 * i

    # A single nonzero linked slot visits a trigger, platform, door and train.
    player, icon = 3, 13
    short('connecthead', -1 if empty else player)
    short('connectpoint2', -1, player)
    short('cursectnum', 1, player)
    short('ocursectnum', int(same), player)
    short('playersprite', icon, player)
    put(addr('current_board'), 'b', -2)
    long('lockclock', clock)
    x, y, z, angle = 101, 211, -81, 1000
    long('posx', x, player)
    long('posy', y, player)
    long('posz', z, player)
    short('ang', angle, player)
    put(sector(1) + 34, '2h', tag, 0x12ab)
    put(sector(4) + 36, 'h', 0x2345)
    for i, first, n in ((1, 1, 2), (3, 9, 2), (4, 11, 3), (5, 14, 2)):
        put(sector(i), '2h', first, n)
    put(sector(1) + 8, 'i', 811)
    for i in (1, 2):
        put(wall(i), '2i', 100 * i, 100 * i + 10)
    if not empty:
        for name in ('warpsector', 'xpanningsector', 'ypanningwall', 'floorpanning',
                     'turnsprite', 'swing', 'revolve', 'subwaytrack'):
            short(name + 'cnt', 1)
        short('dragsectorcnt', int(move))
    for name, i in dict(warpsector=1, xpanningsector=1, ypanningwall=2,
                        turnsprite=2, floorpanning=1, dragsector=1).items():
        short(name + 'list', i)
    put(sprite(2) + 28, 'h', 2042)
    short('dragxdir', -2 * direction)
    short('dragydir', -2 * direction)
    for axis in ('x', 'y'):
        long('drag' + axis + '1', 120 if direction > 0 else 0)
        long('drag' + axis + '2', 400 if direction > 0 else 101)
    long('dragfloorz', 4000)
    short('sintable', -511, (clock << 4) & 2047)
    short('swingsector', 2 if neighbor else 1)
    short('swingangopendir', 1 if forward else -1)
    start = 100
    increment = int(door != 'idle')
    opened = dict(open=112).get(door, 100 if door == 'back to open' else 200)
    closed = dict(close=112).get(door, 100 if door == 'back to closed' else 20)
    short('swingang', start)
    short('swinganginc', increment)
    short('swingangopen', opened)
    short('swingangclosed', closed)
    for i in range(5):
        short('swingwall', 4 + i, i)
        long('swingx', 900 + i, i)
        long('swingy', 800 + i, i)

    short('revolvesector', 3)
    short('revolveang', 9)
    long('revolvepivotx', 123)
    long('revolvepivoty', -237)
    for i in range(2):
        long('revolvex', 1100 + i, i)
        long('revolvey', 1200 + i, i)

    speed, delta, pause, goal = train
    step = speed if abs(speed) > 2 else 0
    short('subwaytracksector', 4)
    short('subwaytracksector', 5, 1)
    short('subwaynumsectors', 2)
    long('subwayvel', speed)
    long('subwayx', 600)
    long('subwaygoalstop', goal)
    long('subwaystop', 600 + step + delta, goal)
    long('subwaystopcnt', 3)
    long('subwaypausetime', pause)
    for axis in ('x', 'y'):
        long('subwaytrack' + axis + '1', 10)
        long('subwaytrack' + axis + '2', 400)
    for i in range(11, 16):
        put(wall(i), '2i', 50 + i, 100 if i != 12 else 400)
    short('headspritesect', 6, 5)
    short('nextspritesect', 10, 6)
    short('nextspritesect', -1, 10)
    for i in (6, 10):
        put(sprite(i), 'i', 300 + i)

    # Predict the trace independently of instruction offsets and check every
    # argument, including the stack arguments of the two mixed calling conventions.
    expected = []

    def emit(name, *args, result=0):
        expected.append((name, tuple(arg & MASK for arg in args), result))

    def sound():
        emit('krand', result=0x2a4)
        emit('wsayfollow', addr('door_close_sound'), 0xfa4, 256, addr('swingx'), addr('swingy'), 0)

    def rotate(turn):
        for k in (1, 2, 3):
            emit('rotatepoint', 900, 800, 900 + k, 800 + k, turn, wall(4 + k), wall(4 + k) + 4)

    theta = start
    if not empty:
        if tag == 1 or (tag == 2 and not same):
            emit('activatehitag', 0xab)
        if not same:
            emit('classify_sector_hit', 1, result=1)
            emit('handle_board_sector_event', -2, 1)
        if tag == 10 and not same:
            emit('warpsprite', icon)
            x, y, z, angle = 111, 139, -1111, 889
        if move:
            shift = direction * 16
            for i in (1, 2):
                emit('dragpoint', i, 100 * i + shift, 100 * i + 10 + shift)
            x += shift
            y += shift
            emit('setsprite', icon, x, y, z + 8192)
        if increment:
            theta += 12
            if theta == closed:
                sound()
            if theta in (closed, opened):
                increment = 0
            rotate(theta)
        if increment:
            if neighbor:
                emit('testneighborsectors', 1, 2, result=1)
            hits = {'hit': 1, 'hit twice': 2, 'back to closed': 1, 'back to open': 1}.get(door, 0)
            for n in range(hits):
                emit('clipinsidebox', x, y, 7 + int(forward), 128, result=1)
                increment, theta = -1, start + n
                rotate(theta)
                if theta == closed:
                    sound()
                if theta in (closed, opened):
                    increment = 0
                    break
            if increment:
                for k in (3, 2, 1, 0):
                    emit('clipinsidebox', x, y, 4 + int(forward) + k, 128)
        if not increment:
            for i in (5, 6, 7):
                emit('stopinterpolation', wall(i))
                emit('stopinterpolation', wall(i) + 4)
        for k in (0, 1):
            emit('rotatepoint', 123, -237, 1100 + k, 1200 + k, 2045, FRAME + 4, FRAME)
            emit('dragpoint', 9 + k, 3145 + k, -845 + k)
        if step:
            x += step
            emit('setsprite', icon, x, y, z + 8192)
        if abs(delta) > 4096:
            speed += int(delta > 0 and speed < 256) - int(delta < 0 and speed > -256)
        elif delta:
            speed = (delta >> 4) + (1 if delta > 0 else -1)
        if train[0] < 0 <= speed:
            speed = -1
        if train[0] > 0 >= speed:
            speed = 1
        if abs(speed) <= 2 and abs(delta) < 2048:
            if pause == 720 or 120 <= pause < 123:
                emit('activatehitag', 0x45)
            pause -= 3
            if pause < 0:
                pause = 720
                goal += (speed > 0) - (speed < 0)
                if goal < 0:
                    goal, speed = 1, 1
                elif goal >= 3:
                    goal, speed = 1, -1

    def check(actual, wanted, field):
        if actual != wanted:
            raise ValueError(f'{field}: {actual!r} != {wanted!r}')

    def callback(uc, pc, size, name):
        if not expected:
            raise ValueError(f'unexpected {name}')
        want, args, result = expected.pop(0)
        check(name, want, 'call')
        sp = uc.reg_read(reg.UC_X86_REG_ESP)
        extra = max(len(args) - 4, 0)
        values = tuple(uc.reg_read(r) for r in ARGS[:len(args)])
        if extra:
            values += unpack('<' + 'I' * extra, uc.mem_read(sp + 4, 4 * extra))
        check(values, args, name)
        if name == 'rotatepoint':
            put(args[5], 'I', (args[2] + args[4]) & MASK)
            put(args[6], 'I', (args[3] - args[4]) & MASK)
        elif name == 'warpsprite':
            put(sprite(icon), '3i', 111, 139, -1111)
            put(sprite(icon) + 24, 'h', 1)
            put(sprite(icon) + 28, 'h', 889)
        elif name == 'dragpoint':
            put(wall(args[0]), '2I', *args[1:])
        elif name == 'setsprite':
            put(sprite(icon), '3I', *args[1:])
        uc.reg_write(reg.UC_X86_REG_EAX, result)
        uc.reg_write(reg.UC_X86_REG_ESP, sp + 4 + extra * 4)
        uc.reg_write(reg.UC_X86_REG_EIP, get(sp, 'i'))

    for name in CALLS:
        pc = FUNCTION_ADDRESSES[name + '_']
        cpu.hook_add(UC_HOOK_CODE, callback, name, pc, pc)
    cpu.hook_add(UC_HOOK_CODE, lambda uc, pc, size, _: seen.add(pc - base), None, base, base + SIZE - 1)
    put(STACK, 'I', STOP)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for r in SAVED:
        cpu.reg_write(r, 0x10000 + r)
    cpu.emu_start(base, STOP, count=80000)
    check(cpu.reg_read(reg.UC_X86_REG_EIP), STOP, 'return')
    check(cpu.reg_read(reg.UC_X86_REG_ESP), STACK + 4, 'stack')
    for r in SAVED:
        check(cpu.reg_read(r), 0x10000 + r, f'register {r}')
    check(expected, [], 'missing calls')
    for axis, value in zip('xyz', (x, y, z)):
        check(get(addr('pos' + axis) + 4 * player, 'i'), value, 'player ' + axis)
    check(get(addr('ang') + 2 * player, 'h'), angle, 'player angle')
    clear = tag == 1 and not empty
    check(get(sector(1) + 34, 'h'), 0 if clear else tag, 'tag')
    check(get(sector(1) + 36, 'h'), 0x1200 if clear else 0x12ab, 'hitag')
    check(get(sector(1) + 8, 'i'), 3936 if move and not empty else 811, 'floor')
    check(get(addr('swingang'), 'h'), theta, 'door angle')
    check(get(addr('swinganginc'), 'h'), increment, 'door increment')
    check(get(addr('revolveang'), 'h'), 9 if empty else 2045, 'revolution')
    if not empty:
        if move or step:
            check(get(sprite(icon) + 28, 'h'), angle, 'sprite angle')
            check(get(sprite(icon) + 8, 'i'), z + 8192, 'sprite height')
        shade = (clock & 127) >> 2
        for loc in (sector(1) + 20, sector(1) + 28, wall(1) + 20, wall(2) + 20):
            check(get(loc, 'B'), min(shade, 31 - shade), 'shade')
        for loc in (sector(1) + 30, sector(1) + 31, wall(1) + 24, wall(2) + 24):
            check(get(loc, 'B'), (clock >> 2) & 255, 'panning')
        check(get(wall(2) + 25, 'B'), ~clock & 255, 'wall y panning')
        check(get(sprite(2) + 28, 'h'), 6, 'turn')
    else:
        step = 0
    for i in range(11, 16):
        check(get(wall(i), 'i'), 50 + i + (step if i != 12 else 0), 'wall x')
    for i in (6, 10):
        check(get(sprite(i), 'i'), 300 + i + step, 'train sprite x')
    for name, value in dict(x=600 + step, vel=speed, goalstop=goal, pausetime=pause).items():
        check(get(addr('subway' + name), 'i'), value, name)


def exercise(code, base):
    seen = set()
    for count, params in enumerate(cases(), 1):
        try:
            run(code, base, seen, **params)
        except Exception as exc:
            raise ValueError(f'tagcode {params} at {base:#x}: {exc}') from exc
    decoded = {pc for pc, _, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(bytes(code), 0)}
    if len(decoded) != 871 or seen != decoded:
        raise ValueError(f'{len(seen)}/{len(decoded)} instructions, difference {sorted(decoded ^ seen)}')
    return count


def bound(blob, base=ENTRY, loaded=False):
    from bind_melee_group import bind_switch_groups
    code, data, local, calls = bind_switch_groups(
        blob, base=base, loaded=loaded, tables=[(0, 0, SIZE, 'tagcode_')],
        data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
    assert (len(code), len(data), len(local), len(calls)) == (SIZE, 253, 0, 21)
    assert Counter(calls.values()) == {FUNCTION_ADDRESSES[name + '_']: n for name, n in CALLS.items()}
    return code, data, calls


def check_bundled(executable, build):
    import board_update_layout as layout
    from le_fixups import read_le_fixups
    from verify_c_leaf import bind_leaf_details, verify_leaf_relocations
    blob = (build / (layout.OWNER + '.obj')).read_bytes()
    code, data, calls = bound(blob)
    raw = ENTRY + 0x25600
    assert code == executable[raw:raw + SIZE]
    fields = read_le_fixups(executable)['pointers']
    verify_leaf_relocations(code, data, fields, ENTRY)
    loaded = image(executable)[ENTRY:ENTRY + SIZE]
    for base in (ENTRY, 0x330000):
        candidate = bound(blob, base, True)[0]
        if base == ENTRY:
            assert candidate == loaded
        count = exercise(candidate, base)
        print(f'PASS: board update at {base:#x}, {count} cases, 871 instructions')
    edges = {a for a, _, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(bytes(code), 0)} | {SIZE}
    picked = set()
    for name, unit, dest, source, count in layout.placements():
        assert unit == layout.OWNER and dest == source and dest in edges and dest + count in edges
        assert not picked.intersection(range(dest, dest + count))
        picked.update(range(dest, dest + count))
        part, refs = bind_leaf_details(blob, name, DATA_OFFSETS, address=ENTRY + dest,
                                       functions=FUNCTION_ADDRESSES)
        assert part == code[dest:dest + count]
        verify_leaf_relocations(part, refs, fields, ENTRY + dest)
    assert (len(picked), len(picked.intersection(data)), len(picked.intersection(calls))) == (3577, 253, 21)
    assert set(range(SIZE)) - picked == {0xd18, 0xd19}
    print('PASS: two board update spans and the independent C negation')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check_bundled(args.executable.read_bytes(), args.build)
