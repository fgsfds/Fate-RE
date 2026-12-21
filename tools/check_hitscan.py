"""Verify a complete Build ray trace at its link address and after rebinding."""
import argparse
from dataclasses import replace
import json
from collections import Counter
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS, image
from hitscan_layout import ENTRY, LENGTH
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

STACK, OUTPUT, RETURN = 0x3f0000, 0x3e0000, 0x3fff00
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBP, reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI)
INSIDE, INTERSECT, HEIGHTS = (FUNCTION_ADDRESSES[name + '_'] for name in
                              ('inside', 'rintersect', 'getzsofslope'))
FAR, UNSET = 0x1fffffff, 0x12345678
NO_HIT = (-1, 0x5678, 0x5678, FAR, FAR, UNSET)


def cases():
    """Start at the origin unless specified. Sector and sprite numbers start at zero."""
    yield dict(sector=-1, expected=(-1, 0x5678, 0x5678, UNSET, UNSET, UNSET))
    yield dict()
    for sign in (-1, 1):
        for dx, dy in ((16, 0), (-8, 0), (0, 8), (0, -12), (-7, -5)):
            hit = (0, -1, -1, dx, dy, sign * 16)
            yield dict(ray=(dx, dy, sign * 16), expected=hit, calls=(INSIDE,))
        yield dict(ray=(16, 0, sign * 16), inside=False, calls=(INSIDE,))
        yield dict(ray=(16, 0, sign * 8))
        yield dict(ray=(16, 0, sign * 16), slopes=(0 if sign < 0 else None,
                                                0 if sign > 0 else None),
                   calls=(INSIDE,), expected=(0, -1, -1, 16, 0, sign * 16))
        # For a horizontal reference edge and this slope, t = 1. Test
        # both direct and scaled square-root lookups and signed heights.
        slope = (256, None) if sign < 0 else (None, -256)
        for edge in (8, 64):
            yield dict(ray=(16, 8, sign * 8), slopes=slope, edge=edge,
                       calls=(INSIDE,), expected=(0, -1, -1, 16, 8, sign * 8))
        yield dict(ray=(16, -8, sign * 8), slopes=slope)
        yield dict(ray=(16, 0, sign * 4), slopes=slope)
        yield dict(ray=(16, 0, 0), slopes=slope)
    # Squaring the long edge overflows into the signed high bit. A zero
    # slope leaves each denominator zero after the magnitude lookup.
    yield dict(slopes=(0, 0), edge=50000)
    yield dict(slopes=(None, 0), planes=(-160, -8), ray=(-8, -4, -8),
               expected=(0, -1, -1, -8, -4, -8), calls=(INSIDE,))
    yield dict(origin_z=-0x7ffffff8, ray=(0, 0, 1))
    # A wall entry is (x, next sector, flags). The second sector may
    # lead back to the first, which must not be appended to the queue.
    wall_hit = (0, 0, -1, 12, 0, 0)
    yield dict(walls=(((12, -1, 0),),), expected=wall_hit, calls=(INTERSECT,))
    yield dict(walls=(((12, -1, 0),),), intersect=False, calls=(INTERSECT,))
    yield dict(walls=(((12, -1, 0),),), reverse=True)
    yield dict(walls=(((12, 1, 64),),), expected=wall_hit, calls=(INTERSECT,))
    for heights in ((0, 24), (-24, 0)):
        yield dict(walls=(((12, 1, 0),),), heights=heights,
                   expected=wall_hit, calls=(INTERSECT, HEIGHTS))
    yield dict(walls=(((12, 1, 0), (12, 1, 0)), ((20, 0, 0), (24, -1, 0))),
               queue=(0, 1), expected=(1, 5, -1, 24, 0, 0),
               calls=(INTERSECT, HEIGHTS) * 3 + (INTERSECT,))
    yield dict(walls=(((12, -1, 0), (18, -1, 0)),), expected=wall_hit,
               calls=(INTERSECT, INTERSECT))
    # Each sprite has (x, y, z, flags, angle). Use a 32x32 tile with
    # four repeats on each axis. Bit 8 enables ray tracing.
    yield dict(sprites=((12, 0, 64, 0, 0), (14, 0, 64, 304, 0)))
    face = (12, 0, 64, 256, 0)
    sprite_hit = (0, -1, 0, 12, 0, 0)
    yield dict(sprites=(face,), expected=sprite_hit)
    yield dict(sprites=(face, (25, 0, 64, 256, 0)), expected=sprite_hit)
    yield dict(sprites=((-8, 0, 64, 256, 0), (12, 24, 64, 256, 0),
                        (12, 0, -1, 256, 0), (12, 0, 520, 256, 0)))
    yield dict(sprites=((12, -1, 0, 384, 0),), animation=0xff0000, expected=sprite_hit)
    yield dict(sprites=(face,), walls=(((8, -1, 0),),),
               expected=(0, 0, -1, 8, 0, 0), calls=(INTERSECT,))
    wall = (12, 0, 64, 272, 0)
    yield dict(sprites=(wall,), expected=sprite_hit, calls=(INTERSECT,))
    yield dict(sprites=(wall,), intersect=False, calls=(INTERSECT,))
    yield dict(sprites=((12, 0, 0, 272 + 128 + 4, 0),), animation=0x010200,
               expected=sprite_hit, calls=(INTERSECT,))
    yield dict(sprites=((12, 0, 64, 272 + 64, 0),))
    yield dict(sprites=((12, 0, 64, 272 + 64, 1024),),
               expected=sprite_hit, calls=(INTERSECT,))
    yield dict(sprites=(wall,), walls=(((8, -1, 0),),),
               expected=(0, 0, -1, 8, 0, 0), calls=(INTERSECT, INTERSECT))
    for z in (0, 512):
        yield dict(sprites=((12, 0, z, 272, 0),), calls=(INTERSECT,))
    floor = (8, 0, 8, 288, 0)
    yield dict(sprites=(floor,), ray=(16, 0, 0))
    yield dict(sprites=(floor,), ray=(16, 0, -16), inside=False, calls=(INSIDE,))
    yield dict(sprites=(floor,), ray=(16, 0, 16), walls=(((4, -1, 0),),),
               expected=(0, 0, -1, 4, 0, 4), calls=(INSIDE, INTERSECT))
    # Keep the nearer ceiling hit while comparing negative coordinates
    # against a wall and each of the three sprite orientations.
    for sign in (-1, 1):
        yield dict(ray=(-16, -8, 16 * sign), walls=(((-8, 1, 0),),), reverse=True,
                   queue=(0, 1), expected=(0, -1, -1, -16, -8, 16 * sign),
                   calls=(INSIDE, INTERSECT, HEIGHTS))
    yield dict(ray=(-16, -8, -16), walls=(((-24, -1, 0),),), reverse=True,
               sprites=((-24, -12, 64, 256, 0), (-24, -12, 64, 272, 0),
                        (-24, -12, -24, 288, 0)),
               expected=(0, -1, -1, -16, -8, -16), calls=(INSIDE, INTERSECT, INTERSECT))
    for delta in (8, -8):
        yield dict(sprites=((8 + delta, -delta, 8, 288, 256),), ray=(16, 0, 16),
                   expected=(0, -1, 0, 8, 0, 8), calls=(INSIDE,))
    for angle in (0, 256, 512, 768, 1024, 1536):
        for flags in (0, 4, 8, 12, 64, 72):
            expected = NO_HIT if flags == 72 else (0, -1, 0, 8, 0, 8)
            yield dict(sprites=((8, 0, 8, 288 + flags, angle),), ray=(16, 0, 16),
                       inside=False, calls=(INSIDE,), expected=expected)
        for x, y in ((60, 0), (-32, -50), (8, 48), (8, -40)):
            yield dict(sprites=((x, y, 8, 288, angle),), ray=(16, 0, 16),
                       inside=False, calls=(INSIDE,))


def run(code, start, seen, *, local_shift=0, ray_entry=INTERSECT, ray_code=None,
        ray=(16, 0, 0), sector=0, slopes=(None, None),
        edge=8, origin_z=0, planes=(-16, 16), walls=(), sprites=(), animation=0,
        reverse=False, inside=True,
        intersect=True, heights=(-24, 24), expected=NO_HIT, calls=(), queue=(0,)):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))
    if ray_code is not None:
        cpu.mem_write(ray_entry, ray_code)

    def at(name):
        return DS + DATA_OFFSETS['_' + name]

    def write(where, fmt, *values):
        cpu.mem_write(where, pack('<' + fmt, *values))

    destinations = tuple(OUTPUT + 4 * i for i in range(6))
    write(OUTPUT, '6I', *([UNSET] * 6))
    write(STACK, 'I3i6I', RETURN, *ray, *destinations)
    write(at('clipsectorlist'), '4h', -1, -1, -1, -1)
    for index in (0, 1):
        here = at('sector') + index * 40
        group = walls[index] if index < len(walls) else ()
        first = 4 * index
        write(here, 'hhii', first, len(group), *planes)
        write(at('headspritesect') + index * 2, 'h', 0 if index == 0 and sprites else -1)
        for j, (x, neighbor, flags) in enumerate(group):
            lo, hi = (16, -16) if reverse else (-16, 16)
            write(at('wall') + (first + j) * 32, 'iihhhh', x, lo, first + j + 2, -1, neighbor, flags)
            write(at('wall') + (first + j + 2) * 32, 'ii', x, hi)
    for index, slope in enumerate(slopes):
        if slope is not None:
            write(at('sector') + 12 + 2 * index, 'h', 2)
            write(at('sector') + 18 + 8 * index, 'h', slope)
            write(at('wall'), 'iih', 0, 0, 1)
            write(at('wall') + 32, 'ii', edge, 0)
            square = abs(unpack('<i', pack('<I', edge * edge))[0])
            shift = max(0, (square.bit_length() - 10) & ~1)
            word = 32768 if edge == 50000 else edge << (10 - shift // 2)
            write(at('sqrtable') + 2 * (square >> shift), 'H', word)

    write(at('tilesizx') + 2, 'h', 32)
    write(at('tilesizy') + 2, 'h', 32)
    write(at('picanm') + 4, 'i', animation)
    for i, sine in enumerate((0, 11585, 16384, 11585, 0, -11585, -16384, -11585)):
        write(at('sintable') + 512 * i, 'h', sine)
    for i, (x, y, z, flags, angle) in enumerate(sprites):
        address = at('sprite') + 44 * i
        write(address, 'iiihh', x, y, z, flags, 1)
        write(address + 20, 'BB', 4, 4)
        write(address + 28, 'h', angle)
        write(at('nextspritesect') + 2 * i, 'h', i + 1 if i + 1 < len(sprites) else -1)

    actual_calls = []

    ax_hit = ay_hit = None

    def step(emu, pc, size, _):
        nonlocal ax_hit, ay_hit
        if start <= pc < start + len(code):
            seen.add(pc - start)
            return
        if ray_code is not None and ray_entry < pc < ray_entry + len(ray_code):
            return
        actual_calls.append(pc)
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, = unpack('<I', emu.mem_read(sp, 4))
        a, d, b, c = (emu.reg_read(r) for r in ARGS)
        if pc == INSIDE:
            assert b in (0, 1)
            result, cleanup = int(inside), 0
        elif pc == ray_entry:
            c = unpack('<i', pack('<I', c))[0]
            assert (a, d, b, c) == (0, 0, 0, ray[0])
            vy, vz, ax, ay, bx, by, xp, yp, zp = unpack('<6i3I', emu.mem_read(sp + 4, 36))
            assert (vy, vz) == ray[1:] and ax == bx
            assert min(ay, by) <= ax * vy // c < max(ay, by)
            assert (xp, yp, zp) == tuple(STACK - 0x8c + local_shift + off for off in (0x30, 0x2c, 0x28))
            if intersect:
                ax_hit, ay_hit = ax, ax * vy // c
                if ray_code is not None:
                    return  # Continue into rintersect and its shared return.
                for address, value in zip((xp, yp, zp), (ax_hit, ay_hit, ax * vz // c)):
                    write(address, 'i', value)
            result, cleanup = int(intersect), 36
        elif pc == HEIGHTS:
            fp, = unpack('<I', emu.mem_read(sp + 4, 4))
            assert a in (0, 1) and (d, b) == (ax_hit & 0xffffffff, ay_hit & 0xffffffff)
            assert (c, fp) == (STACK - 0x68 + local_shift, STACK - 0x6c + local_shift)
            write(c, 'i', heights[0])
            write(fp, 'i', heights[1])
            result, cleanup = 0, 4
        else:
            raise AssertionError(f'Unexpected transfer to {pc:#x}')
        emu.reg_write(reg.UC_X86_REG_EAX, result)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4 + cleanup)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    cpu.reg_write(reg.UC_X86_REG_EBX, origin_z & 0xffffffff)
    cpu.reg_write(reg.UC_X86_REG_ECX, 0x13570000 | (sector & 0xffff))
    for i, r in enumerate(SAVED):
        cpu.reg_write(r, UNSET + i)
    cpu.emu_start(start, RETURN, count=6000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == RETURN
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 40
    assert cpu.reg_read(reg.UC_X86_REG_EAX) == (0xffffffff if sector < 0 else 0)
    assert all(cpu.reg_read(r) == UNSET + i for i, r in enumerate(SAVED))
    expected_calls = tuple(ray_entry if pc == INTERSECT else pc for pc in calls)
    assert tuple(actual_calls) == expected_calls, (actual_calls, expected_calls)
    values = unpack('<hxxhxxhxxiii', cpu.mem_read(OUTPUT, 24))
    assert values == expected, (values, expected)
    assert all(cpu.mem_read(OUTPUT + 4*i + 2, 2) == b'\x34\x12' for i in range(3))
    entries = unpack('<4h', cpu.mem_read(at('clipsectorlist'), 8))
    queued = () if sector < 0 else queue
    assert entries == queued + (-1,) * (4 - len(queued)), entries


def exercise(start, code, local_shift=0, ray_entry=INTERSECT):
    seen = set()
    for i, scenario in enumerate(cases(), 1):
        try:
            run(code, start, seen, local_shift=local_shift, ray_entry=ray_entry, **scenario)
        except Exception as exc:
            raise AssertionError((i, scenario, exc)) from exc
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    missing = [hex(pc) for pc, _, _, _ in instructions if pc not in seen]
    assert not missing, missing
    print(f'PASS: hitscan at {start:#x}, {i} cases, {len(seen)} of {len(instructions)} instructions')


def exercise_linked_ray(start, group):
    ray_offset = INTERSECT - ENTRY
    count = 0
    for scenario in cases():
        # The stubbed failure case deliberately rejects a valid hit.
        if INTERSECT not in scenario.get('calls', ()) or not scenario.get('intersect', True):
            continue
        run(group[:LENGTH], start, set(), ray_entry=start + ray_offset,
            ray_code=group[ray_offset:], **scenario)
        count += 1
    assert count > 0
    print(f'PASS: {count} hitscan cases calling the real ray helper at {start + ray_offset:#x}')


def check_generated(module, blob, *, base=None):
    for start in (module.raw - 0x25600 if base is None else base, 0x330000):
        code, data, pointers, calls = module.bind(blob, base=start, loaded=True)
        assert not pointers
        if module.following:
            from check_intersections import exercise as intersections
            from check_neartag import exercise as tags
            ray = start + INTERSECT - ENTRY
            line = start + FUNCTION_ADDRESSES['lintersect_'] - ENTRY
            assert len(data) == 58 and sum(pos < LENGTH for pos in data) == 35
            assert Counter(calls.values()) == {INSIDE: 2, ray: 2, HEIGHTS: 1, line: 1}
            exercise(start, code[:LENGTH], ray_entry=ray)
            intersections(start, code)
            exercise_linked_ray(start, code)
            tags(start, code)
        else:
            assert len(data) == 35
            assert Counter(calls.values()) == {INSIDE: 2, INTERSECT: 2, HEIGHTS: 1}
            # The plain 10.5 pass places five address-taken locals one slot higher.
            exercise(start, code, local_shift=4 if module.name == 'hittrace.obj' else 0)


def boundaries(code):
    offsets = {pc + n for pc, n, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0)}
    assert len(code) in offsets
    return {0} | offsets


def check(executable, build):
    import hitscan_layout as layout
    from build_watcom100a import hitscan
    from restoration_build import Unit
    from verify_c_leaf import bind_leaf_details, read_le_fixups, verify_leaf_relocations
    module = hitscan()
    base = layout.ENTRY
    assert module.raw == base + 0x25600 and module.instructions == layout.GROUP_SIZE
    original = image(executable)[base:base + layout.LENGTH]
    inventory = json.loads((build / 'c.json').read_bytes())
    loaded = layout.rebuild(executable, build, inventory)
    assert loaded == original
    exercise(base, loaded)
    exercise_linked_ray(base, image(executable)[base:base + module.instructions])
    target = executable[module.raw:module.raw + layout.LENGTH]
    cuts = boundaries(target)
    pointers = read_le_fixups(executable)['pointers']
    fields, occupied = 0, set()
    for unit, (public, size, _) in layout.PUBLICS.items():
        blob = (build / (unit + '.obj')).read_bytes()
        context = module
        if unit != layout.OWNER:
            context = replace(module, unit=Unit(module.unit.source, unit), symbol=public,
                              instructions=size, following=(), calls=module.calls + ('rintersect_',))
        check_generated(context, blob, base=base)
        source = context.bind(blob, base=base)[0][:size]
        edges = boundaries(source)
        for symbol, owner, lo, offset, n in layout.placements():
            if unit != owner:
                continue
            address = base + lo
            part, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address,
                                           functions=FUNCTION_ADDRESSES)
            assert {lo, lo+n} <= cuts and {offset, offset+n} <= edges, symbol
            assert part == target[lo:lo+n] == source[offset:offset+n], symbol
            verify_leaf_relocations(part, refs, pointers, address)
            fields += len(refs)
            assert occupied.isdisjoint(range(lo, lo+n))
            occupied.update(range(lo, lo+n))
    assert (len(occupied), fields) == (1091, 6)
    print(f'PASS: {len(occupied)} new instruction bytes, {fields} LE fields')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
