"""Trace complete wall bunches with controlled plane projections and raster calls."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn import x86_const as reg

from bunch_fixture import ARGS, MOVED, Scene, addr, exercise
from check_start_hook import image
from verify_c_leaf import FUNCTION_ADDRESSES

ENTRY, SIZE, EXIT = 0x45610, 7950, 0x4abbe
BUNCH, SCAN, WALL, SECTOR, OTHER = 3, 7, 13, 5, 11
WIDTH = 9
CALLS = dict(wallmost=4, grouscan=4, ceilscan=3, florscan=3, animateoffs=2,
             wallscan=6, prepwall=2, scansector=1)


def cases():
    for y in (2, 23, 44):
        yield dict(pick=y)
    yield dict(flags=260, animate=True, invalid=True, visibility=39, height=53)
    yield dict(mask=15, last_open=False)
    yield dict(hide=True)
    yield dict(columns=1)
    yield dict(planes=2)
    for flags in (0, 2, 260, 278, 32, 292):
        yield dict(portals=(True,), flags=flags, pick=13)
        yield dict(portals=(True,), flags=flags, pick=33, animate=True, invalid=True,
                   height=53, visibility=12)
    for top, bottom in ((-1400, 1300), (-1024, 1024), (-1400, 900), (-600, 1300),
                        (-640, 512), (0, 0)):
        for eye in (-960, 0, 960):
            yield dict(portals=(True,), neighbor=(top, bottom), eye=eye, pick=24)
    yield dict(portals=(True,), neighbor=(-1024, 1024), flags=32, pick=24)
    yield dict(portals=(True,), neighbor=(-1024, 1024), flags=32+256+4, pick=24,
               animate=True, invalid=True, visibility=131, height=45)
    yield dict(portals=(True,), neighbor=(0, 0), slope=2, tilt=0)
    yield dict(portals=(True,), neighbor=(0, 0), slope=2, tilt=29)
    yield dict(portals=(True,), planes=2, slope=2, bounds=(50, 1))
    yield dict(portals=(True,), planes=2, slope=2, bounds=(3, 46), last_open=False)
    yield dict(portals=(True,), neighbor=(-1800, 1600), clip=(0, 4))
    yield dict(portals=(True,), neighbor=(-1800, 1600), clip=(42, 48))
    yield dict(portals=(True,), clip=(0, 12))
    yield dict(portals=(True,), planes=2, visited=True)
    yield dict(portals=(True,), planes=2, last_open=False)
    yield dict(portals=(True,), neighbor=(-1800, 1600), bounds=(42, 1), last_open=False)
    yield dict(planes=1, sky=1, constant=True, portals=(False, True, False), slope=1)
    for kind in (0, 1, 2):
        for split in (False, True):
            yield dict(planes=1, sky=kind, portals=(False, True, False), slope=1, split=split)
    yield dict(planes=1, sky=2, portals=(True, True), slope=1, flags=32,
               height=55, animate=True, invalid=True, visibility=31, vertical=32768)


def run(s: Scene, *, planes=0, mask=0, flags=0, neighbor=(-600, 512), portals=(False,),
        eye=0, slope=0, tilt=13, visited=False, pick=None, hide=False, last_open=True, columns=64,
        bounds=(16, 30), clip=(0, 48), visibility=0, animate=False, invalid=False, height=64,
        sky=1, split=False, vertical=65536, constant=False):
    cpu, put, get = s.cpu, s.put, s.get
    calls = Counter()
    ranges = {}
    tile = -1 if invalid else 5
    for name, value in (('globalposz', eye), ('globalhoriz', 23), ('globalvisibility', 640),
                        ('parallax_visibility', 480), ('smostwallcnt', 0), ('ydimen', 48),
                        ('xdimscale', 16384), ('sky_angle_scale', 1 << 28),
                        ('parallaxyscale', vertical), ('halfxdimen', 16)):
        put(name, value, fmt='i')
    put('picking_x', 7, fmt='i')
    put('searchit', 2 if pick is not None else 0)
    put('searchy', pick or 0, fmt='i')
    put('room_columns_left', columns)
    put('room_mask_count', 3)
    put('gotsector', 8 if visited else 0, OTHER//8, 'B')
    put('bunchfirst', SCAN, BUNCH)
    put('bunchlast', SCAN + len(portals) - 1, BUNCH)
    put('parallaxtype', sky, fmt='B')
    put('pskybits_fate', 3)
    for i in range(8):
        put('pskyoff', i if split else 0, i)
    for i in range(16):
        put('pow2long', 1 << i, i, 'i')
        put('picsiz', 0x64, i, 'B')
        put('tilesizy', height, i)
        put('picanm', 64 if animate else 0, i, 'i')
    for i in range(36):
        put('column_angles', 0 if constant else i*91-730, i)
        put('sintable', 14000-i*57, (i*91-730+512) & 2047)

    for index, heights, mode in ((SECTOR, (-1024, 1024), planes), (OTHER, neighbor, slope)):
        sec = addr('sector') + index * 40
        cpu.mem_write(sec+4, pack('<iihhhh', *heights, mode, mode, tile, 0))
        cpu.mem_write(sec+20, pack('<bBBBhhbBBBB', -7, 4, 7, 11, tile, tilt, -3, 5, 3, 1, visibility))
    for i, portal in enumerate(portals):
        z = SCAN + i
        left, right = 3 + WIDTH*i, 2 + WIDTH*(i+1)
        ranges[z] = left, right
        put('scan_sector', SECTOR, z)
        put('thewall', WALL+i, z)
        put('p2', z+1 if i+1 < len(portals) else -1, z)
        put('xb1', left, z, 'i')
        put('xb2', right, z, 'i')
        for x in range(left, right+1):
            closed = hide or (x == right and not last_open)
            put('room_upper_clip', 1 if closed else clip[0], x)
            put('room_lower_clip', 0 if closed else clip[1], x)
        for wall in (WALL+i, WALL+8+i):
            cpu.mem_write(addr('wall') + 32*wall + 10,
                          pack('<hhhhhbBBBBB', WALL+8+i, OTHER if portal else -1, flags,
                               tile, tile, -11, 3, 8, 8, 4, 1))

    def callback(uc, pc, size, name):
        calls[name] += 1
        sp = uc.reg_read(reg.UC_X86_REG_ESP)
        ret, = unpack('<I', uc.mem_read(sp, 4))
        assert s.base < ret <= s.base + SIZE
        args = tuple(uc.reg_read(r) for r in ARGS[:CALLS[name]])
        if len(args) < CALLS[name]:
            args += unpack('<II', uc.mem_read(sp + 4, 8))
        s.trace.update(name.encode('ascii') + pack(f'<{len(args)}I', *args))
        result = 0
        if name == 'wallmost':
            buf, z, sector, side = args
            side &= 255
            assert side in (0, 1) and sector in (SECTOR, OTHER)
            key = (('uplc', 'dplc') if sector == SECTOR else ('dwall', 'uwall'))[side]
            assert buf == addr(key)
            left, right = ranges[z]
            value = (8, 40)[side] if sector == SECTOR else bounds[side]
            for i in range(left, right+1):
                put(key, value, i)
            result = mask
        elif name == 'animateoffs':
            assert animate and args[0] == (0 if invalid else tile)
            result = 1
        elif name == 'prepwall':
            z, wall = args
            assert wall == addr('wall') + (WALL+z-SCAN)*32
        elif name == 'scansector':
            assert args == (OTHER,) and not (visited or flags & 32)
        elif name == 'wallscan':
            assert args[0] <= args[1]
            assert args[4:] in ((addr('swall'), addr('lwall')), (addr('sky_values'), addr('sky_columns')))
        else:
            assert args[:3] == (3, 2 + WIDTH*len(portals), SECTOR)
        uc.reg_write(reg.UC_X86_REG_EAX, result)
        uc.reg_write(reg.UC_X86_REG_ESP, sp + (12 if len(args) == 6 else 4))
        uc.reg_write(reg.UC_X86_REG_EIP, ret)

    for name in CALLS:
        target = FUNCTION_ADDRESSES[name + '_']
        cpu.hook_add(UC_HOOK_CODE, callback, name, target, target)
    before = addr('gotsector') - 1
    probes = []
    cpu.hook_add(UC_HOOK_MEM_READ, lambda uc, op, a, n, v, _: probes.append(a), None, before, before)
    s.invoke(BUNCH, EXIT, 0)
    assert calls['wallmost'] >= 2*len(portals)
    assert get('globalhoriz', fmt='i') == 23
    if portals == (False,):
        assert len(probes) == int(not hide and columns >= WIDTH)
        assert calls['prepwall'] == int(not hide)
        if pick is not None:
            assert get('searchit') == 1 and get('searchwall') == WALL
            assert get('searchstat') == (1 if pick <= 8 else 2 if pick >= 40 else 0)
        if not hide:
            assert get('room_columns_left') == columns - WIDTH + int(not last_open)
    if flags & 32 and pick == 24:
        assert get('searchstat') == 4
    if flags & 16:
        assert get('maskwallcnt') == 1 and get('maskwall') == SCAN
    if hide:
        assert not calls['wallscan']


def flipped_sky(base, code, seen):
    """Normal sky setup clears the flip bit. Isolate each guarded negation."""
    scene = Scene(base, code, seen, sha256())
    cpu = scene.cpu
    for begin, end in ((0x296, 0x2c1), (0x8d1, 0x8fc)):
        for flags, sign in ((0, 1), (256, -1)):
            scene.put('globalorientation', flags, fmt='i')
            cpu.reg_write(reg.UC_X86_REG_EAX, 8)
            cpu.reg_write(reg.UC_X86_REG_ECX, 7)
            cpu.reg_write(reg.UC_X86_REG_EDX, 0x123456)
            cpu.emu_start(base + begin, base + end, count=32)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == base + end
            assert scene.get('globalyscale', fmt='i') == sign * 1024
            assert scene.get('globalzd', fmt='i') == sign * 0x123456


def check(base, code):
    digest = '30fee8efd4599f0bf321281ed02b72105efd71f491125f39182e33e231e4c3ac'
    exercise(base, code, cases(), run, digest, 58, (1951, 1965), (0x15e0, 0x1b81), flipped_sky)


def check_generated(module, blob):
    counts = dict(wallscan=12, animateoffs=7, wallmost=4, prepwall=4,
                  grouscan=2, scansector=2, ceilscan=1, florscan=1)
    expected = {FUNCTION_ADDRESSES[key + '_']: n for key, n in counts.items()}
    expected[EXIT] = 1
    for base in (ENTRY, MOVED):
        code, data, local, targets = module.bind(blob, base=base, loaded=True)
        assert (len(code), len(data), len(local)) == (SIZE, 622, 0)
        # Both rollback stores must refer to the regular wall counter.
        assert data[0x1ebf] == data[0x1ee6] == addr('smostwallcnt')
        assert sum(target == addr('smostwallcnt') for target in data.values()) == 17
        assert Counter(targets.values()) == expected
        assert targets[SIZE-4] == EXIT and code[-5] == 0xe9
        check(base, code)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?')
    args = parser.parse_args()
    memory = image(args.executable.read_bytes())
    check(ENTRY, memory[ENTRY:ENTRY+SIZE])
    if args.object:
        from build_watcom100a import wall_bunch
        module = wall_bunch()
        blob = args.object.read_bytes()
        check_generated(module, blob)
        assert module.bind(blob, loaded=True)[0] == memory[ENTRY:ENTRY+SIZE]
