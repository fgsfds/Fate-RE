"""Exercise the full overhead map against independent screen-space calculations."""
import argparse
from collections import Counter
from math import pi, sin
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY, SIZE = 0x3279b, 4638
LINE = FUNCTION_ADDRESSES['drawline256_']
ICON = FUNCTION_ADDRESSES['rotatesprite_']
STACK, RETURN = 0x3f0000, 0x3fff00
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBP, reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI)
SINE = tuple(round(sin(i * pi / 1024) * 16384) for i in range(2048))
WIDTH, HEIGHT, ASPECT = 352, 228, 71681
VIEW = (11, 7, 339, 207)
CX, CY = WIDTH << 11, HEIGHT << 11


def cases():
    yield dict(empty=True)
    for visible in range(4):
        yield dict(portal=True, visible=visible)
    for near, far, flags, tile, shade in (
            ((-200, 100), (-200, 100), 0, 3, 0),
            ((-200, 100), (-200, 100), 32, 3, 0),
            ((-200, 100), (-300, 100), 0, 3, 0),
            ((-200, 100), (-200, 200), 0, 3, 0),
            ((100, 100), (-200, 100), 0, 3, 0),
            ((-200, 100), (100, 100), 0, 3, 0),
            ((-200, 100), (-300, 200), 16, 3, 0),
            ((-200, 100), (-300, 200), 0, 4, 0),
            ((-200, 100), (-300, 200), 0, 3, -2)):
        yield dict(portal=True, mode=2, near=near, far=far, flags=flags, tile=tile, shade=shade)
    for size in ((0, 16), (8, 0), (17, 21)):
        yield dict(walls=True, size=size)
    yield dict(walls=True, visible=1)
    yield dict(walls=True, visible=2)
    for rate in (-1, 0, 1, 3, 7, 15):
        for flags in (0, 1, 16, 20, 32, 36, 40, 44):
            yield dict(rate=rate, flags=flags)
    for flags in (0, 1, 2, 3, 32, 48):
        yield dict(mode=2, flags=flags)
    yield dict(hidden=True)
    yield dict(flags=0x8000)
    yield dict(player=True)
    yield dict(player=True, mode=2)
    yield dict(mode=2, seen_sector=False)
    yield dict(mode=2, zoom=96)
    yield dict(mode=2, zoom=97)
    # Exercise the switch defaults after a known ratio in the same sector.
    for rate in (2, 4, 9):
        yield dict(rate=rate, pair=True)


def run(code, start, seen, *, empty=False, walls=False, portal=False, visible=3,
        near=(-200, 100), far=(-300, 200), tile=3, shade=0, size=(17, 21),
        flags=0, mode=1, rate=-1, player=False, zoom=183, hidden=False,
        seen_sector=True, pair=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))

    def at(name):
        return DS + DATA_OFFSETS['_' + name]

    def write(address, fmt, *values):
        cpu.mem_write(address, pack('<' + fmt, *values))

    px, py, angle = 101, -67, 187
    write(at('sintable'), '2048h', *SINE)
    write(at('viewed_player'), 'h', 2)
    write(at('player_mode') + 2, 'B', mode)
    write(at('player_sprite') + 4, 'h', 10 if player else -1)
    write(at('numsectors'), 'h', 0 if empty else 1 + portal)
    write(at('headspritesect'), 'hh', -1, -1)
    for name, value in zip(('xdim', 'ydim', 'yxaspect', 'windowx1', 'windowy1',
                            'windowx2', 'windowy2'), (WIDTH, HEIGHT, ASPECT, *VIEW)):
        write(at(name), 'i', value)
    write(at('tilesizx') + 6, 'h', size[0])
    write(at('tilesizy') + 6, 'h', size[1])
    xvec, yvec = (SINE[(i - angle) & 2047] * zoom for i in (0, 1536))
    scaled_x, scaled_y = (v * ASPECT >> 16 for v in (xvec, yvec))

    def project(x, y):
        dx, dy = x - px, y - py
        return (dx * xvec - dy * yvec) >> 16, (dy * scaled_x + dx * scaled_y) >> 16

    expected = []

    def line(p, q, color):
        expected.append((LINE, CX + p[0], CY + p[1], CX + q[0], CY + q[1], color))

    if walls or portal:
        points = [(124, 26), (-704, 500)]
        write(at('show_2d_walls'), 'B', visible)
        for i in range(2):
            write(at('sector') + 40 * i, 'hhii', i, 1 if portal else 2, *(near, far)[i])
            write(at('sector') + 40 * i + 24, 'hhb', tile if i else 3, 0, shade if i else 0)
            mate = 1 - i if portal else -1
            write(at('wall') + 32 * i, 'iihhhHh', *points[i], 1 - i, mate, mate, flags if i else 0, 3)
        for i, point in enumerate(points):
            if not (visible & (1 << i)):
                continue
            if portal:
                if not i and visible & 2:
                    continue
                masked = flags & 48
                if not masked and near == far:
                    continue
                if mode == 2:
                    if near[0] != near[1] and far[0] != far[1] and not masked and near[1] == far[1]:
                        continue
                    if tile != 3 or shade:
                        continue
                color = 12 if mode == 2 else 152
            else:
                if not all(size):
                    continue
                color = 24
            line(project(*point), project(*points[1 - i]), color)

    elif not empty:
        write(at('headspritesect'), 'h', 9 if pair else 10)
        write(at('nextspritesect') + 18, 'hh', 10, -1)
        write(at('show_2d_sprites') + 1, 'B', 0 if hidden else 6)
        write(at('gotsector'), 'B', int(seen_sector))
        write(at('smoothratio'), 'i', 35781)
        write(at('processed_frame_count'), 'i', 39)
        write(at('map_sprite_type_by_status') + 4, 'bb', 0, rate)
        write(at('picanm') + 12, 'I', 0x0004fd00)
        for j in ([9, 10] if pair else [10]):
            x, y, a, xr, yr = 777, -300, 311, 35, 48
            address = at('sprite') + 44 * j
            write(address, 'iiiHhbB', x, y, 30, flags, 3, -11, 155)
            write(address + 20, 'BBbbhhh', xr, yr, 1, -3, 0, j - 5, a)
            write(at('sprite_old_positions') + 12 * j, 'iii', 355, -912, 0)
            if hidden or flags & 0x8000:
                continue
            color = 31 if player else 248 if flags & 1 else 56
            if rate >= 0:
                shift = 0 if pair else rate.bit_length()
                ratio = (35781 >> shift) + (((39 - j) & ((1 << shift) - 1)) << (16 - shift))
                x, y = 355 + ((x - 355) * ratio >> 16), -912 + ((y + 912) * ratio >> 16)
            sine, cosine = SINE[a], SINE[a + 512]
            xoff, yoff = (2 if flags & 4 else -2), (-1 if flags & 8 else 1)
            kind = flags & 48
            if kind == 0:
                u, v = project(x, y)
                if mode == 1:
                    dx, dy = cosine >> 7, sine >> 7
                    vx = (dx * xvec - dy * yvec) >> 16
                    vy = (dy * xvec + dx * yvec) >> 16
                    if player:
                        vx, vy = 0, -zoom * 32
                    sx, sy = (v * ASPECT >> 16 for v in (vx, vy))
                    for p in ((u - vx, v - sy), (u - vy, v + sx), (u + vy, v - sx)):
                        line(p, (u + vx, v + sy), color)
                elif seen_sector and zoom > 96:
                    direction = (a - angle) & 2047
                    if player:
                        u, v, direction = 0, 0, 0
                    expected.append((ICON, (u + CX) << 4, (v + CY) << 4, zoom * yr * ASPECT >> 16,
                                     direction, 3, -11, 155, (flags & 2) >> 1, *VIEW))
            elif kind == 16:
                dx, dy = sine * xr, -cosine * xr
                bias = size[0] // 2 + xoff
                x -= dx * bias >> 16
                y -= dy * bias >> 16
                end = x + (dx * size[0] >> 16), y + (dy * size[0] >> 16)
                line(project(x, y), project(*end), color)
            elif kind == 32 and mode == 1:
                dx, dy = (size[0] // 2 + xoff) * xr, (size[1] // 2 + yoff) * yr
                x += (sine * dx + cosine * dy) >> 16
                y += (sine * dy - cosine * dx) >> 16
                u, v = x - (sine * size[0] * xr >> 16), y + (cosine * size[0] * xr >> 16)
                du, dv = -(cosine * size[1] * yr >> 16), -(sine * size[1] * yr >> 16)
                corners = [project(x, y), project(u, v), project(u + du, v + dv), project(x + du, y + dv)]
                for p, q in zip(corners, corners[1:] + corners[:1]):
                    line(p, q, color)

    actual = []

    def invoke(emu, pc, length, count):
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, *extra = unpack('<' + 'I' * (count + 1), emu.mem_read(sp, 4 * (count + 1)))
        actual.append((pc, *(emu.reg_read(r) for r in ARGS), *extra))
        for r in ARGS:
            emu.reg_write(r, 0xaabbccdd)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4 * (count + 1))
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    write(STACK, 'I', RETURN)
    for r, value in zip(ARGS, (px, py, zoom, 0xabcd0000 | angle)):
        cpu.reg_write(r, value & 0xffffffff)
    for i, r in enumerate(SAVED):
        cpu.reg_write(r, 0xdead1000 + i)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for pc, count in ((LINE, 1), (ICON, 8)):
        cpu.hook_add(UC_HOOK_CODE, invoke, count, pc, pc)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, pc, n, _: seen.add(pc - start),
                 None, start, start + len(code) - 1)
    cpu.emu_start(start, RETURN, count=12000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == RETURN
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == 0xdead1000 + i for i, r in enumerate(SAVED))
    assert actual == [tuple(v & 0xffffffff for v in call) for call in expected], (actual, expected)


def exercise(start, code):
    seen = set()
    for i, case in enumerate(cases(), 1):
        try:
            run(code, start, seen, **case)
        except Exception as exc:
            raise AssertionError((i, case, exc)) from exc
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    assert sum(n for _, n, _, _ in ins) == len(code)
    assert seen == {a for a, _, _, _ in ins}, [hex(a) for a, _, _, _ in ins if a not in seen]
    print(f'PASS: overhead map at {start:#x}, {i} cases, {len(seen)} instructions')
    return seen | {len(code)}


def check_generated(module, blob):
    for start in (ENTRY, 0x330000):
        code, data, local, calls = module.bind(blob, base=start, loaded=True)
        assert len(data) == 108 and not local
        assert Counter(calls.values()) == {LINE: 8, ICON: 1}
        exercise(start, code)


def check_bundled(executable, build):
    import overlay_layout as layout
    from build_watcom100a import draw_map_overlays
    from renderer_placements import check_passes
    assert (layout.ENTRY, layout.LENGTH) == (ENTRY, SIZE)
    check_passes(executable, build, draw_map_overlays(), layout, exercise,
                 references=dict(ovratio=108, ovmode=109, ovrate=108, ovtype=109, ovangle=108),
                 calls={LINE: 8, ICON: 1}, totals=(75, 651, 0))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check_bundled(args.executable.read_bytes(), args.build)
