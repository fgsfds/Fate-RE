"""Exercise the complete textured map renderer with bounded engine callbacks."""
import argparse
from collections import Counter
from dataclasses import replace
from math import isqrt
from pathlib import Path
from struct import calcsize, pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_READ, UC_MODE_32
from unicorn import x86_const as reg

from check_automap_wall_alignment import root_index
from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY = 0x59d2c
SIZE = 5380
STACK, RETURN = 0x3f0000, 0x3fff00
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBP, reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI)
CALLS = dict(clippoly=2, setpalookupaddress=1, animateoffs=2, loadtile=2,
             sethlinesizes=1, fillpolygon=2, msethlineshift=1, tsethlineshift=1)
TARGETS = {FUNCTION_ADDRESSES[key + '_']: key for key in CALLS}
PALETTE, TEXELS = 0x360000, 0x380000


def cases():
    # Events are palette selection (P), animation (A), loading (L), clipping (C)
    # and drawing floors (F), opaque sprites (O) or translucent sprites (T).
    yield dict(active=0, events='')
    yield dict(visible=False, events='')
    yield dict(wall_y=3000, events='')
    yield dict(wall_y=2510, clipped=2, events='C')
    yield dict(wall_y=2510, events='CPF')
    yield dict(floor_flags=1, events='')
    yield dict(floor_size=(0, 16), events='P')
    yield dict(floor_size=(16, 0), events='P')
    yield dict(floor_tile=-1)
    yield dict(floor_tile=4096)
    yield dict(anim=True, cached=False, events='PALF')
    yield dict(palette_set=True, lock=205, events='F')
    yield dict(floor_flags=64, half_width=0, events='P')
    yield dict(floor_flags=64, half_width=8, slope=321)
    for shade in (-8, 0, 7, 60):
        for orientation in (0, 4, 8, 16, 32, 64, 124):
            yield dict(floor_flags=orientation, shade=shade, visibility=39, planar=True)
    yield dict(sprites=(0, 32 | 64 | 8))
    yield dict(sprites=(32,), reclassify=True)
    yield dict(sprites=(32,), sprite_y=3000)
    yield dict(sprites=(32,), sprite_y=2500, clipped=2, events='PFC')
    yield dict(sprites=(32,), sprite_y=2500, events='PFCO')
    yield dict(sprites=(32,), sprite_y=2500, replace_tile=-1, events='PFCO')
    yield dict(sprites=(32,), sprite_size=(0, 16))
    yield dict(sprites=(32,), sprite_size=(16, 0))
    yield dict(sprites=(32,), repeats=(0, 64))
    yield dict(sprites=(32,), repeats=(64, 0))
    yield dict(sprites=(32,), anim=True, cached=False, events='PALFALO')
    yield dict(sprites=(32,), sprite_size=(21, 16), events='PFO')
    yield dict(sprites=(32,), floor_flags=1, events='O')
    yield dict(sprites=(32, 34), heights=(100, -100), events='PFOT')
    yield dict(sprites=(32, 34, 32, 34), heights=(5, 80, 17, -8), events='PFTOOT')
    for shade in (-19, 8, 63):
        for flags in (32, 34, 36, 42, 46):
            yield dict(sprites=(flags,), shade=shade, ceiling=bool(flags & 4),
                       visibility=21, events='PFT' if flags & 2 else 'PFO')


def run(code, start, seen, *, active=1, visible=True, wall_y=0, half_width=128,
        floor_flags=0, floor_size=(16, 16), floor_tile=3, shade=3, slope=0,
        planar=False, anim=False, cached=True, lock=0, palette_set=False,
        sprites=(), sprite_y=0, sprite_size=(16, 16), repeats=(64, 64), heights=(),
        ceiling=False, visibility=0, clipped=4, reclassify=False, replace_tile=None, events='PF'):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))

    def at(name):
        return DS + DATA_OFFSETS['_' + name]

    def write(where, fmt, *values):
        cpu.mem_write(where, pack('<' + fmt, *values))

    def read(where, fmt='i', count=1):
        format_string = '<' + str(count) + fmt
        values = unpack(format_string, cpu.mem_read(where, calcsize(format_string)))
        return values[0] if count == 1 else values

    for name, value in dict(windowx1=0, windowy1=0, windowx2=319, windowy2=199,
                            xdim=320, ydim=200, xyaspect=65536, yxaspect=65536,
                            totalarea=17, beforedrawrooms=1, chainnumpages=int(planar),
                            globalhisibility=512, globalpalwritten=PALETTE if palette_set else 0).items():
        write(at(name), 'i', value)
    write(at('sintable') + 1536 * 2, 'h', -16384)
    write(at('sintable') + 512 * 2, 'h', 16384)
    write(at('numsectors'), 'h', active)
    write(at('numpalookups'), 'h', 32)
    write(at('pow2char'), '8B', *(1 << n for n in range(8)))
    write(at('pow2long'), '16i', *(1 << n for n in range(16)))
    write(at('gotsector'), 'II', 0xffffffff, 0x12345678)
    write(at('show2dsector'), 'B', int(visible))
    write(at('headspritesect'), 'h', 0 if sprites else -1)
    write(at('palookup'), 'ii', PALETTE, PALETTE + 0x2000)
    for value in ((2 * half_width)**2, 16777216 + slope**2):
        index, _ = root_index(value)
        write(at('sqrtable') + 2 * index, 'H', isqrt(index << 20))
    sector = at('sector')
    write(sector, 'hh', 0, 4)
    write(sector + 12, 'hh', int(ceiling), floor_flags)
    write(sector + 20, 'b', -3)
    write(sector + 24, 'hhb4B', floor_tile, slope, shade, 0, 7, 9, visibility)
    # The post-sector loop uses the next record for visibility even when
    # sprite lighting comes from the sprite's own sector.
    write(sector + 40 + 32, 'B', 7 if visibility else 0)
    walls = [(-half_width, -80), (half_width, -80), (half_width, 80), (-half_width, 80)]
    for i, (x, y) in enumerate(walls):
        write(at('wall') + i * 32, 'iih', x, y + wall_y, (i + 1) % 4)
    floor = floor_tile if 0 <= floor_tile < 4096 else 0
    for tile in (0, 1, 3, 4, 8, 9, 10, 11, 12):
        width, height = floor_size if tile < 8 else sprite_size
        write(at('tilesizx') + 2 * tile, 'h', width)
        write(at('tilesizy') + 2 * tile, 'h', height)
        write(at('walock') + tile, 'B', lock)
        write(at('waloff') + 4 * tile, 'i', TEXELS + tile * 512 if cached else 0)
        write(at('picanm') + 4 * tile, 'I', (64 if anim else 0) | (0xff0200 if tile >= 8 else 0))
        write(at('picsiz') + tile, 'B', 0x44)
    for i, flags in enumerate(sprites):
        sp = at('sprite') + i * 44
        write(sp, 'iiihhbB', i * 64, sprite_y, heights[i] if heights else i, flags, 8 + i, 2, 1)
        write(sp + 20, 'BBbbh', *repeats, 1, -1, 0)
        write(at('nextspritesect') + 2 * i, 'h', i + 1 if i + 1 < len(sprites) else -1)

    selected = [i for i, flags in enumerate(sprites) if flags & 48 == 32 and flags & 72 != 72]
    ordered = sorted(selected, key=lambda i: heights[i] if heights else i, reverse=True)
    log, ports, drawn, below = [], [], [], []
    # Make the historical look-behind deterministic. The sentinel points
    # at the first sprite and can only be read, never swapped into the list.
    if heights:
        for i in (1, 2):
            write(at('tsprite') - 44 * i + 30, 'h', 0)

    def fill():
        kind = read(at('globalpolytype'), 'B')
        tile = read(at('globalpicnum'), 'h')
        assert read(at('globalbufplc')) == TEXELS + tile * 512
        assert read(at('xb1'), 'i', 4) == (1, 2, 3, 0)
        if kind == 0:
            assert tile == floor + int(anim)
            points = [(x, y + wall_y) for x, y in walls]
            assert read(at('globalorientation')) == floor_flags
            assert read(at('globalxshift'), 'B') == read(at('globalyshift'), 'B') == 4 + bool(floor_flags & 8)
            intensity, fog = shade, visibility
            if reclassify:
                write(at('sprite') + 12, 'h', 0)
        else:
            i = ordered[len(drawn)]
            drawn.append(i)
            flags = sprites[i]
            assert tile == (0 if replace_tile is not None else 8 + i + int(anim))
            assert kind == (2 if flags & 2 else 1)
            intensity, fog = (-3 if ceiling else shade) + 2 + 6, 7 if visibility else 0
            width, height = sprite_size
            # Zero sprite angle. Tile offsets (+2,-1) and signed sprite
            # offsets (+1,-1) are applied before the repeat and axis flips.
            u, v = (-3 if flags & 4 else 3), (2 if flags & 8 else -2)
            x = i * 64 + ((height // 2 + v) * repeats[1] // 4)
            y = sprite_y - ((width // 2 + u) * repeats[0] // 4)
            dx, dy = height * repeats[1] // 4, width * repeats[0] // 4
            points = [(x, y), (x, y + dy), (x - dx, y + dy), (x - dx, y)]
            assert read(at('asm3')) == PALETTE + 0x2000 + (read(at('globalshade')) << 8)
        assert read(at('globalshade')) == min(max(intensity, 0), 31)
        assert read(at('globvis')) == (512 * (16 + fog)) >> 4
        assert read(at('rx1'), 'i', 4) == tuple((160 << 16) + (y << 12) for x, y in points)
        assert read(at('ry1'), 'i', 4) == tuple((100 << 16) - (x << 12) for x, y in points)

    def invoke(emu, pc, size, name):
        a, d, b, c = (emu.reg_read(r) for r in ARGS)
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret = read(sp)
        assert start <= ret < start + len(code)
        result = 0
        if name == 'clippoly':
            assert a == 4 and d & 15
            log.append('C')
            result = clipped
            if replace_tile is not None:
                write(at('sprite') + 14, 'h', replace_tile)
        elif name == 'setpalookupaddress':
            assert a == read(at('globalpalwritten')) == PALETTE
            log.append('P')
        elif name == 'animateoffs':
            assert anim and a in (floor, 8) and d == 0
            result = 1
            log.append('A')
        elif name == 'loadtile':
            assert not cached and a == read(at('globalpicnum'), 'h')
            write(at('waloff') + 4 * a, 'i', TEXELS + a * 512)
            log.append('L')
        elif name == 'sethlinesizes':
            assert (a, b, c) == (4, 4, TEXELS + (floor + int(anim)) * 512)
            log.append('floor')
        elif name in ('msethlineshift', 'tsethlineshift'):
            assert (a, b) == (4 + (sprite_size[0] != 16), 4)
            log.append('opaque' if name == 'msethlineshift' else 'translucent')
        else:
            assert name == 'fillpolygon' and a == 4
            fill()
            kind = read(at('globalpolytype'), 'B')
            assert log.pop() == ('floor', 'opaque', 'translucent')[kind]
            log.append('FOT'[kind])
        emu.reg_write(reg.UC_X86_REG_EAX, result)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    write(STACK, 'I', RETURN)
    for r, value in zip(ARGS, (0, 0, 1024, 0x1bad0000)):
        cpu.reg_write(r, value)
    for i, r in enumerate(SAVED):
        cpu.reg_write(r, 0xabcd0000 + i)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for pc, name in TARGETS.items():
        cpu.hook_add(UC_HOOK_CODE, invoke, name, pc, pc)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, pc, size, _: seen.add(pc - start),
                 None, start, start + len(code) - 1)
    cpu.hook_add(UC_HOOK_INSN, lambda emu, port, width, value, _: ports.append((port, width, value)),
                 None, 1, 0, reg.UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_MEM_READ, lambda emu, op, pc, size, val, _: below.append(pc),
                 None, at('tsprite') - 88, at('tsprite') - 1)
    cpu.emu_start(start, RETURN, count=12000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == RETURN
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == 0xabcd0000 + i for i, r in enumerate(SAVED))
    assert ports == ([(0x3c4, 1, 2)] if planar else [])
    assert ''.join(log) == events, (log, events)
    assert read(at('totalarea')) == 17 + 320 * 200 and read(at('beforedrawrooms')) == 0
    reached = visible and wall_y < 3000 and (wall_y == 0 or clipped >= 3)
    assert read(at('gotsector')) == (int(reached) if active else -1)
    assert read(at('gotsector') + 4) == 0x12345678
    if active and reached and not (floor_flags & 1):
        assert read(at('gotpic') + floor // 8, 'B') & (1 << (floor % 8))
        assert read(at('walock') + floor, 'B') == (199 if lock < 200 else lock)
    owners = [read(at('tsprite') + 44 * i + 30, 'h') for i in range(len(selected))]
    assert owners == ordered[::-1]
    if len(sprites) == 2 and heights:
        assert at('tsprite') - 44 + 30 in below and read(at('tsprite') - 44 + 30, 'h') == 0


def exercise_small_root(start, code, ins):
    """Reach the small root path independently of the slope calculation."""
    # The second expansion receives 2**24 + a squared signed short. Its
    # exponent is always large. Give just this helper the value 64 instead.
    first, second = [i - 1 for i, (_, _, op, _) in enumerate(ins) if op == 'fild']
    length = next(i for i, (_, _, op, args) in enumerate(ins[second:], 1)
                  if op == 'shr' and args == 'ebx, 0xa')
    begin, end = ins[second][0], ins[second + length][0]
    offset = ins[first][0]
    assert code[begin:end] == code[offset:offset + end - begin]
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))
    cpu.mem_write(DS + DATA_OFFSETS['_sqrtable'] + 64 * 2, pack('<H', 8 << 10))
    cpu.reg_write(reg.UC_X86_REG_EAX, 64)
    seen = set()
    cpu.hook_add(UC_HOOK_CODE, lambda emu, pc, size, _: seen.add(pc - start))
    cpu.emu_start(start + begin, start + end, count=length)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == start + end
    assert cpu.reg_read(reg.UC_X86_REG_EBX) == 8
    return seen


def exercise(start, code):
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    assert sum(n for _, n, _, _ in ins) == len(code)
    seen = set()
    for i, case in enumerate(cases(), 1):
        try:
            run(code, start, seen, **case)
        except Exception as exc:
            raise AssertionError(f'Map renderer case {i} {case}') from exc
    helper = exercise_small_root(start, code, ins)
    missing = [hex(off) for off, _, _, _ in ins if off not in seen and off not in helper]
    assert not missing, missing
    print(f'PASS: drawmapview at {start:#x}, {i} cases, {len(seen)} instructions, '
          f'{len(helper - seen)} additional instructions in the isolated root test')
    assert (seen | helper) == {off for off, _, _, _ in ins}
    return seen | helper | {len(code)}


def check_generated(module, blob):
    for start in (ENTRY, 0x330000):
        code, data, pointers, calls = module.bind(blob, base=start, loaded=True)
        assert len(data) == 289 and not pointers
        assert Counter(TARGETS[pc] for pc in calls.values()) == CALLS
        exercise(start, code)


def check_bundled(executable, build):
    import map_view_layout as layout
    from build_watcom100a import drawmapview
    from restoration_build import Unit
    from verify_c_leaf import bind_leaf_details, read_le_fixups, verify_leaf_relocations
    module = drawmapview()
    assert module.raw == ENTRY + 0x25600 and module.instructions == SIZE
    assert (layout.ENTRY, layout.LENGTH) == (ENTRY, SIZE)
    target = executable[module.raw:module.end]
    loaded = image(executable)[ENTRY:ENTRY + SIZE]
    cuts = exercise(ENTRY, loaded)
    pointers = read_le_fixups(executable)['pointers']
    fields, count, occupied = 0, 0, set()
    for unit, (public, size, _) in layout.PUBLICS.items():
        blob = (build / (unit + '.obj')).read_bytes()
        context = replace(module, unit=Unit(module.unit.source, unit), symbol=public, instructions=size)
        # Some uncut passes extend into clippoly at the original address.
        # Run them away from all callbacks, with relocated globals and calls.
        trials = []
        for base in (0x330000, 0x340000):
            code, data, local, calls = context.bind(blob, base=base, loaded=True)
            assert len(data) == (292 if unit == 'mapowner' else 289) and not local
            assert Counter(TARGETS[pc] for pc in calls.values()) == CALLS
            trials.append((code, exercise(base, code), calls))
        for symbol, owner, lo, offset, n in layout.placements():
            if unit != owner:
                continue
            address = ENTRY + lo
            part, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address,
                                           functions=FUNCTION_ADDRESSES)
            assert {lo, lo + n} <= cuts and part == target[lo:lo + n], symbol
            for code, edges, calls in trials:
                assert {offset, offset + n} <= edges, symbol
                if offset + 1 in calls:
                    assert n == 5 and code[offset] == loaded[lo] == 0xe8
                    displacement, = unpack('<i', loaded[lo + 1:lo + n])
                    assert address + n + displacement == calls[offset + 1], symbol
                else:
                    assert code[offset:offset + n] == loaded[lo:lo + n], symbol
            verify_leaf_relocations(part, refs, pointers, address)
            assert occupied.isdisjoint(range(lo, lo + n))
            occupied.update(range(lo, lo + n))
            fields += len(refs)
            count += 1
    assert (count, len(occupied), fields) == (151, 1035, 25)
    print(f'PASS: {count} placements, {len(occupied)} new instruction bytes, {fields} LE fields')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check_bundled(args.executable.read_bytes(), args.build)
