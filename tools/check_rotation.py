"""Exercise the sprite queue and its adjacent renderer with bounded drawing callbacks."""
import argparse
from collections import Counter
from math import cos, pi, sin
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_MODE_32
from unicorn import x86_const as reg

import check_rotatesprite as queue
from build_watcom100a import rotated_sprite
from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY, WRAPPER, SIZE = 0x57181, 555, 8116
STACK, STOP = queue.STACK, queue.STOP
FIX, MASK = 65536, 0xffffffff
FRAME, PLANE, TEXTURE, COLOR = 0x360000, 0x380000, 0x390000, 0x3a0000
TILE, PALETTE = 57, 121
WIDTH, HEIGHT = 320, 200
XY, YX = 57344, 74898
CLIP = (0, 0, WIDTH - 1, HEIGHT - 1)
RASTER = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX,
          reg.UC_X86_REG_EDX, reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI)


def cases():
    for center in ((-90, 35), (440, 35), (50, -80), (50, 320)):
        yield dict(center=center)
    yield dict(reject=True)
    yield dict(joined=True)
    yield dict(joined=True, flags=5, chain=True, angle=294, cold=True)
    for flags in (0, 64):
        for width in (1, 2, 3, 4, 5, 8, 9):
            yield dict(flags=flags, span=width)
            yield dict(flags=flags | 12, left=6, span=width, angle=1024)
        for mask in range(4):
            # Each column takes a turn as the highest top and lowest bottom.
            top = tuple(29 + (i == mask) * 4 for i in range(4))
            bottom = tuple(45 - (i == mask) * 3 for i in range(4))
            yield dict(flags=flags, span=4, limits=tuple(zip(top, bottom)))
            yield dict(flags=flags, span=4, limits=tuple((30, 30 if i == mask else 33) for i in range(4)))
        yield dict(flags=flags, span=4, limits=((32, 33),) * 4)
        yield dict(flags=flags, span=4, limits=((32, 43), (35, 41), (33, 43), (34, 42)))
    for angle, flags in ((256, 0), (256, 64), (512, 64)):
        for limits in ((), ((29, 44), (35, 44), (30, 42), (30, 40)),
                       ((29, 44), (28, 31), (29, 40), (27, 47)),
                       ((29, 34), (36, 44), (36, 39), (41, 46)),
                       ((30, 43), (36, 35), (33, 40), (41, 41))):
            yield dict(angle=angle, flags=flags, span=4, limits=limits)
        yield dict(angle=angle, flags=flags | 8)
    for flags in (0, 64, 1, 33, 5, 9):
        for chain in (True, False):
            yield dict(angle=311, flags=flags, chain=chain,
                       limits=((30, 42), (31, 41), (31, 44), (30, 44), (45, 38), (29, 47)))
    for flags in (2, 10, 14, 16, 128, 192, 193):
        for backend, orig in ((1, 0), (1, 1), (2, 0)):
            yield dict(flags=flags, backend=backend, orig=orig, cold=True, shade=-3)
    yield dict(tile_height=257, shade=27)
    yield dict(tile_height=256, shade=15, lock=205)
    yield dict(flags=3, shade=0, center=(128, 151))
    yield dict(flags=10, center=(183, 45))
    for slope in (-1, 1):
        for flags, angle in ((0, 0), (64, 256), (1, 512)):
            yield dict(slope=slope, flags=flags, angle=angle, span=9, left=6)
    for flags in (0, 64):
        yield dict(flags=flags, span=3, fill=0x55)


def run(code, base, seen, *, flags=0, chain=False, angle=0, center=(160, 100),
        left=5, span=6, limits=(), backend=0, orig=0, cold=False, shade=4,
        lock=0, tile_height=17, reject=False, joined=False, slope=0, fill=0xa5):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(base, bytes(code))

    def loc(name):
        return DS + DATA_OFFSETS['_' + name]

    def put(name, fmt, *values, off=0):
        cpu.mem_write(loc(name) + off, pack('<' + fmt, *values))

    def read(name, fmt='i', off=0):
        size = 1 if fmt == 'B' else 2 if fmt == 'h' else 4
        return unpack('<' + fmt, cpu.mem_read(loc(name) + off, size))[0]

    def signed(n):
        return ((n + 0x80000000) & MASK) - 0x80000000

    sx, sy = (v * FIX for v in center)
    zoom, w, h = FIX, 15, tile_height
    sine = round(sin(angle * pi / 1024) * 16384)
    cosine = round(cos(angle * pi / 1024) * 16384)
    put('sintable', 'h', sine, off=2 * (angle & 2047))
    put('sintable', 'h', cosine, off=2 * ((angle + 512) & 2047))
    put('tilesizx', 'h', w, off=2 * TILE)
    put('tilesizy', 'h', h, off=2 * TILE)
    put('picanm', 'I', 0x0003fe00, off=4 * TILE)
    put('waloff', 'I', 0 if cold else TEXTURE, off=4 * TILE)
    put('walock', 'B', lock, off=TILE)
    put('pow2char', '8B', *(1 << i for i in range(8)))
    put('numpalookups', 'h', 16)
    put('palookup', 'I', COLOR, off=4 * PALETTE)
    palette = COLOR + 256 * min(max(shade, 0), 15)
    put('video_backend', 'B', backend)
    put('chainstat', 'B', chain)
    for name, value in dict(xdim=WIDTH, xdimen=288, xdimenscale=68219, xyaspect=XY,
                            yxaspect=YX, frameplace=FRAME, chainplace=PLANE, origbuffermode=orig,
                            page=3, buffermode=7, transarea=123, numpages=2).items():
        put(name, 'i', value)
    put('ylookup', '201i', *(WIDTH * y for y in range(HEIGHT + 1)))
    for i in range(span):
        low, high = limits[i] if limits else (0, HEIGHT)
        put('startumost', 'h', low, off=2 * (left + i))
        put('startdmost', 'h', high, off=2 * (left + i))

    # The projection and texture origin precede clipping. Test them even
    # when the clipping callback will return a synthetic scan rectangle.
    cx, cy, z = sx, sy, zoom
    if flags & 2:
        factor = WIDTH * YX // 320 if flags & 8 else 68219
        cx = ((WIDTH + 1) << 15) + int((sx - 160 * FIX) * (WIDTH if flags & 8 else 288) / 320)
        cy = ((HEIGHT + 1) << 15) + ((sy - 100 * FIX) * factor >> 16)
        z = zoom * factor >> 16
    stretch = bool(flags & 2) or not flags & 8
    u, v = cosine * z >> 14, sine * z >> 14
    ux, vx = (u * XY >> 16, v * XY >> 16) if stretch else (u, v)
    ox, oy = (0, 0) if flags & 16 else (w // 2 - 2, h // 2 + 3)
    if flags & 4:
        oy = h - oy
    corners = [(cx + (a - ox) * ux - (b - oy) * vx, cy + (a - ox) * v + (b - oy) * u)
               for a, b in ((0, 0), (w, 0), (w, h), (0, h))]
    visible = all(max(axis) >= 0 and min(axis) <= (limit - 1) * FIX
                  for axis, limit in zip(zip(*corners), (WIDTH, HEIGHT)))
    active = visible and not reject
    x0, y0 = corners[0]
    recip = (1 << 32) // z
    du, dv = sine * recip >> 14, cosine * recip >> 14
    dx, dy = (dv * YX >> 16, -du * YX >> 16) if stretch else (dv, -du)
    u0 = ((left * FIX - 1 - x0) * dx + (FIX - 1 - y0) * du) >> 16
    v0 = ((left * FIX - 1 - x0) * dy + (FIX - 1 - y0) * dv) >> 16
    if flags & 4:
        v0, dy, dv = h * FIX - 1 - v0, -dy, -dv

    def texel(x, y):
        uu = signed(u0 + (x - left + 1) * dx + y * du)
        vv = signed(v0 + (x - left + 1) * dy + y * dv)
        return uu, vv, TEXTURE + (uu >> 16) * h + (vv >> 16)

    # Use the expected visible pixels as an independent check of every
    # span, including the heads and tails around four-column raster calls.
    top, bottom = 27, 47
    def bounds(i):
        # The interpolator samples just before each column's right edge.
        shift = slope * i - int(slope < 0)
        return top + shift, bottom + shift

    columns = {}
    if active:
        for i in range(span):
            lo, hi = bounds(i)
            if limits and not flags & 8:
                lo, hi = max(lo, limits[i][0]), min(hi, limits[i][1])
            if lo < hi:
                columns[left + i] = lo, hi
    pixels = Counter((x, y) for x, (lo, hi) in columns.items() for y in range(lo, hi))
    drawn, calls = Counter(), Counter()
    ports, pages = [], []
    four = not chain and not flags & 1 and not angle & 1023 and h <= 256
    rows = not chain and not flags & 1 and not four
    if four:
        setup = 'setupvlineasm' if flags & 64 else 'setupmvlineasm'
    elif rows:
        setup = ('setuprhlineasm4' if dx & 65535 else 'setupqrhlineasm4') if flags & 64 else 'setuprmhlineasm4'
    else:
        setup = 'tsetupspritevline' if flags & 1 else 'setupspritevline' if flags & 64 else 'msetupspritevline'
    stride = WIDTH

    def column(x, y, count, increment, color, position, texture):
        assert x in columns and 0 < count <= HEIGHT
        uu, vv, _ = texel(x, y)
        assert (increment, color, position, texture) == (
            (dv << 8) & MASK, palette, (vv << 8) & MASK, TEXTURE + (uu >> 16) * h)
        drawn.update((x, r) for r in range(y, y + count))
        return (position + increment * count) & MASK

    def callback(emu, pc, size, name):
        a, b, c, d, si, di = (emu.reg_read(r) for r in RASTER)
        calls[name] += 1
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, = unpack('<I', emu.mem_read(sp, 4))
        result = 0
        if name == 'clippoly4':
            assert (a, d, b, c) == (0, 0, WIDTH * FIX, HEIGHT * FIX)
            assert [(read('rx1', off=4*i), read('ry1', off=4*i)) for i in range(4)] == corners
            right = left + span
            corners_out = [(left, top), (right, top + slope * span),
                           (right, bottom + slope * span), (left, bottom)]
            if angle:
                corners_out = corners_out[1:] + corners_out[:1]
            for key, coords in zip(('rx1', 'ry1'), zip(*corners_out)):
                put(key, '4i', *(v * FIX for v in coords))
            result = 2 if reject else 4
        elif name == 'loadtile':
            assert a == TILE and not read('waloff', 'I', 4 * TILE)
            put('waloff', 'I', TEXTURE, off=4 * TILE)
        elif name == 'setactivepage':
            assert a == 3
            pages.append(read('buffermode'))
        elif 'setup' in name:
            assert name == setup
            if four:
                assert a == 24
            elif rows:
                assert d == palette and c == ((dx >> 16) * h + (dy >> 16)) & MASK
                assert (a, b, di) == ((dx << 16) & MASK, (dy << 16) & MASK, 0)
                assert si == (0 if name == 'setupqrhlineasm4' else h)
            else:
                assert (a, b, c, d, si, di) == (palette, ((du >> 16) * h) & MASK,
                                                (du << 16) & MASK, h, dv & MASK, 0)
        elif name in ('prevlineasm1', 'mvlineasm1'):
            assert four and name == ('prevlineasm1' if flags & 64 else 'mvlineasm1')
            y, x = divmod(di - FRAME, stride)
            result = column(x, y, c + 1, a, b, d, si)
        elif name in ('vlineasm4', 'mvlineasm4'):
            assert four and name == ('vlineasm4' if flags & 64 else 'mvlineasm4')
            y, x = divmod(di - FRAME, stride)
            for i in range(4):
                value = column(x + i, y, c, *(read(k, 'I', i * 4) for k in
                                               ('vince', 'palookupoffse', 'vplce', 'bufplce')))
                put('vplce', 'I', value, off=i * 4)
        elif name.endswith('hlineasm4'):
            assert rows and name == setup[5:]
            y, end = divmod(di - FRAME, stride)
            assert 0 < a <= span and c == 0
            uu, vv, tex = texel(end - 1, y)
            assert (b, d, si) == (tex, 0 if name == 'qrhlineasm4' else (uu << 16) & MASK, (vv << 16) & MASK)
            drawn.update((x, y) for x in range(end - a, end))
        elif name.endswith('spritevline'):
            assert not four and not rows and name == setup.replace('setup', '')
            x = sorted(columns)[calls[name] - 1]
            lo, hi = columns[x]
            uu, vv, tex = texel(x, lo)
            dest = (PLANE + x // 4 if chain else FRAME + x) + lo * stride
            assert (a, b, c, d, si, di) == (0, (vv << 16) & MASK, hi - lo + 1, (uu << 16) & MASK, tex, dest)
            drawn.update((x, y) for y in range(lo, hi))
        else:
            assert name in ('settransnormal', 'settransreverse', 'faketimerhandler')
        emu.reg_write(reg.UC_X86_REG_EAX, result)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    for sym in rotated_sprite().calls:
        pc = FUNCTION_ADDRESSES[sym]
        cpu.hook_add(UC_HOOK_CODE, callback, sym[:-1], pc, pc)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, pc, n, _: seen.add(pc - base),
                 None, base, base + len(code) - 1)
    cpu.hook_add(UC_HOOK_INSN, lambda emu, port, width, value, _: ports.append((port, width, value)),
                 None, 1, 0, reg.UC_X86_INS_OUT)
    cpu.mem_write(STACK - 1024, bytes([fill]) * 1024)
    cpu.mem_write(STACK, pack('<I8i', STOP, TILE, shade, PALETTE, flags, *CLIP))
    for i, r in enumerate(queue.SAVED):
        cpu.reg_write(r, 0xabcd0000 + i)
    for r, v in zip(queue.ARGS, (sx, sy, zoom, angle)):
        cpu.reg_write(r, v & MASK)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    cpu.emu_start(base if joined else base + WRAPPER, STOP, count=50000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 36
    assert all(cpu.reg_read(r) == 0xabcd0000 + i for i, r in enumerate(queue.SAVED))
    assert calls['clippoly4'] == int(visible)
    assert calls['loadtile'] == int(cold and active) and calls[setup] == int(active)
    assert drawn == pixels, (drawn - pixels, pixels - drawn)
    assert pages == ([0, 7] if backend == 1 and flags & 128 and not orig and active else [])
    assert read('buffermode') == 7
    assert read('walock', 'B', TILE) == (lock if not active or lock >= 200 else 199)
    assert read('gotpic', 'B', TILE >> 3) == (1 << (TILE & 7) if active else 0)
    assert read('transarea') == 123 + (sum(pixels.values()) if flags & 1 else 0)
    assert calls['settransreverse'] == int(bool(active and flags & 1 and flags & 32))
    assert calls['settransnormal'] == int(bool(active and flags & 1 and not flags & 32))
    if not four and not rows:
        assert calls['faketimerhandler'] == len(columns)
    expected_ports = []
    if chain:
        for x in columns:
            expected_ports.append((0x3c4, 2, (256 << (x & 3)) + 2))
            if flags & 1:
                expected_ports.append((0x3ce, 2, 4 + ((x & 3) << 8)))
    assert ports == expected_ports
    if active:
        for x in range(left, left + span):
            assert (read('uplc', 'h', 2 * x), read('dplc', 'h', 2 * x)) == bounds(x - left)


def exercise(base, code):
    seen = set()
    for case in queue.CASES:
        queue.check_case(code[:WRAPPER], *case, entry=base, seen=seen)
    for i, case in enumerate(cases(), 1):
        try:
            run(code, base, seen, **case)
        except Exception as exc:
            raise AssertionError((i, case, exc)) from exc
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    assert sum(n for _, n, _, _ in ins) == len(code)
    assert len(ins) == 1997
    assert seen == {a for a, _, _, _ in ins}, [hex(a) for a, _, _, _ in ins if a not in seen]
    print(f'PASS: sprite rotation at {base:#x}, {len(queue.CASES)} queue and {i} draw cases, {len(seen)} instructions')


def check_generated(module, blob):
    for base in (ENTRY, 0x330000):
        code, data, local, calls = module.bind(blob, base=base, loaded=True)
        assert (len(code), len(data), len(local), len(calls)) == (SIZE, 293, 0, 67)
        times = dict(prevlineasm1_=12, mvlineasm1_=12, faketimerhandler_=7,
                     qrhlineasm4_=5, rhlineasm4_=5, rmhlineasm4_=5, setactivepage_=2)
        assert calls[0xaa] == base + WRAPPER
        assert Counter(v for k, v in calls.items() if k != 0xaa) == {
            FUNCTION_ADDRESSES[s]: times.get(s, 1) for s in module.calls}
        assert code[-5] == 0xe9 and SIZE + unpack('<i', code[-4:])[0] == WRAPPER - 6
        exercise(base, code)


def check_bundled(executable, build):
    from le_fixups import read_le_fixups
    from verify_c_leaf import bind_leaf_details, verify_leaf_relocations
    import rotation_layout as layout
    module = rotated_sprite()
    blob = (build / (layout.OWNER + '.obj')).read_bytes()
    code, data, local, calls = module.bind(blob)
    assert code == executable[module.raw:module.end] and not local
    fields = read_le_fixups(executable)['pointers']
    verify_leaf_relocations(code, data, fields, ENTRY)
    check_generated(module, blob)
    loaded = image(executable)[ENTRY:ENTRY + SIZE]
    assert module.bind(blob, base=ENTRY, loaded=True)[0] == loaded
    edges = {a for a, _, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0)} | {SIZE}
    picked = set()
    for name, unit, dest, source, count in layout.placements():
        start = WRAPPER + dest
        assert unit == layout.OWNER and dest == source and start in edges and start + count in edges
        assert not picked.intersection(range(start, start + count))
        picked.update(range(start, start + count))
        part, refs = bind_leaf_details(blob, name, DATA_OFFSETS, address=ENTRY + start,
                                       functions=FUNCTION_ADDRESSES)
        assert part == code[start:start + count]
        verify_leaf_relocations(part, refs, fields, ENTRY + start)
    assert (len(picked), len(picked.intersection(data)), len(picked.intersection(calls))) == (1288, 8, 12)
    print('PASS: complete bundled rotation unit and 251 placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check_bundled(args.executable.read_bytes(), args.build)
