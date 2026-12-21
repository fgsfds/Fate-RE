"""Exercise complete wall scans, including their shared timer and stack cleanup."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_CODE, UC_HOOK_INSN
from unicorn import x86_const as reg

from bunch_fixture import ARGS, MOVED, SAVED, STACK, Scene, addr, exercise
from check_start_hook import image
from verify_c_leaf import FUNCTION_ADDRESSES

ENTRY, MASKED, SIZE = 0x48586, 3082, 6219
STOP, UPPER, LOWER, SCALE, TEXTURE_X = 0x3ff000, 0x350000, 0x350100, 0x350200, 0x350300
SCREEN, CHAIN, PALETTE, TILE = 0x320000, 0x310000, 0x380000, 0x370000
MASK, WIDTH, HEIGHT, STRIDE = 0xffffffff, 48, 32, 64
PIC, PAN, SHIFT, SHADE, HORIZON = 19, 3, 20, 5, 12
Z, YSCALE, VIEW, WIN_X, WIN_Y = 0x7fff0000, 0x30201, 5, 3, 7
CALLS = dict(loadtile=2, setupvlineasm=1, setupmvlineasm=1, getpalookup=12,
             vlineasm1=2, prevlineasm1=11, mvlineasm1=13, vlineasm4=1, mvlineasm4=1,
             faketimerhandler=1)


def cases():
    for masked in (False, True):
        for reject in ('width', 'height', 'above', 'below'):
            yield dict(masked=masked, reject=reject)
        yield dict(masked=masked, left=0, right=6, clip='trailing')
        for planar in (False, True):
            for left, right in ((1, 1), (1, 3), (2, 6), (0, 3), (0, 19), (1, 36)):
                for regular in (False, True):
                    yield dict(masked=masked, planar=planar, left=left, right=right,
                               regular=regular, cached=regular, uniform=regular)
            for clip in ('skip', 'empty', 'split', 'alternate', 'full', 'walls'):
                yield dict(masked=masked, planar=planar, clip=clip)
            # Each lane can own the lowest top edge or the highest bottom edge.
            for lane in range(4):
                yield dict(masked=masked, planar=planar, left=0, right=31,
                           lane=lane, cached=True, uniform=True)


def run(s: Scene, *, masked, planar=False, left=1, right=34, regular=False,
        reject='', cached=False, uniform=False, clip='', lane=None):
    cpu = s.cpu
    width, height = (8, 16) if regular else (7, 13)
    if reject == 'width':
        width = 0
    if reject == 'height':
        height = -1
    s.put('globalpicnum', PIC)
    s.put('globalshiftval', SHIFT)
    s.put('tilesizx', width, PIC)
    s.put('tilesizy', height, PIC)
    s.put('picsiz', 0x43, PIC, 'B')
    s.put('chainstat', int(planar), fmt='B')
    s.put('walock', 210 if cached else 11, PIC, 'B')
    s.put('gotpic', 0x40, PIC >> 3, 'B')
    s.put('waloff', TILE if cached else 0, PIC, 'i')
    s.put('palookup', PALETTE, 2, 'i')
    for name, value in dict(globalpal=2, globalshade=SHADE, globalhoriz=HORIZON,
                            globalxpanning=PAN, globalyscale=YSCALE, globalzd=Z, globvis=0x10000,
                            ydimen=HEIGHT, windowx1=WIN_X, windowy1=WIN_Y, viewoffset=VIEW,
                            frameplace=SCREEN, chainplace=CHAIN).items():
        s.put(name, value, fmt='i')
    for i in range(16):
        s.put('pow2long', 1 << i, i, 'i')
    for i in range(HEIGHT + 1):
        s.put('ylookup', i * STRIDE, i, 'i')

    expected, actual = {}, {}
    for x in range(WIDTH):
        index = (x // 4 if planar else x) % 4
        top, bottom = 2 + x % 4, 28 - x % 5
        first, stop = 3 + (x * 3) % 5, 27 - (x * 3) % 5
        if lane is not None:
            first = 11 if lane == index else 7
            stop = 17 if lane == index else 22
        if clip == 'trailing' and x >= 4:
            top, bottom = 9, 20
        if (clip == 'skip' and x < 8) or clip == 'empty':
            first, stop = 30, 1
        if clip == 'alternate' and x & 1:
            first = stop
        if clip == 'walls' and (x < 4 or x > 29 or 8 <= x <= 23):
            bottom = top
        if clip == 'split':
            if index & 1:
                first = 18
            else:
                stop = 15
        if clip == 'full':
            top, bottom = 0, HEIGHT
        if reject == 'above':
            top = HEIGHT + 1
        if reject == 'below':
            bottom = -1
        cpu.mem_write(UPPER + 2*x, pack('<h', top))
        cpu.mem_write(LOWER + 2*x, pack('<h', bottom))
        s.put('room_upper_clip', first, x)
        s.put('room_lower_clip', stop, x)
        s.put('startumost', first + WIN_Y, x + WIN_X)
        s.put('startdmost', stop + WIN_Y, x + WIN_X)
        factor = 9 if uniform else x * 257 + 1
        column = (x * 5 + 4) % 17
        cpu.mem_write(SCALE + x*4, pack('<i', factor))
        cpu.mem_write(TEXTURE_X + x*4, pack('<i', column))
        if not reject and left <= x <= right:
            step = factor * YSCALE & MASK
            palette = PALETTE + (((factor + SHADE) & 31) << 8)
            tex = TILE + ((column + PAN) % width) * height
            for y in range(max(top, first), min(bottom, stop)):
                expected[x, y] = step, palette, tex, (Z + step * (y - HORIZON + 1)) & MASK

    ports, calls = [], Counter()

    def out(_, port, size, value, __):
        assert planar and (port, size) == (0x3c5, 1) and value in (1, 2, 4, 8)
        ports.append(value)
        s.trace.update(pack('<I', value))

    def paint(pointer, count, step, pal, texture, phase):
        assert 0 < count <= HEIGHT
        y, x = divmod(pointer - (CHAIN if planar else SCREEN), STRIDE)
        if planar:
            x = x * 4 + ports[-1].bit_length() - 1
        x -= VIEW
        for row in range(y, y + count):
            assert (x, row) not in actual, (x, row)
            actual[x, row] = step, pal, texture, phase
            phase = (phase + step) & MASK
        return phase

    def call(machine, pc, size, name):
        calls[name] += 1
        eax, edx, ebx, ecx, esi, edi = (machine.reg_read(r) for r in (*ARGS, *SAVED[3:5]))
        s.trace.update(name.encode('ascii'))
        if name == 'loadtile':
            assert eax == PIC and not cached
            s.put('waloff', TILE, PIC, 'i')
        elif name == 'getpalookup':
            assert edx == SHADE
            machine.reg_write(reg.UC_X86_REG_EAX, (eax + edx) & 31)
        elif name.startswith('setup'):
            assert eax == SHIFT and name == ('setupmvlineasm' if masked else 'setupvlineasm')
        elif name.endswith('1'):
            assert (name == 'mvlineasm1') == masked
            phase = paint(edi, ecx + 1, eax, ebx, esi, edx)
            machine.reg_write(reg.UC_X86_REG_EAX, phase)
        elif name.endswith('4'):
            assert (name == 'mvlineasm4') == masked
            for i in range(4):
                step, pal, tex, phase = (s.get(key, i, 'i') & MASK
                                         for key in ('vince', 'palookupoffse', 'bufplce', 'vplce'))
                value = paint(edi + i, ecx, step, pal, tex, phase)
                cpu.mem_write(addr('vplce') + 4*i, pack('<I', value))
        else:
            assert name == 'faketimerhandler'

    cpu.hook_add(UC_HOOK_INSN, out, None, 1, 0, reg.UC_X86_INS_OUT)
    for name in CALLS:
        pc = FUNCTION_ADDRESSES[name + '_']
        cpu.mem_write(pc, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, call, name, pc, pc)
    saved = (0x12345678, 0x34567890, 0x98765432)
    for r, value in zip((*ARGS, *SAVED[3:]), (left, right, UPPER, LOWER, *saved), strict=True):
        cpu.reg_write(r, value)
    cpu.mem_write(STACK, pack('<4I', STOP, SCALE, TEXTURE_X, 0xabcdef01))
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    cpu.emu_start(s.base + (MASKED if masked else 0), STOP, count=60000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP and cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 12
    assert tuple(cpu.reg_read(r) for r in SAVED[3:]) == saved
    assert cpu.mem_read(STACK + 12, 4) == pack('<I', 0xabcdef01)
    assert s.get('walock', PIC, 'B') == (210 if cached else 199)
    assert s.get('gotpic', PIC >> 3, 'B') == 0x40 | (1 << (PIC & 7))
    assert calls['faketimerhandler'] == int(not reject)
    assert calls['loadtile'] == int(not cached and not reject)
    assert calls['setupmvlineasm' if masked else 'setupvlineasm'] == int(not reject)
    planes = range(min(4, right - left + 1) + 1) if planar and not reject else ()
    assert ports == [1 << ((VIEW + left + i) & 3) for i in planes], ports
    assert actual == expected, next((k, actual.get(k), expected.get(k)) for k in actual.keys() | expected
                                    if actual.get(k) != expected.get(k))


def check(base, code):
    digest = '09b242de2c4278b05fbd540ad073eab8b571b52a8dfb87c050047d5c1c327a56'
    exercise(base, code, cases(), run, digest, 98, (1689, 1689), ())


def check_generated(module, blob):
    expected = {FUNCTION_ADDRESSES[name + '_']: count for name, count in CALLS.items()}
    assert module.regions == ((0, MASKED, 'wallscan_'), (MASKED, SIZE, 'maskwallscan_'))
    for base in (ENTRY, MOVED):
        code, data, local, targets = module.bind(blob, base=base, loaded=True)
        assert (len(code), len(data), len(local)) == (SIZE, 368, 0)
        assert Counter(targets.values()) == expected
        check(base, code)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?')
    args = parser.parse_args()
    memory = image(args.executable.read_bytes())
    check(ENTRY, memory[ENTRY:ENTRY + SIZE])
    if args.object:
        from build_watcom100a import wall_columns
        module = wall_columns()
        blob = args.object.read_bytes()
        check_generated(module, blob)
        assert module.bind(blob, loaded=True)[0] == memory[ENTRY:ENTRY + SIZE]
