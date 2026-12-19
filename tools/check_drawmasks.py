"""Replay shell sorting, sprite compaction and both shared return owners."""
import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack, pack_into, unpack_from

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
    parsed_leaf_object, verify_leaf_relocations,
)

ENTRY, SIZE, MOVED = 0x4cc8a, 1289, 0x380000
FRONT, SPRITE, WALL = 0x45527, 0x4d6ca, 0x4d193
RELEASE, RESTORE = 0x4b026, 0x4abbe
STACK, STOP = 0x3f0000, 0x3ff000
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)


def addr(name):
    return DS + DATA_OFFSETS['_' + name]


def record(identity, depth, side=0, z=0, kind=0, status=0):
    # Fill unused sprite fields too. Check all 44 bytes after every copy.
    data = bytearray((identity * 13 + i) & 255 for i in range(44))
    pack_into('<iiiH', data, 0, depth + 17, side - 23, z + 9, kind)
    pack_into('<h', data, 26, status)
    pack_into('<h', data, 30, identity)
    return bytes(data)


def projection(sprites):
    rows = [[raw, 0, 0] for raw in sprites]
    for i in reversed(range(len(rows))):
        raw = rows[i][0]
        x, y, _, flags = unpack_from('<iiiH', raw)
        # cos=64 and sin=0 make the two dmulscale6 results exact.
        depth, side = x - 17, y + 23
        if depth > 1024:
            product = (side + depth) * (320 << 7)
            rows[i][1] = (abs(product) // depth) * (-1 if product < 0 else 1)
        elif not flags & 48:
            rows[i] = rows[-1]
            rows.pop()
            continue
        rows[i][2] = depth
    return rows


def before(left, right):
    def key(item):
        raw, _, depth = item
        return depth, unpack_from('<h', raw, 26)[0]

    if key(left) != key(right):
        return key(left) < key(right)
    a, b = (row[0] for row in (left, right))
    x, y = (unpack_from('<i', raw, 8)[0] - 9 for raw in (a, b))
    if a[12] & 48 == 32:
        if b[12] & 48 != 32:
            y -= 256
        return (x < 0) != (x < y)
    if b[12] & 48 == 32:
        return (y < 0) == (x - 256 > y)
    return False


def expected(sprites, walls):
    rows = projection(sprites)
    gap = len(rows) // 2
    while gap:
        for start in range(len(rows) - gap):
            i = start
            while i >= 0 and not before(rows[i], rows[i + gap]):
                rows[i], rows[i + gap] = rows[i + gap], rows[i]
                i -= gap
        gap //= 2
    events = []

    def emit(op, i):
        events.append((op, i, *rows[i]))

    for j in reversed(range(len(walls))):
        low, high, visible = walls[j]

        def in_front(i):
            emit(('front', 80 + j), i)
            return unpack_from('<h', rows[i][0], 30)[0] in visible

        while rows and not in_front(len(rows) - 1):
            emit('sprite', len(rows) - 1)
            rows.pop()
        for i in reversed(range(len(rows) - 1)):
            if low <= rows[i][1] >> 8 <= high and not in_front(i):
                emit('sprite', i)
                rows.pop(i)
        events.append(('wall', j))
    for i in reversed(range(len(rows))):
        emit('sprite', i)
    return events


def scenarios():
    a = record(1, 2048)
    b = record(2, 2048, 1024, -20, 32, -1)
    c = record(3, 4096, -6144)
    d = record(4, 8192, 8192)
    e = record(5, 16384)
    yield [], []
    yield [], [(0, 320, set()), (-20, 0, set())]
    yield [record(1, 1024), record(2, -1)], []
    yield [record(1, 1025), record(2, 1024), record(3, 1024, kind=16), c], []
    yield [a, b, c, d, e], [(0, 320, set())]
    yield [a, b, c, d, e], [(160, 320, {5})]
    yield [a, b, c, d, e], [(-80, 320, {1, 2, 5}), (160, 320, {5})]
    yield [e, d, c, b, a], [(161, 319, {3, 4}), (-80, 160, {1, 5})]
    for flags in ((32, 0), (0, 32), (32, 32), (16, 16)):
        for left, right in ((-400, -100), (-1, 0), (0, 1), (300, 25)):
            yield [record(1, 4096, z=left, kind=flags[0]),
                   record(2, 4096, z=right, kind=flags[1])], []


def run(code, entry, exits, sprites, walls, planar):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(entry, code)
    for pc, body in exits.items():
        cpu.mem_write(pc, body)
    for pc in (FRONT, SPRITE, WALL):
        cpu.mem_write(pc, b'\xc3')
    for name, value in (('vidoption', planar), ('globalposx', 17), ('globalposy', -23),
                        ('globalposz', 9), ('cosglobalang', 64), ('singlobalang', 0),
                        ('xdimen', 320), ('spritesortcnt', len(sprites))):
        cpu.mem_write(addr(name), pack('<i', value))
    cpu.mem_write(addr('maskwallcnt'), pack('<h', len(walls)))
    for j, (low, high, _) in enumerate(walls):
        cpu.mem_write(addr('maskwall') + 2 * j, pack('<h', j + 2))
        cpu.mem_write(addr('thewall') + 2 * (j + 2), pack('<h', 80 + j))
        for name, edge in (('xb1', low), ('xb2', high)):
            cpu.mem_write(addr(name) + 4 * (j + 2), pack('<i', edge))
    base = addr('tsprite')
    for i, row in enumerate(sprites):
        cpu.mem_write(base + i * 44, row)
    seed = {r: 0x55443322 + r for r in SAVED}
    for reg, value in seed.items():
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', STOP))
    events, ports, path, writes = [], [], [], []

    def get(name, index=0):
        return unpack_from('<i', cpu.mem_read(addr(name) + 4 * index, 4))[0]

    def hook(u, pc, size, _):
        sp = u.reg_read(UC_X86_REG_ESP)
        if pc in exits:
            path.append((pc, sp))
            return
        assert sp == STACK - 60
        ret = unpack_from('<I', u.mem_read(sp, 4))[0]
        assert bytes(u.mem_read(ret - 5, 5)) == b'\xe8' + pack('<i', pc - ret)
        a, d = u.reg_read(UC_X86_REG_EAX), u.reg_read(UC_X86_REG_EDX)
        if pc == WALL:
            events.append(('wall', a))
        else:
            i = a if pc == SPRITE else (a - base) // 44
            assert 0 <= i < len(sprites) and (pc == SPRITE or a == base + i * 44)
            raw = bytes(u.mem_read(base + i * 44, 44))
            events.append(('sprite' if pc == SPRITE else ('front', d),
                           i, raw, get('spritesx', i), get('spritesy', i)))
        if pc == FRONT:
            assert 0 <= d - 80 < len(walls)
            a = int(unpack_from('<h', raw, 30)[0] in walls[d - 80][2])
            u.reg_write(UC_X86_REG_EDX, 0x81c11234)
        else:
            a = 0xabeafefe
        u.reg_write(UC_X86_REG_EAX, a)

    def trace(u, access, at, size, value, _):
        if STACK - 60 <= at and at + size <= STACK:
            return
        assert any(addr(n) <= at and at + size <= addr(n) + width for n, width in (
            ('spritesortcnt', 4), ('maskwallcnt', 2), ('spritesx', 4 * len(sprites)),
            ('spritesy', 4 * len(sprites)), ('tsprite', 44 * len(sprites)), ('tempsprite', 44)))
        writes.append((at, size, value & ((1 << (size * 8)) - 1)))

    for pc in (FRONT, SPRITE, WALL, RELEASE, RESTORE):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
    cpu.hook_add(UC_HOOK_MEM_WRITE, trace)
    cpu.hook_add(UC_HOOK_INSN, lambda u, port, n, val, _: ports.append((port, n, val)),
                 None, 1, 0, UC_X86_INS_OUT)
    cpu.emu_start(entry, STOP, count=10000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == v for r, v in seed.items())
    assert path == [(RELEASE, STACK - 56), (RESTORE, STACK - 24)]
    assert ports == ([(0x3c4, 1, 2)] if planar else [])
    assert get('spritesortcnt') == 0 and bytes(cpu.mem_read(addr('maskwallcnt'), 2)) == bytes(2)
    return events, writes


def check(exe, build):
    original = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    blob = (build / 'drawproj.obj').read_bytes()
    fields = parsed_leaf_object(blob)[4]
    assert len(fields) == 79 and sum(f.relative for f in fields) == 8
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}

    def bind(obj, symbol='drawmasks_', address=ENTRY, data=DATA_OFFSETS):
        return bind_leaf_details(obj, symbol, data, address=address, functions=FUNCTION_ADDRESSES)

    raw, refs = bind(blob)
    assert raw == exe[0x7228a:0x7228a + SIZE] and len(refs) == 71
    verify_leaf_relocations(raw, refs, pointers, ENTRY)
    # Obtain both shared epilogues from the C owners without borrowing LE bytes.
    trans = (build / 'transcol.obj').read_bytes()
    exits = {}
    for symbol, pc, size in (('transmaskvline2_', RELEASE, 8), ('transmaskvline_', RESTORE, 7)):
        start = LEAVES[symbol][0] - 0x25600
        body, _ = bind(trans, symbol, start, loaded)
        exits[pc] = body[pc - start:]
        assert len(exits[pc]) == size and exits[pc] == original[pc:pc + size]
    for damaged, found in (
            (mutate_public_byte(blob, 'drawmasks_', 0x19f), True),
            rewrite_fixup(blob, lambda f: f.offset == 0x4f1, lambda f: replace(f, relative=False)),
            rewrite_fixup(blob, lambda f: not f.relative, lambda f: replace(f, displacement=4))):
        assert found
        try:
            changed, _ = bind(damaged)
        except ValueError as exc:
            assert 'context fixup records' in str(exc) or 'context digest' in str(exc)
        else:
            assert changed != raw
    runs = [(ENTRY, bytes(original[ENTRY:ENTRY + SIZE]))]
    for entry in (ENTRY, MOVED):
        code, _ = bind(blob, address=entry, data=loaded)
        runs.append((entry, code))
    cases = 0
    for sprites, walls in scenarios():
        wanted = expected(sprites, walls)
        for planar in (0, 1):
            stores = None
            for pc, code in runs:
                events, writes = run(code, pc, exits, sprites, walls, planar)
                assert events == wanted, (cases, hex(pc), events, wanted)
                if stores is None:
                    stores = writes
                assert stores == writes, (cases, hex(pc), 'DATA writes')
            cases += 1
    print(f'PASS: {cases} cases on original and two Watcom placements, 71 LE fields, '
          'seven modeled calls, ordered stores, VGA output and shared stack restore')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
