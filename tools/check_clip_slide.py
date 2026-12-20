"""Check the complete clipmove calling convention, sliding and sector selection."""
from struct import calcsize, pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_getcliplines_entry import i32
from check_start_hook import DS
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY = FUNCTION_ADDRESSES['clipmove_']
SIZE = FUNCTION_ADDRESSES['getcliplines_'] - ENTRY
RAY, KEEP, INSIDE, CEIL, FLOOR = (FUNCTION_ADDRESSES[name + '_'] for name in
                                  ('raytrace', 'keepaway', 'inside', 'getceilzofslope',
                                   'getflorzofslope'))
STACK, STOP, POINT = 0x3f0000, 0x3fff00, 0x370004
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBP, reg.UC_X86_REG_EDI, reg.UC_X86_REG_ESI)
SENTINELS = (0x12124545, 0xabcd4321, 0x13572468)


def cases():
    yield dict(vector=(0, 0), sector=7)
    for vector in ((1, -1), (-1, 0), (-123456, 55555), (0, 9 << 14)):
        for mode in (0, 1, 0x100, 0x101):
            yield dict(vector=vector, mode=mode)
    yield dict(sector=-1, queue=(), inside=(), expected=-1)
    yield dict(queue=(2, 3, 1), inside=(3,), expected=3)
    yield dict(queue=(2, 1), inside=(), expected=-1, heights=(None, None, None))

    # Descending sector search. Only the strict minimum can displace a
    # previous candidate. A containing sector ends the search immediately.
    for slopes in (False, True):
        for heights, best in (
                (((-300, -150), (100, 200), None), 1),
                (((-100, -40), (100, 200), None), 0),
                (((40, 80), (-100, -40), None), 1),
                (((20, 60), (10, 70), (-100, -40)), 1),
                (((-90, 0), (100, 200), (-100, -40)), 0),
                (((0, 200), (-60, -4), None), 0),
                (((-5, 3), (-120, 20), None), 1)):
            yield dict(queue=(), inside=(), heights=heights, slopes=slopes, expected=best)

    # Each hit supplies the line vector, point of impact and keepaway adjustment.
    horizontal = ((16, 0), (2, -2), (0, 1))
    vertical = ((0, 8), (1, -2), (1, 0))
    yield dict(hits=(horizontal,))
    yield dict(hits=(vertical,), tag=42)
    yield dict(hits=(((0, 0), (2, 2), (1, 1)),))
    yield dict(hits=(((8, 0), (6, 0), (0, 0)),))
    yield dict(hits=(horizontal, vertical), vector=(6 << 14, 4 << 14))
    yield dict(hits=(horizontal, vertical), opposed=True)
    yield dict(hits=(horizontal, ((-8, 0), (4, 1), (0, 0))), opposed=True)
    yield dict(hits=(horizontal, horizontal, horizontal))
    for line in ((3, 7), (-9, -2), (12, -14), (-24, 10)):
        yield dict(hits=((line, (-2, 4), (-1, 2)),), vector=(-145678, 75233))


def projected(goal, line, hit):
    dx, dy = line
    length = dx * dx + dy * dy
    if not length:
        return goal
    numerator = ((goal[0] - hit[0]) * dx + (goal[1] - hit[1]) * dy) << 20
    quotient = abs(numerator) // length
    if numerator < 0:
        quotient = -quotient
    return tuple(p + (v * quotient >> 20) for p, v in zip(hit, line))


def run(start, code, seen, *, vector=(6 << 14, -4 << 14), sector=0, mode=0, queue=(1, 0),
        inside=(0,), heights=(), slopes=False, expected=0, hits=(), tag=-32766, opposed=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))
    paired = len(code) > SIZE

    def at(name):
        return DS + DATA_OFFSETS['_' + name]

    def write(address, fmt, *values):
        cpu.mem_write(address, pack('<' + fmt, *values))

    def read(address, fmt):
        return unpack('<' + fmt, cpu.mem_read(address, calcsize('<' + fmt)))

    write(STACK, 'I2i4I', STOP, *vector, 24, 128, 64, mode)
    write(POINT - 4, '4ihI', 1234, 0, 0, 0, sector, 0xabcddcba)
    if paired:
        # An empty sector exercises the real call, shared return and queue.
        assert sector == 0 and queue == (0,) and not hits
        write(at('headspritesect'), 'h', -1)
        write(at('clipnum'), 'h', 99)
    write(at('clipsectnum'), 'h', -1 if paired else len(queue))
    write(at('clipsectorlist'), '3h', *((-1,) * 3 if paired else queue + (-1,) * (3 - len(queue))))
    write(at('numsectors'), 'h', len(heights))
    write(at('hitwalls'), '4h', -1, -1, -1, -1)
    for j, limits in enumerate(heights):
        if limits:
            values = (999, 1111) if slopes else limits
            write(at('sector') + 40 * j + 4, '2i2h', *values, 2 * slopes, 2 * slopes)
    for i, (line, _, _) in enumerate(hits, 1):
        for field, v in zip(('clipx1', 'clipy1', 'clipx2', 'clipy2'),
                            (31, -98, 31 + line[0], -98 + line[1])):
            write(at(field) + i * 4, 'i', v)
        write(at('clipobjectval') + i * 2, 'h', tag if i == 1 else 123)

    goal = tuple(v >> 14 for v in vector)
    point = (0, 0)
    calls = []
    history = [-1] * 4
    frame = STACK - 60
    if any(vector):
        if not paired:
            calls.append((start + SIZE, (0, 0, 0, *goal, sector, 24, 128, 64, mode & 255)))
        for i, (line, hit, adjustment) in enumerate(hits, 1):
            calls.append((RAY, (*point, *goal), i, hit))
            if opposed and i == len(hits):
                break
            slide = projected(goal, line, hit)
            goal = tuple(a + b for a, b in zip(slide, adjustment))
            calls.append((KEEP, (*slide, i), goal))
            history[4 - i] = i
            point = hit
            if goal == hit:
                break
        else:
            if len(hits) < 3:
                calls.append((RAY, (*point, *goal), -1, goal))
                point = goal
        if not opposed:
            for j in queue:
                calls.append((INSIDE, (*point, j), int(j in inside)))
                if j in inside:
                    break
            else:
                for j in reversed(range(len(heights))):
                    values = heights[j]
                    calls.append((INSIDE, (*point, j), int(values is not None)))
                    if values:
                        cz, fz = values
                        if slopes:
                            calls.append((CEIL, (j, *point), cz))
                            if cz <= 0:
                                calls.append((FLOOR, (j, *point), fz))
                        if cz <= 0 <= fz:
                            break
    if opposed or not any(vector):
        expected = sector

    def step(emu, pc, size, _):
        if start <= pc < start + len(code):
            seen.add(pc - start)
            return
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, = read(sp, 'I')
        assert start <= ret < start + SIZE and calls
        dest, wanted, *out = calls.pop(0)
        assert pc == dest, (hex(pc), hex(dest))
        a, d, b, c = (i32(emu.reg_read(r)) for r in ARGS)
        result, cleanup = 0, 0
        if pc == start + SIZE:
            args = (a, d, b, c, *read(sp + 4, '6i'))
            cleanup = 24
        elif pc == RAY:
            assert (b, c) == (frame + 4, frame)
            args = (a, d, *read(c, '2i')[::-1])
            result, hit = out
            write(c, '2i', *hit[::-1])
        elif pc == KEEP:
            assert (a, d) == (frame + 12, frame + 8)
            args = (*read(d, '2i')[::-1], b)
            write(d, '2i', *out[0][::-1])
        else:
            args = (a, d, b)
            result, = out
        assert args == wanted, (hex(pc), args, wanted)
        emu.reg_write(reg.UC_X86_REG_EAX, result & 0xffffffff)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4 + cleanup)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for r, offset in zip(ARGS, (0, 4, 8, 12)):
        cpu.reg_write(r, POINT + offset)
    for r, value in zip(SAVED, SENTINELS):
        cpu.reg_write(r, value)
    cpu.emu_start(start, STOP, count=6000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 28
    assert tuple(cpu.reg_read(r) for r in SAVED) == SENTINELS
    assert i32(cpu.reg_read(reg.UC_X86_REG_EAX)) == (tag if hits else 0)
    assert not calls, calls
    if paired:
        assert SIZE in seen
        assert read(at('clipnum'), 'h') == (0,)
        assert read(at('clipsectnum'), 'h') == (1,)
        assert read(at('clipsectorlist'), '3h') == (0, -1, -1)
    assert read(POINT - 4, '4ihI') == (1234, *point, 0, expected, 0xabcddcba)
    assert read(at('hitwalls'), '4h') == tuple(history)


def exercise(start, code):
    assert len(code) > SIZE
    run(start, code, set(), queue=(0,))
    code = code[:SIZE]
    seen = set()
    for i, options in enumerate(cases(), 1):
        try:
            run(start, code, seen, **options)
        except Exception as exc:
            raise AssertionError((i, options, exc)) from exc
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    assert sum(size for _, size, _, _ in instructions) == SIZE
    missing = [hex(pc) for pc, _, _, _ in instructions if pc not in seen]
    assert not missing, missing
    print(f'PASS: clipmove at {start:#x}, {i} cases, {len(seen)} instructions')
