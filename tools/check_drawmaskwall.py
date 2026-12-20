"""Exercise complete masked portals and the shared return at two independent placements."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_CODE
from unicorn import x86_const as reg

from bunch_fixture import ARGS, MOVED, SAVED, STACK, Scene, addr, exercise
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

# Pinned trace of the original calls and writes for the scenes below.
TRACE = '21501f790e7f5e1c153e3ea930b69a1dcdeef75e6b7951919a0a5b8d2a364793'
SLOT, SCAN, WALL, FRONT, BACK = 3, 5, 17, 9, 13
FIRST, LAST = 4, 12
CALLS = dict(wallmost=4, prepwall=2, animateoffs=2, wallfront=2, maskwallscan=6,
             settransreverse=0, settransnormal=0, transmaskwallscan=2)


def cases():
    for flags in (0, 4, 128, 256, 640, 900):
        yield dict(flags=flags)
        yield dict(flags=flags, visibility=39, tile=-1, height=53, animate=True,
                   adjacent=(-1500, 1300))
    for state, x, y in ((-1, 5, 10), (0, 8, 22), (2, 3, 10), (2, 13, 10),
                        (1, 4, 7), (2, 4, 8), (2, 12, 40), (2, 10, 41)):
        yield dict(state=state, x=x, y=y)
    for kind in (0, 1, 2, 3, 255):
        for lo, hi in ((1, 3), (13, 15), (2, 12), (4, 12), (6, 11), (7, 14), (11, 11), (9, 8)):
            yield dict(masks=((kind, lo, hi),))
    yield dict(masks=((0, 2, 15),), behind=True)
    yield dict(masks=((0, 5, 9), (1, 3, 10), (2, 9, 13)), flags=640, tile=4096)
    yield dict(masks=((0, 4, 12), (2, 4, 12), (1, 4, 12)), tile=4095, visibility=240)
    yield dict(masks=((1, 4, 12), (0, 3, 16), (2, 4, 11)), flags=128)


def run(s: Scene, exit_pc, tail, *, flags=0, state=2, x=6, y=19, masks=(), behind=False,
        tile=5, height=64, visibility=0, animate=False, adjacent=(-500, 500)):
    cpu, put, get = s.cpu, s.put, s.get
    put('maskwall', SCAN, SLOT)
    put('scan_sector', FRONT, SCAN)
    put('thewall', WALL, SCAN)
    put('xb1', FIRST, SCAN, 'i')
    put('xb2', LAST, SCAN, 'i')
    put('searchit', state)
    put('picking_x', x, fmt='i')
    put('searchy', y, fmt='i')
    put('globalposz', -37, fmt='i')
    put('globalvisibility', 640, fmt='i')
    wall = addr('wall') + 32 * WALL
    cpu.mem_write(wall + 12, pack('<hhhhbBBBBB', BACK, flags, 53, tile, -15, 7, 9, 11, 4, 2))
    for index, planes in ((FRONT, (-1024, 1024)), (BACK, adjacent)):
        sec = addr('sector') + 40 * index
        cpu.mem_write(sec + 4, pack('<ii', *planes))
        cpu.mem_write(sec + 32, bytes([visibility]))
    pic = tile if 0 <= tile < 4096 else 0
    put('picanm', 64 if animate else 0, pic, 'i')
    put('tilesizy', height, pic + animate)
    put('picsiz', 0x63, pic + animate, 'B')
    put('pow2long', 64, 6, 'i')
    put('smostwallcnt', len(masks), fmt='i')
    for i, (kind, lo, hi) in enumerate(masks):
        j = SCAN + 1 + i
        put('smostwall', j, i, 'i')
        put('smostwalltype', kind, i, 'B')
        put('xb1', lo, j, 'i')
        put('xb2', hi, j, 'i')
        put('smoststart', 32 * i, i)
        for col in range(lo, hi + 1):
            put('smost', (4, 43, 19)[col % 3], 32 * i + col - lo)
    seen = []
    projections = (('uwall', FRONT, 0, 8), ('uplc', BACK, 0, 10),
                   ('dwall', FRONT, 1, 40), ('dplc', BACK, 1, 38))

    def callback(uc, pc, size, name):
        sp = uc.reg_read(reg.UC_X86_REG_ESP)
        ret, = unpack('<I', uc.mem_read(sp, 4))
        assert sp == STACK - (56 if name == 'maskwallscan' else 48)
        assert s.base < ret <= s.base + 1335
        args = tuple(uc.reg_read(r) for r in ARGS[:CALLS[name]])
        if CALLS[name] == 6:
            args += unpack('<II', uc.mem_read(sp + 4, 8))
        s.trace.update(name.encode('ascii') + pack(f'<{len(args)}I', *args))
        result = 0
        if name == 'wallmost':
            buf, sector, side, value = projections[len(seen)]
            assert args == (addr(buf), SCAN, sector, side)
            for col in range(FIRST, LAST + 1):
                put(buf, value if col % 2 or sector == FRONT else value + (4 if side else -4), col)
        elif name == 'prepwall':
            assert args == (SCAN, wall)
        elif name == 'animateoffs':
            assert args == (pic, WALL + 16384)
            result = 1
        elif name == 'wallfront':
            assert args[1] == SCAN
            result = int(behind)
        elif name == 'maskwallscan':
            assert args == (FIRST, LAST, addr('uwall'), addr('dwall'), addr('swall'), addr('lwall'))
        elif name == 'transmaskwallscan':
            assert args == (FIRST, LAST)
        seen.append(name)
        uc.reg_write(reg.UC_X86_REG_EAX, result)
        uc.reg_write(reg.UC_X86_REG_ESP, sp + (12 if len(args) == 6 else 4))
        uc.reg_write(reg.UC_X86_REG_EIP, ret)

    for name in CALLS:
        target = FUNCTION_ADDRESSES[name + '_']
        cpu.hook_add(UC_HOOK_CODE, callback, name, target, target)
    stop = STACK + 128
    cpu.mem_write(STACK, pack('<II', stop, 0xaaaa5555))
    cpu.mem_write(exit_pc, tail)
    s.invoke(0xa55a0000 | SLOT, exit_pc, 0)
    cpu.emu_start(exit_pc, stop, count=8)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == stop and cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == 0x112000 + r for r in SAVED)
    assert cpu.mem_read(STACK + 4, 4) == pack('<I', 0xaaaa5555)

    expect = ['wallmost'] * 4 + ['prepwall'] + ['animateoffs'] * animate
    upper = {c: 8 + 2 * (c % 2) for c in range(FIRST, LAST + 1)}
    lower = {c: 40 - 2 * (c % 2) for c in upper}
    for kind, lo, hi in reversed(masks):
        if lo > LAST or hi < FIRST:
            continue
        expect.append('wallfront')
        if not behind and kind == 0 and lo <= FIRST and hi >= LAST:
            assert get('searchstat') == 0 and get('searchit') == state
            break
        if not behind:
            for col in range(max(FIRST, lo), min(LAST, hi) + 1):
                limit = (4, 43, 19)[col % 3]
                if kind == 0:
                    lower[col] = 0
                elif kind == 1:
                    upper[col] = max(upper[col], limit)
                elif kind == 2:
                    lower[col] = min(lower[col], limit)
    else:
        if state >= 1 and x in upper and upper[x] <= y <= lower[x]:
            assert [get(k) for k in ('searchsector', 'searchwall', 'searchstat', 'searchit')] == [FRONT, WALL, 4, 1]
        else:
            assert get('searchstat') == 0 and get('searchit') == state
        if flags & 128:
            expect.extend(['settransreverse' if flags & 512 else 'settransnormal', 'transmaskwallscan'])
        else:
            expect.append('maskwallscan')
    for col in upper:
        assert (get('uwall', col), get('dwall', col)) == (upper[col], lower[col])
    assert seen == expect and get('globalpicnum') == pic + animate


def fill(base, code, seen):
    """Odd addresses and byte counts are unreachable with short clip columns."""
    cpu = Scene(base, code, seen, sha256()).cpu
    for pos in range(4):
        for length in range(16):
            dst = STACK - 512 + pos
            cpu.mem_write(dst - 1, b'\x5a' * 18)
            cpu.reg_write(reg.UC_X86_REG_EDI, dst)
            cpu.reg_write(reg.UC_X86_REG_ECX, length)
            cpu.reg_write(reg.UC_X86_REG_EAX, 0)
            cpu.emu_start(base + 0x3a4, base + 0x3e1, count=60)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == base + 0x3e1
            assert cpu.mem_read(dst - 1, 18) == b'\x5a' + bytes(length) + b'\x5a' * (17 - length)


def check(exe, build):
    memory = image(exe)
    raw, size = LEAVES['drawmaskwall_']
    entry = raw - 0x25600
    old = FUNCTION_ADDRESSES['finish_page_']
    tail = memory[old:old + 7]
    obj = (build / 'maskdraw.obj').read_bytes()
    bound, sites = bind_leaf_details(obj, 'drawmaskwall_', DATA_OFFSETS, address=entry, functions=FUNCTION_ADDRESSES)
    assert bound == exe[raw:raw + size] and len(sites) == 106
    verify_leaf_relocations(bound, sites, read_le_fixups(exe)['pointers'], entry)
    for base, exit_pc in ((entry, old), (MOVED, MOVED + 0x14000)):
        data = {k: DS + v for k, v in DATA_OFFSETS.items()}
        funcs = dict(FUNCTION_ADDRESSES, finish_page_=exit_pc)
        code, _ = bind_leaf_details(obj, 'drawmaskwall_', data, address=base, functions=funcs)
        if base == entry:
            assert code == memory[entry:entry + size]
        assert code[-5] == 0xe9 and base + size + unpack('<i', code[-4:])[0] == exit_pc
        scenes = (dict(case, exit_pc=exit_pc, tail=tail) for case in cases())
        exercise(base, code, scenes, run, TRACE, 64, (345, 349), (), fill)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
