"""Exercise getcliplines and the shared clipmove return with independent geometry."""
import argparse
from pathlib import Path
from struct import calcsize, pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

import check_clip_slide as slide
from check_getcliplines_entry import SQRT_BYTES, SQRT_VALUES, i32
from check_getcliplines_wall_sprite_lines import lines_for_sprite
from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
from verify_historical_cliplines import ENTRY, SIZE

STACK, STOP = 0x3f0000, 0x3fff00
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBP, reg.UC_X86_REG_EDI, reg.UC_X86_REG_ESI)
SENTINELS = (0x12345678, 0xaaccee44, 0x12344321)
RAY, FLOOR, CEILING, ADD, BOX, RESTORE = (FUNCTION_ADDRESSES[name + '_'] for name in
                                         ('rintersect', 'getflorzofslope', 'getceilzofslope',
                                          'addclipline', 'clipinsideboxline', 'clipmove_return'))
SINE = (0, 11585, 16384, 11585, 0, -11585, -16384, -11585)
RIGHT = (8, -64, 8, 64)


def cases():
    yield dict(sector=-1)
    yield dict()
    for edge in (RIGHT, (-8, 64, -8, -64), (-64, -8, 64, -8), (64, 8, -64, 8),
                 (4, -24, 12, 24), (-4, 24, -12, -24)):
        yield dict(edges=(edge,), neighbor=-1, edit=1, block=True)
        yield dict(edges=(edge,), delta=(-9, -12), flags=1, block=True, hit=None, ceiling_test=False)
        yield dict(edges=(edge[2:] + edge[:2],), skip=True)
    for x, y in ((-3010, 0), (3010, 0), (0, -3010), (0, 3010)):
        yield dict(edges=((x, y, x + 1, y - 1),), skip=True)
    yield dict(edges=((1020, -1200, 1200, -1020),), skip=True)
    yield dict(edges=(RIGHT, RIGHT))
    yield dict(edges=(RIGHT,), delta=(-4000, 2100), hit=None)
    yield dict(edges=(RIGHT,), mode=1, flags=64, block=True, ceiling_test=False)
    yield dict(edges=(RIGHT,), mode=2, flags=65)
    yield dict(edges=(RIGHT,), flags=64)
    yield dict(edges=(RIGHT,), mode=1, flags=1)
    for floor in (True, False):
        for height in (95, 96, 3800, 3840):
            limits = (-4096, height) if floor else (-height, 4096)
            yield dict(edges=(RIGHT,), limits=limits, block=height < 96,
                       ceiling_test=not floor or height >= 96)
        yield dict(edges=(RIGHT,), limits=(-32, 32), edit=1)
        yield dict(edges=(RIGHT,), limits=(-32, 32), parallax=(1, 1))

    def sprite(status, x=0, y=0, z=0, angle=0):
        return x, y, z, status, angle

    yield dict(edges=(RIGHT,), sprites=(sprite(1), sprite(1, 8, 12)), sprite_sector=1)
    yield dict(edges=(RIGHT,), flags=1, block=True, ceiling_test=False, sprites=(sprite(1),), sprite_sector=1)
    yield dict(sprites=(sprite(0), sprite(256), sprite(49), sprite(1)))
    yield dict(sprites=(sprite(1), sprite(256)), mode=1)
    yield dict(sprites=(sprite(257),), mode=2)
    yield dict(sprites=(sprite(1),), delta=(-300, -400))
    yield dict(sprites=(sprite(17),), delta=(50000, 1))
    yield dict(sprites=(sprite(17),), delta=(-1700, 3000), origin=(30, -70, -15))
    yield dict(sprites=(sprite(17),), delta=(0, 0))
    yield dict(edges=(RIGHT,), neighbor=-1, block=True, ceiling_test=False)
    yield dict(origin=(32, -127, 32), sprites=(sprite(1, 32, -127, 32),))
    for x, y in ((-1054, 0), (1057, 0), (0, -1054), (0, 1058)):
        yield dict(sprites=(sprite(1, x, y),))
    for flags in (1, 17, 33):
        for z in (-97, -96, -95, 95, 96, 223, 224):
            yield dict(sprites=(sprite(flags, z=z),))
        for angle in range(0, 2048, 256):
            for x, y in ((-100, -91), (101, -92), (-102, 93), (103, 94)):
                yield dict(sprites=(sprite(flags | 128 | 12, x, y, 12, angle),), animation=(-3, 2))
        yield dict(sprites=(sprite(flags, x=4, y=3),), line_hit=False)
    for status in (17, 81, 33, 97, 105):
        for x, y in ((0, 0), (-64, 0), (0, 64), (64, -64)):
            for z in (-1, 1):
                yield dict(sprites=(sprite(status, x, y, z),))


def wall_lines(edge, delta, distance):
    x1, y1, x2, y2 = edge
    gx, gy = delta
    a = -distance if gx < 0 else distance
    b = -distance if gy < 0 else distance
    for x, y in ((x1, y1), (x2, y2)):
        yield x - a, y - a, x - a, y + a
    for x, y in ((x1, y1), (x2, y2)):
        yield x + b, y - b, x - b, y - b
    sx = -distance if y2 > y1 else distance
    sy = -distance if x2 < x1 else distance
    yield x1 + sx, y1 + sy, x2 + sx, y2 + sy


def sprite_calls(sprite, tag, mode, origin, delta, animation, box, line_hit, distance):
    x, y, z, status, angle = sprite
    ox, oy, oz = origin
    if not status & {0: 1, 1: 256}.get(mode, 0):
        return
    kind = status & 48
    if kind == 48:
        return
    if kind != 32:
        bottom = z + (64 if status & 128 else 0) - animation[1] * 16
        if not bottom - 128 - 96 < oz < bottom + 96:
            return
    if kind == 0:
        cx, cy, rad = box
        if abs(cx - x) <= rad and abs(cy - y) <= rad:
            a, b = ((-1 if h < 0 else 1) * (8 + distance) for h in delta)
            yield ADD, (x - a, y - a, x - a, y + a, tag)
            yield ADD, (x + b, y - b, x - b, y - b, tag)
        return

    def sine(n):
        return SINE[(angle // 256 + n) % 8]

    def segment(p, q):
        return BOX, (*box[:2], *p, *q, box[2])

    offset = -animation[0] if status & 4 else animation[0]
    if kind == 16:
        ux, uy = sine(0) * 8, sine(-2) * 8
        p = x - (ux * (8 + offset) >> 16), y - (uy * (8 + offset) >> 16)
        q = p[0] + (ux * 16 >> 16), p[1] + (uy * 16 >> 16)
        yield segment(p, q)
        if line_hit:
            a, b = sine(3) * distance >> 14, sine(1) * distance >> 14
            for line, _ in lines_for_sprite(p, q, (ox, oy), a, b, status):
                yield ADD, (*line, tag)
        return

    if abs(z - oz) >= 96 or (status & 64 and (oz > z) == (not status & 8)):
        return
    # Construct the floor rectangle from two perpendicular axes. A visible
    # edge is tested in reverse order before expanding the two corners.
    s, c = sine(0), sine(2)
    width = (8 + offset) * 8
    height = (4 + (-animation[1] if status & 8 else animation[1])) * 4
    px = x + ((s * width + c * height) >> 16)
    py = y + ((s * height - c * width) >> 16)
    ux, uy = -(s * 128 >> 16), c * 128 >> 16
    vx, vy = -(c * 32 >> 16), -(s * 32 >> 16)
    corners = ((px, py), (px + ux, py + uy), (px + ux + vx, py + uy + vy), (px + vx, py + vy))
    a, b = sine(1) * distance >> 14, sine(-1) * distance >> 14
    expanded = [(u + dx, v + dy) for (u, v), (dx, dy) in
                zip(corners, ((a, b), (-b, a), (-a, -b), (b, -a)))]
    for pair in ((0, 2), (1, 3)):
        for i in pair:
            j = (i + 1) % 4
            u, v = corners[i]
            r, t = corners[j]
            if (u - ox) * (t - oy) < (r - ox) * (v - oy):
                yield segment(corners[j], corners[i])
                if line_hit:
                    yield ADD, (*expanded[j], *expanded[i], tag)
                break


def run(start, code, seen, tail, *, origin=(0, 0, 0), delta=(3, 4), sector=0, mode=0,
        edges=(), neighbor=1, flags=0, edit=0, limits=(-4096, 4096), parallax=(0, 0),
        hit=(8, 7), block=False, ceiling_test=True, skip=False,
        sprites=(), animation=(0, 0), sprite_sector=0, line_hit=True):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))
    restore = start - 6
    if tail:
        cpu.mem_write(restore, tail)

    def at(name):
        return DS + DATA_OFFSETS['_' + name]

    def write(addr, fmt, *values):
        cpu.mem_write(addr, pack('<' + fmt, *values))

    def read(addr, fmt):
        return unpack('<' + fmt, cpu.mem_read(addr, calcsize('<' + fmt)))

    x, y, z = origin
    gx, gy = delta
    distance = 16
    write(STACK, 'IiiiiiI', STOP, y + gy, sector, distance, 96, 96, 0x13570000 | mode)
    write(at('clipnum'), 'h', -99)
    cpu.mem_write(at('sqrtable'), SQRT_BYTES)
    write(at('clipsectorlist'), '4h', -1, -1, -1, -1)
    write(at('clipsectnum'), 'h', -7)
    write(at('editstatus'), 'h', edit)
    write(at('sector'), 'hh', 0, len(edges))
    write(at('sector') + 40, 'hhiihh', 0, 0, *limits, *parallax)
    for i, (x1, y1, x2, y2) in enumerate(edges):
        end = i + len(edges)
        write(at('wall') + i * 32, 'iihhhh', x1, y1, end, -1, neighbor, flags)
        write(at('wall') + end * 32, 'ii', x2, y2)

    write(at('headspritesect'), 'hh', -1, -1)
    if sprites:
        write(at('headspritesect') + 2 * sprite_sector, 'h', 0)
    write(at('tilesizx') + 2, 'h', 16)
    write(at('tilesizy') + 2, 'h', 8)
    write(at('picanm') + 5, 'bb', *animation)
    for i, value in enumerate(SINE):
        write(at('sintable') + 512 * i, 'h', value)
    for i, (sx, sy, sz, status, angle) in enumerate(sprites):
        slot = at('sprite') + 44 * i
        write(slot, 'iiihh', sx, sy, sz, status, 1)
        write(slot + 18, 'BxBB', 2, 8, 4)
        write(slot + 28, 'h', angle)
        write(at('nextspritesect') + 2 * i, 'h', i + 1 if i + 1 < len(sprites) else -1)

    queue = [] if sector < 0 else [sector]
    squared = abs(i32(gx * gx + gy * gy))
    shift = max(0, squared.bit_length() - 10) & ~1
    radius = ((SQRT_VALUES[squared >> shift] << (shift // 2)) >> 10) + 1032 + distance
    box = (x + gx // 2, y + gy // 2, radius)
    expected = []
    if not skip:
        for i, edge in enumerate(edges):
            if not edit:
                expected.append((RAY, (x, y, 0, gx, gy, 0, *edge)))
                for func in (FLOOR, CEILING) if ceiling_test else (FLOOR,):
                    for index in (0, neighbor):
                        expected.append((func, (index, *(hit or (x, y)))))
            if block:
                expected.extend((ADD, (*line, 32768 + i)) for line in wall_lines(edge, delta, distance))
            elif neighbor not in queue:
                queue.append(neighbor)
    if sprite_sector in queue:
        for i, sprite in enumerate(sprites):
            expected.extend(sprite_calls(sprite, 49152 + i, mode, origin, delta, animation,
                                         box, line_hit, distance))

    log = []

    def step(emu, pc, size, _):
        if tail and restore <= pc < restore + len(tail):
            return
        if start <= pc < start + len(code):
            seen.add(pc - start)
            return
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, = read(sp, 'I')
        assert start <= ret < start + len(code)
        regs = tuple(i32(emu.reg_read(r)) for r in ARGS)
        result = 0
        if pc == RAY:
            rest = read(sp + 4, '9i')
            args = regs + rest[:6]
            px, py, pz = rest[6:]
            assert (px, py, pz) == (STACK - 104, STACK - 108, STACK - 100)
            for address, val in zip((px, py, pz), (*(hit or (-300, 777)), 0)):
                write(address, 'i', val)
            result, cleanup = int(hit is not None), 36
        elif pc in (FLOOR, CEILING):
            args = regs[:3]
            plane = int(pc == FLOOR)
            result = (limits if args[0] else (-4096, 4096))[plane]
            cleanup = 0
        elif pc == BOX:
            args = regs + read(sp + 4, '3i')
            result, cleanup = int(line_hit), 12
        elif pc == ADD:
            args = regs + read(sp + 4, 'i')
            count, = read(at('clipnum'), 'h')
            assert count == sum(func == ADD for func, _ in log)
            write(at('clipnum'), 'h', count + 1)
            cleanup = 4
        else:
            raise AssertionError(f'Unexpected transfer to {pc:#x}')
        assert expected[len(log):len(log) + 1] == [(pc, args)], (hex(pc), args, expected[len(log):len(log) + 1])
        log.append((pc, args))
        emu.reg_write(reg.UC_X86_REG_EAX, result & 0xffffffff)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4 + cleanup)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for r, value in zip(ARGS, (x, y, z, x + gx)):
        cpu.reg_write(r, value & 0xffffffff)
    for r, value in zip(SAVED, SENTINELS):
        cpu.reg_write(r, value)
    cpu.emu_start(start, restore, count=12000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == restore
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK - 12
    assert read(STACK - 12, '4I') == SENTINELS + (STOP,)
    assert log == expected, (log, expected)
    assert read(at('clipnum'), 'h') == (sum(func == ADD for func, _ in expected),)
    assert read(at('clipsectnum'), 'h') == (len(queue) if sector >= 0 else -7,)
    assert read(at('clipsectorlist'), '4h') == tuple(queue) + (-1,) * (4 - len(queue))
    if tail:
        cpu.emu_start(restore, STOP, count=4)
        assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 28
        assert tuple(cpu.reg_read(r) for r in SAVED) == SENTINELS


def exercise(start, code, tail=None):
    seen = set()
    for i, options in enumerate(cases(), 1):
        try:
            run(start, code, seen, tail, **options)
        except Exception as exc:
            raise AssertionError((i, options, exc)) from exc
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    assert sum(size for _, size, _, _ in instructions) == SIZE
    missing = [hex(pc) for pc, _, _, _ in instructions if pc not in seen]
    assert not missing, missing
    print(f'PASS: getcliplines at {start:#x}, {i} cases, {len(seen)} instructions')


def collision_signatures(blob):
    """Normalize segment-relative positions and object-local EXTDEF indices."""
    from verify_c_leaf import context_record_digest, parsed_leaf_object
    from hashlib import sha256

    segments, publics, externals, flats, fixes = parsed_leaf_object(blob)
    start, = (at for seg, at, symbol in publics if seg == 1 and symbol == 'clipmove_')
    end = start + slide.SIZE + SIZE
    names = [(at - start, symbol) for seg, at, symbol in publics if seg == 1 and start <= at < end]
    assert names == [(0, 'clipmove_'), (slide.SIZE, 'getcliplines_')]
    records = []
    for fix in fixes:
        if fix.segment != 1 or not start <= fix.offset < end:
            continue
        assert fix.frame[0] == 1 and fix.frame[1] in flats and fix.target[0] == 2
        assert 0 < fix.target[1] < len(externals) and fix.offset + fix.width <= end
        records.append((fix.offset - start, fix.location, fix.width, fix.frame,
                        externals[fix.target[1]], fix.displacement, fix.relative))
    assert len(records) == 151
    body = segments[1]['data'][start:end]
    assert len(body) == end - start
    return sha256(body).hexdigest(), context_record_digest(records)


def check_generated(module, blob):
    # Digests of the same two contiguous public regions in ENGINE.OBJ.
    assert collision_signatures(blob) == (
        'bb16ecd4a6644306363cbcfd0ea31b107b57fa1b6b2b6ff95b354a1575b47ba4',
        '5bf848feec76eaab67d30c29d49d9a9253377fa47bd70d5641e511e1df631f41')
    assert module.raw - 0x25600 == slide.ENTRY and module.instructions == slide.SIZE + SIZE
    for start in (slide.ENTRY, 0x330000):
        code, data, local, calls = module.bind(blob, base=start, loaded=True)
        assert len(data) == 125 and not local
        lines = start + slide.SIZE
        assert len(calls) == 26 and calls[0x80] == lines
        assert set(calls.values()) == {RAY, FLOOR, CEILING, BOX, ADD, lines,
                                       slide.RAY, slide.KEEP, slide.INSIDE}
        slide.exercise(start, code)
        exercise(lines, code[slide.SIZE:], code[slide.SIZE - 6:slide.SIZE])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?')
    args = parser.parse_args()
    memory = image(args.executable.read_bytes())
    slide.exercise(slide.ENTRY, memory[slide.ENTRY:ENTRY + SIZE])
    exercise(ENTRY, memory[ENTRY:ENTRY + SIZE], memory[RESTORE:RESTORE + 6])
    if args.object:
        from build_watcom100a import clip_lines
        module = clip_lines()
        blob = args.object.read_bytes()
        check_generated(module, blob)
        assert module.bind(blob, loaded=True)[0] == memory[slide.ENTRY:ENTRY + SIZE]
