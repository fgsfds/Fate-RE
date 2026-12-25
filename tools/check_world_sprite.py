"""Replay complete sprite projections and check the shared renderer exit."""
import argparse
from collections import Counter
from functools import cache
from hashlib import sha256
from math import pi, sin
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_drawsprite_entry import MASK, STACK
from check_start_hook import DS, image
from fixture_guest import TraceGuest
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY, SIZE = 0x4d6ca, 11175
W, H = 64, 48
N, SECTOR, OWNER, TILE = 3, 5, 45, 7
EXIT = 0x4abbe
SAVED = (reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX, reg.UC_X86_REG_EDX,
         reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
# Watcom register arguments except the two horizontal setup calls, which use EAX, EBX.
CALLS = dict(animateoffs=2, settransnormal=0, settransreverse=0, spritewallfront=2,
             maskwallscan=6, transmaskwallscan=2, owallmost=3, loadtile=1,
             msethlineshift=2, tsethlineshift=2, ceilspritescan=2)


def addr(name):
    return DS + DATA_OFFSETS['_' + name]


@cache
def tables():
    # A synthetic projection with the engine's 14-bit trigonometric scale.
    return (pack('<2048h', *(round(16384 * sin(i * pi / 1024)) for i in range(2048))),
            pack('<2048i', *((2048 << 30) // (i + 2048) for i in range(2048))),
            pack('<32I', *(1 << i for i in range(32))),
            bytes(1 << i for i in range(8)))


def run(guest, *, flags=128, x=400, y=0, z=0, angle=0, repeat=(64, 64),
        tile=(16, 16), offsets=(0, 0), animate=False, depth=None, column=W//2,
        bounds=(0, H), planes=(-16384, 16384), plane_flags=0, visibility=0,
        pick=(W//2, H//2), cached=False, lock=0, mapping=1, owner=OWNER,
        occlusion=None, wall=(250, -70, 250, 70), next_sector=SECTOR, front=0,
        draw=None, invalid_tile=False):
    cpu = guest.reset()
    slot = addr('tsprite') + N * 44
    sector = addr('sector') + SECTOR * 40
    # In the fallback cases, size data just past the tile limit is
    # present in the synthetic image. The rasterizer must receive tile 0.
    material = 4096 if invalid_tile else TILE + int(animate)
    pic = 0 if invalid_tile else material
    mode = flags & 48
    width, height = tile

    def put(a, fmt, *values):
        cpu.mem_write(a, pack('<' + fmt, *values))

    def get(a, fmt='i'):
        return unpack('<' + fmt, cpu.mem_read(a, dict(i=4, h=2, B=1)[fmt]))[0]

    def short(key, value, i=0):
        put(addr(key) + 2 * i, 'h', value)

    def long(key, value, i=0):
        put(addr(key) + 4 * i, 'i', value)

    def fill(name, value, n=W+4):
        put(addr(name), f'{n}h', *([value] * n))

    for name, payload in zip(('sintable', 'reciptable', 'pow2long', 'pow2char'), tables()):
        cpu.mem_write(addr(name), payload)
    for name, value in dict(xdimen=W, ydimen=H, halfxdimen=W//2, globalhoriz=H//2,
                            cosglobalang=16384, xdimenscale=13107, xdimscale=327680,
                            xyaspect=65536, yxaspect=65536, globalvisibility=800,
                            globalhisibility=480, windowx1=2, windowy1=3).items():
        long(name, value)
    put(sector + 4, 'iihh', *planes, plane_flags, plane_flags)
    put(sector + 32, 'B', visibility)
    put(slot, 'iiihhbB', x, y, z, flags, 4096 if invalid_tile else TILE, -11, 13)
    put(slot + 20, 'BBbbh', *repeat, *offsets, SECTOR)
    put(slot + 28, 'hh', angle, owner)
    long('spritesx', column * 256, N)
    long('spritesy', x * 256 if depth is None else depth, N)
    if animate:
        long('picanm', 64, TILE)
        long('picanm', 0xff0100, pic)
    short('tilesizx', width, material)
    short('tilesizy', height, material)
    put(addr('automapping'), 'B', mapping)
    put(addr('picsiz') + pic, 'B', (max(height.bit_length()-1, 0) << 4) | max(width.bit_length()-1, 0))
    put(addr('walock') + pic, 'B', lock)
    if cached:
        long('waloff', 0x1e0000, pic)
    if pick:
        short('searchit', 2)
        long('picking_x', pick[0])
        long('searchy', pick[1])
    fill('startumost', bounds[0] + 3)
    fill('startdmost', bounds[1] + 3)
    if occlusion is not None:
        kind, left, right, d1, d2, value = occlusion
        long('smostwallcnt', 1)
        long('smostwall', 3)
        short('smoststart', 9)
        put(addr('smostwalltype'), 'B', kind)
        fill('smost', value, W + 16)
        for key, item in zip(('xb1', 'xb2', 'scan_left_depth', 'scan_right_depth'), (left, right, d1, d2)):
            long(key, item, 3)
        short('thewall', 8, 3)
        put(addr('wall') + 8 * 32, 'iihhh', *wall[:2], 9, -1, next_sector)
        put(addr('wall') + 9 * 32, 'ii', *wall[2:])

    trace = []
    rasters = []
    calls = Counter()

    def callback(uc, pc, size, name):
        count = CALLS[name]
        sp = uc.reg_read(reg.UC_X86_REG_ESP)
        regs = ARGS[::2] if name.endswith('hlineshift') else ARGS
        args = tuple(uc.reg_read(r) for r in regs[:count])
        if count == 6:
            args += unpack('<II', uc.mem_read(sp + 4, 8))
        trace.append((name, args))
        calls[name] += 1
        result = 0
        if name == 'animateoffs':
            assert args == (TILE, owner + 32768)
            result = 1
        elif name == 'spritewallfront':
            assert args == (slot, 8)
            result = front
        elif name == 'owallmost':
            target = 'uwall' if calls[name] == 1 else 'dwall'
            assert args[:2] == (addr(target), 2047)
            # Supply the screen bounds at both projected wall heights.
            fill(target, bounds[calls[name]-1])
        elif name == 'loadtile':
            assert args == (pic,)
            long('waloff', 0x1e0000, pic)
        elif name.endswith('hlineshift'):
            assert mode == 32
            assert args == ((width-1).bit_length(), height.bit_length()-1), args
        elif name.endswith('scan'):
            left, right = args[:2]
            assert 0 <= left <= right + int(mode == 32) <= W, args
            if count == 6:
                assert args[2:] == tuple(map(addr, ('uwall', 'dwall', 'swall', 'lwall')))
            rasters.append((name, left, right))
        uc.reg_write(reg.UC_X86_REG_EAX, result)
        uc.reg_write(reg.UC_X86_REG_ESP, sp + (12 if count == 6 else 4))
        uc.reg_write(reg.UC_X86_REG_EIP, get(sp))

    cpu.reg_write(reg.UC_X86_REG_EAX, N)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    saved = tuple(0x110000 + r for r in SAVED)
    for r, value in zip(SAVED, saved):
        cpu.reg_write(r, value)
    guest.execute(EXIT, 90000, callback)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == EXIT
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK - 24
    assert unpack('<6I', cpu.mem_read(STACK - 24, 24)) == saved[::-1]
    assert calls['animateoffs'] == int(animate)
    active = width > 0 and height > 0 and owner >= 0 and min(repeat) > 0
    assert calls['settransnormal'] == int(active and flags & 2 and not flags & 512)
    assert calls['settransreverse'] == int(active and flags & 2 and bool(flags & 512))
    if active:
        assert get(addr('globalpal')) == 13 and get(addr('globalshade')) == -11
    if draw is not None:
        assert bool(rasters) == draw, rasters
    if rasters:
        assert len(rasters) == 1
        assert get(addr('globalpicnum'), 'h') == pic
        assert get(addr('globalorientation')) == (flags if mode == 32 else 0)
        vis = 480 if mode == 32 else 800
        if visibility:
            vis = (vis * ((visibility + 16) & 255)) >> 4
        assert get(addr('globvis')) == vis
        assert rasters[0][0] == ('ceilspritescan' if mode == 32 else
                                 'transmaskwallscan' if flags & 2 else 'maskwallscan')
        if mode == 32:
            assert calls['loadtile'] == int(not cached)
            assert calls['tsethlineshift' if flags & 2 else 'msethlineshift'] == 1
            assert get(addr('walock') + pic, 'B') == (199 if lock < 200 else lock)
            assert get(addr('gotpic') + pic//8, 'B') == 1 << (pic & 7)
            assert get(addr('globalbufplc')) == 0x1e0000
        if mode == 16:
            assert calls['owallmost'] == 2
    marked = bool(rasters and mapping == 1 and mode in (0, 48))
    assert get(addr('show2dsprite') + OWNER//8, 'B') == ((1 << (OWNER & 7)) if marked else 0)
    selected = get(addr('searchstat'), 'h')
    if selected:
        assert selected == 3 and get(addr('searchsector'), 'h') == SECTOR
        assert get(addr('searchwall'), 'h') == owner and get(addr('searchit'), 'h') == 1
    arrays = tuple(bytes(cpu.mem_read(addr(key), W * size)) for key, size in
                   [('uwall', 2), ('dwall', 2), ('swall', 4), ('lwall', 4)])
    params = tuple(get(addr(key)) for key in ('globalx1', 'globalx2', 'globaly1', 'globaly2',
                                              'globalxpanning', 'globalypanning', 'globalzd', 'globalyscale'))
    return trace, selected, arrays, params


def cases():
    for args in (dict(depth=1024), dict(owner=-1), dict(tile=(0, 16)), dict(tile=(16, 0)),
                 dict(repeat=(0, 16)), dict(repeat=(16, 0)), dict(column=-10),
                 dict(tile=(1, 1), repeat=(2, 2)), dict(bounds=(40, 32)), dict(planes=(0, 0), z=9350)):
        yield dict(draw=False, **args)
    yield dict(draw=True)
    yield dict(flags=48, draw=True)
    yield dict(flags=128, column=3, draw=True, pick=(1, 24), mapping=0)
    yield dict(flags=128+12, column=61, draw=True, plane_flags=1, bounds=(19, 27), offsets=(1, -1))
    yield dict(flags=128+12+2, tile=(17, 15), animate=True, visibility=241, draw=True)
    for mode, z in ((0, 0), (16, 0), (32, 1024)):
        yield dict(flags=mode, z=z, draw=True)
        yield dict(flags=mode+514, z=z, animate=True, visibility=23, pick=None)
        yield dict(flags=mode+12+128+2, z=z, tile=(15, 17), offsets=(1, -1),
                   planes=(-10, 50), cached=True, lock=227, bounds=(18, 43))
        for kind in (0, 1, 2):
            yield dict(flags=mode+128, z=z, occlusion=(kind, 0, W-1, 1, 2, 25))
            yield dict(flags=mode+128, z=z, occlusion=(kind, 29, 37, 12, 42, 28))
        for span in ((1, 14), (55, 60), (26, 45), (30, 30), (27, 28), (29, 32)):
            yield dict(flags=mode+128, z=z, occlusion=(0, *span, 1, 2, 0))
        for d1, d2, front in ((200000, 180000, 0), (120000, 5, 1), (1, 120000, 1), (1, 120000, 0)):
            yield dict(flags=mode+128, z=z, occlusion=(2, 27, 35, d1, d2, 22), front=front)

    for angle, x, y in ((0, -1, 0), (0, 400, 320), (0, 400, -320), (0, 400, 140),
                        (0, 400, -165), (0, 400, 450), (0, 400, -475), (0, 20, 5),
                        (1024, 400, 0), (1792, 600, 0), (256, 400, 0), (170, 800, 0)):
        yield dict(flags=16, x=x, y=y, angle=angle)
    yield dict(flags=16+64, angle=0, draw=False)
    yield dict(flags=16+128, planes=(-100, 100), tile=(17, 17), visibility=5)
    for start, end, yc in ((200, 600, 0), (600, 200, 0), (100, 800, 30),
                           (225, 805, -40), (600, 850, 25), (400, 400, 0)):
        for adj in (0, SECTOR):
            yield dict(flags=16, occlusion=(1, 0, W-1, 128, 131072, 12),
                       wall=(start, yc, end, yc), next_sector=adj)
    for x, y, z, angle in ((400, 0, 0, 0), (400, 0, -1024, 0), (400, -280, 1024, 0),
                           (400, 300, 1024, 0), (400, 0, 5000, 128), (400, 0, -5000, 128),
                           (850, 0, 2048, 64), (60, 80, 1500, 1792), (100, -10, -1000, 126),
                           (-400, 0, 2500, 0), (400, -700, 1000, 0), (400, 700, -1000, 0)):
        yield dict(flags=32, x=x, y=y, z=z, angle=angle, pick=(32, 28 if z > 0 else 20))
    for z in (-1024, 1024):
        for flags in (96, 104):
            yield dict(flags=flags, z=z, visibility=32)

    yield dict(depth=1025, planes=(-2000000, 2000000), tile=(8, 1024))
    for y in (272, 528):
        yield dict(flags=16, y=y)
    yield dict(flags=16, occlusion=(1, 0, W-1, 128, 131072, 22), wall=(650, 19, 200, 19))
    for mode, z in ((0, 0), (16, 0), (32, 1024)):
        yield dict(flags=mode, z=z, invalid_tile=True, draw=True)
        yield dict(flags=mode, z=z, occlusion=(3, 22, 38, 1, 1, 10))
    for left in (400, 650):
        for adj in (0, SECTOR):
            yield dict(flags=32, z=1024, occlusion=(1, 22, 38, 1, 200000, 9),
                       wall=(left, -90, left, 90), next_sector=adj)

    # Round the last texture column and clip an upper sprite at the right edge.
    yield dict(flags=16, x=480, y=-61, z=636, angle=1695, tile=(64, 16))
    yield dict(flags=32, y=300, z=-1024, repeat=(64, 60))
    # Oblique walls put either end nearer the camera. Also restrict the
    # lower clipping plane of a floor sprite without relying on a depth tie.
    for angle in (256, 1792):
        yield dict(flags=16+128, angle=angle, occlusion=(1, 22, 38, 131072, 128, 22))
    yield dict(flags=32+128, angle=256, z=1024, bounds=(0, 25),
               occlusion=(1, 22, 38, 131072, 128, 22))


def clear_helpers(code, base, seen, starts):
    # The renderer always clears a whole number of aligned 16-bit columns.
    # Probe the generic odd-size and unaligned paths independently.
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(base, bytes(code))
    cpu.hook_add(UC_HOOK_CODE, lambda uc, pc, size, _: seen.add(pc-base), None, base, base+len(code)-1)
    window = 0x200000
    for start in starts:
        for skew, length in ((0, 3), (1, 8), (0, 9), (2, 6)):
            dst = 4 + skew
            cpu.mem_write(window, bytes([0x77]) * 24)
            cpu.reg_write(reg.UC_X86_REG_EDI, window + dst)
            cpu.reg_write(reg.UC_X86_REG_ECX, length)
            cpu.reg_write(reg.UC_X86_REG_EAX, 0)
            cpu.emu_start(base + start, base + start + 61, count=128)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == base + start + 61
            assert cpu.reg_read(reg.UC_X86_REG_EDI) == window + dst + length
            expected = bytearray([0x77]) * 24
            expected[dst:dst+length] = bytes(length)
            assert cpu.mem_read(window, 24) == expected


# Internal targets other than the common stack release. These are offsets
# in drawsprite, independent of any of the private compiler layouts.
SPRITE_BRANCHES = {
    0x18b: 0xa69, 0x4fe: 0x549, 0x54b: 0x500, 0xa6c: 0x18a5,
    0x1438: 0x143c, 0x1457: 0x1678, 0x14f5: 0x1678, 0x159b: 0x1452,
    0x2aa6: 0x2acd,
}


def check_branches(unit, decoded, size):
    import world_sprite_layout as layout
    body = {pc: (n, op, arg) for pc, n, op, arg in decoded}
    # The additional passes contribute branches only. Two short jumps
    # are already present in the projection pass.
    for _, owner, start, offset, count in layout.placements():
        if owner != unit:
            continue
        if owner in ('sprbody', 'sprproj', 'sprclip') and start not in SPRITE_BRANCHES:
            continue
        n, op, arg = body[offset]
        assert count == n and op.startswith('j'), (unit, start)
        target = int(arg, 0)
        assert target in body
        if start in SPRITE_BRANCHES:
            assert target - offset == SPRITE_BRANCHES[start] - start
        else:
            assert target == size - 11, (unit, start, target)


def exercise(base, code, unit=None):
    if unit is None:
        size, instructions, starts = SIZE, 3051, (0x68e, 0x171d, 0x2887)
        frame = 200
    else:
        import world_sprite_layout as layout
        size = layout.PUBLICS[unit][1]
        instructions, starts = layout.COVERAGE[unit]
        frame = 208 if unit in layout.LARGE_FRAMES else 200
    assert code[6:12] == b'\x81\xec' + pack('<I', frame)
    assert code[-11:-5] == b'\x81\xc4' + pack('<I', frame)
    seen = set()
    calls = {FUNCTION_ADDRESSES[name + '_']: name for name in CALLS}
    guest = TraceGuest(base, code, calls, seen=seen)
    fingerprint = sha256()
    for count, params in enumerate(cases(), 1):
        try:
            trace, selected, arrays, state = run(guest, **params)
        except Exception as exc:
            raise AssertionError((base, count, params, exc)) from exc
        fingerprint.update(pack('<II8i', len(trace), selected, *state))
        for name, args in trace:
            fingerprint.update(name.encode('ascii') + b'\0')
            fingerprint.update(pack(f'<{len(args)}I', *args))
        for array in arrays:
            fingerprint.update(array)
    # The original image provides the same baseline for both load addresses.
    assert count == 133 and len(seen) == instructions - 12, (count, len(seen))
    clear_helpers(code, base, seen, starts)
    decoded = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(bytes(code), 0))
    assert len(decoded) == instructions and sum(n for _, n, _, _ in decoded) == len(code) == size
    assert seen == {pc for pc, _, _, _ in decoded}
    if unit is not None:
        check_branches(unit, decoded, size)
    assert fingerprint.hexdigest() == '6245fcc070feb741c7bc6266a5e1e1c2cd1f3c719c8ceb64f8524c4c9d3bcc23', fingerprint.hexdigest()
    print(f'PASS: sprite rendering at {base:#x}, {count} scenes, {instructions-12} instructions plus 12 in helper tests')
    return seen | {size}


def call_counts():
    targets = {FUNCTION_ADDRESSES[n + '_']: 2 if n in ('owallmost', 'maskwallscan',
               'transmaskwallscan') else 1 for n in CALLS}
    targets[EXIT] = 1
    return targets


def check_generated(module, blob):
    for base in (ENTRY, 0x330000):
        code, data, local, calls = module.bind(blob, base=base, loaded=True)
        assert (len(code), len(data), len(local), len(calls)) == (SIZE, 582, 0, 15)
        assert Counter(calls.values()) == call_counts()
        assert calls[SIZE - 4] == EXIT and code[-5] == 0xe9
        exercise(base, code)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path, nargs='?')
    args = parser.parse_args()
    executable = args.executable.read_bytes()
    if args.build:
        import world_sprite_layout as layout
        from build_watcom100a import world_sprite
        from renderer_placements import check_passes

        check_passes(executable, args.build, world_sprite(), layout, exercise,
                     references=layout.REFERENCES, calls=call_counts(), totals=layout.TOTALS, shared_exit=EXIT)
    else:
        exercise(ENTRY, image(executable)[ENTRY:ENTRY + SIZE])
