"""Check the whole polygon fill unit, VGA plane selection and the original shared return."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_CODE, UC_HOOK_INSN
from unicorn import x86_const as reg

from bunch_fixture import MOVED, SAVED, STACK, exercise
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)


# Fingerprint of ordered writes in the original, including every edge bucket.
TRACE = '3a65b139326a82f6bfc22ea1dcffa8171aa61973f382c416d130db8a9b7e246a'
CALLS = {'setuphlineasm4': 2, 'hlineasm4': 6, 'mhline': 6, 'thline': 6,
         'mhlineskipmodify': 6, 'thlineskipmodify': 6, 'faketimerhandler': 0}
WIDTH, HEIGHT, SHADE, TEXTURE = 35, 20, 11, 0x25c000
PACKED, PLANAR, STRIDE = 0x41000, 0xa0000, 173
U, V, DU, DV, STEP_X, STEP_Y, ASPECT = 7021, -8903, 219, -103, 937, -463, 77824
STOP = STACK + 0x1000


def cases():
    from check_fillpolygon_edges import CASES, F

    def box(left, right, top=2, bottom=6):
        return ((left*F, top*F), (right*F, top*F), (right*F, bottom*F), (left*F, bottom*F))

    shapes = [loops for loops, h, bounds in CASES if not bounds]
    shapes += [(box(1, 2),), (box(3, 6),), (box(9, 23)[::-1],),
               (box(0, 1), box(6, 15), box(23, 32)),
               (box(25, 28), box(1, 17), box(19, 21))]
    for chain in (0, 1):
        for mode in (0, 1, 2, 255):
            for loops in shapes:
                yield dict(chain=chain, mode=mode, loops=loops)
    # Clamped rows with no vertical edges need no off-screen sample buffers.
    for loops in ((), (box(2, 6, -1, -1),), (box(2, 8, HEIGHT, HEIGHT),)):
        yield dict(chain=0, mode=0, loops=loops)


def crossings(loops):
    """Compute independent half-open horizontal spans with signed 16.16 edge steps."""
    from check_clippoly_first_pass import trunc
    from check_fillpolygon_edges import F
    edges = {}
    for loop in loops:
        for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
            if y0 // F == y1 // F:
                continue
            step = trunc((x1 - x0) * F, y1 - y0)
            start_x, start_y = (x0, y0) if y0 < y1 else (x1, y1)
            first = start_y // F
            x = start_x + (((first + 1)*F - 1 - start_y) * step // F)
            for y in range(first, max(y0, y1) // F):
                edges.setdefault(y, ([], []))[int(y0 < y1)].append(x // F)
                x += step
    for y, (left, end) in sorted(edges.items()):
        assert len(left) == len(end) <= 21
        for x1, stop in zip(sorted(left), sorted(end)):
            if x1 < stop:
                yield y, x1, stop - 1


def expected_draws(loops, chain, mode):
    scale = 4 if chain else 1
    yield ('setuphlineasm4', DU * scale, DV * scale)
    for y, left, right in crossings(loops):
        dy = y + 1 - HEIGHT // 2
        u = U + dy * (STEP_X * ASPECT >> 16)
        v = V + dy * (STEP_Y * ASPECT >> 16)
        if chain and mode > 1:
            yield ('out', 0x3ce, 1, 4)
        for x in range(left, min(right + 1, left + scale)):
            if chain:
                yield ('out', 0x3c5, 1, 1 << (x & 3))
                if mode > 1:
                    yield ('out', 0x3cf, 1, x & 3)
            dx = x + 1 - WIDTH // 2
            bx, by = dx * DU + u, dx * DV - v
            dest = (PLANAR if chain else PACKED) + y * STRIDE + x // scale
            length = (right - x) // scale
            if mode == 0:
                yield ('hlineasm4', length, -1, SHADE << 8, by, bx, dest)
            else:
                name = 'mhline' if mode == 1 else 'thline'
                yield (name if x == left else name + 'skipmodify', TEXTURE, bx, length << 16, 0, by, dest)
    yield ('faketimerhandler',)


def run(scene, loops, chain, mode, exit_pc, tail):
    from check_fillpolygon_opaque import REGISTERS

    cpu, put, get = scene.cpu, scene.put, scene.get
    values = dict(xdim=WIDTH, ydim=HEIGHT, globalx1=STEP_X, globaly2=STEP_Y, xyaspect=ASPECT,
                  globalposx=U, globalposy=V, asm1=DU, asm2=DV, frameplace=PACKED, chainplace=PLANAR,
                  globalshade=SHADE, globalbufplc=TEXTURE, transarea=91)
    for name, value in values.items():
        put(name, value, fmt='i')
    put('globalpolytype', mode, fmt='B')
    put('chainstat', chain, fmt='B')
    for row in range(HEIGHT):
        put('ylookup', row * STRIDE, row, 'i')
    npoints = 0
    for loop in loops:
        for i, (x, y) in enumerate(loop):
            put('rx1', x, npoints + i, 'i')
            put('ry1', y, npoints + i, 'i')
            put('xb1', npoints + (i+1) % len(loop), npoints + i, 'i')
        npoints += len(loop)

    events = []

    def callback(uc, pc, size, name):
        sp = uc.reg_read(reg.UC_X86_REG_ESP)
        assert sp == STACK - 24 - 88 - 4
        ret, = unpack('<I', uc.mem_read(sp, 4))
        assert scene.base < ret <= scene.base + 2026
        args = tuple(uc.reg_read(r) for r in REGISTERS[:CALLS[name]])
        if len(args) == 6:
            scale = 4 if chain else 1
            assert get('asm1', fmt='i') == DU * scale
            assert get('asm2', fmt='i') == DV * scale
        events.append((name, *args))
        uc.reg_write(reg.UC_X86_REG_ESP, sp + 4)
        uc.reg_write(reg.UC_X86_REG_EIP, ret)

    def port(uc, address, size, value, data):
        events.append(('out', address, size, value))

    for name in CALLS:
        dest = FUNCTION_ADDRESSES[name + '_']
        cpu.hook_add(UC_HOOK_CODE, callback, name, dest, dest)
    cpu.hook_add(UC_HOOK_INSN, port, None, 1, 0, reg.UC_X86_INS_OUT)

    cpu.mem_write(exit_pc, tail)
    cpu.mem_write(STACK, pack('<I', STOP))
    scene.invoke(npoints, exit_pc, 0)
    cpu.emu_start(exit_pc, STOP, count=8)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP and cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == 0x112000 + r for r in SAVED)
    assert get('asm1', fmt='i') == DU and get('asm2', fmt='i') == DV
    area = sum(right - left for _, left, right in crossings(loops)) if mode > 1 else 0
    assert get('transarea', fmt='i') == 91 + area
    expected = [(name, *(a & 0xffffffff for a in args)) for name, *args in expected_draws(loops, chain, mode)]
    assert len(events) == len(expected), (len(events), len(expected))
    for actual, wanted in zip(events, expected):
        assert actual == wanted, (actual, wanted)


def check(exe, build):
    memory = image(exe)
    raw, size = LEAVES['fillpolygon_']
    entry = raw - 0x25600
    old = FUNCTION_ADDRESSES['finish_page_']
    tail = memory[old:old + 7]
    assert tail == bytes.fromhex('5d5f5e5a595bc3')
    obj = (build / 'fillpoly.obj').read_bytes()
    bound, sites = bind_leaf_details(obj, 'fillpolygon_', DATA_OFFSETS, address=entry, functions=FUNCTION_ADDRESSES)
    assert bound == exe[raw:raw + size] and len(sites) == 79
    verify_leaf_relocations(bound, sites, read_le_fixups(exe)['pointers'], entry)
    for base, exit_pc in ((entry, old), (MOVED, MOVED + 0x14000)):
        data = {k: DS + v for k, v in DATA_OFFSETS.items()}
        funcs = dict(FUNCTION_ADDRESSES, finish_page_=exit_pc)
        code, _ = bind_leaf_details(obj, 'fillpolygon_', data, address=base, functions=funcs)
        if base == entry:
            assert code == memory[entry:entry + size]
        assert code[-5] == 0xe9 and base + size + unpack('<i', code[-4:])[0] == exit_pc
        scenes = (dict(case, exit_pc=exit_pc, tail=tail) for case in cases())
        exercise(base, code, scenes, run, TRACE, 75, (576, 576), ())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
