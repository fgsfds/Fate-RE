"""Check waypoint selection with mathematical, visibility and movement stubs.

The root stub models isqrt(abs(signed32(input))). Historical lookup rounding
and real geometry/movement are covered by their own contracts.
"""
import argparse
from dataclasses import replace
from math import isqrt
from pathlib import Path
from struct import pack, unpack
from differential import Machine, Contract, Region, first_difference
from le_fixups import read_le_fixups, pointer_range

ENTRY, SIZE, DS, DATA_SIZE = 0x19c7d, 834, 0x80000, 0x360000
STACK, STOP = 0x3f0000, 0x3fff00
A = {
'integer_square_root':0x4ca38,'absolute_int':0x6032c,'cansee':0x50d33,
'report_error':0x26a03,'move_sprite_toward_target':0x197f8,
'sprite_x':0x2040a0,'sprite_y':0x2040a4,'sprite_sector':0x2040b8,
'sector_floor_z':0x27c3a8,'sector_ceiling_z':0x27c3a4,
}
CONTRACT = Contract(ENTRY, STOP, STACK, 40, instruction_limit=150000)
POINTS, SECTORS, HOPS, CACHE = [DS + value for value in (0x300000, 0x301000, 0x310000, 0x320000)]
INITIAL = bytes(range(256)) * (DATA_SIZE // 256)
CLOBBERS = dict(ebx=0xb1c2d3e4, ecx=0xc1d2e3f4, edx=0xd1e2f3a4)
s32 = lambda value: (value & 0xffffffff) - (0x100000000 if value & 0x80000000 else 0)
s16 = lambda value: (value & 0xffff) - (0x10000 if value & 0x8000 else 0)

def cases():
    result = []
    def add(name, **updates):
        case = dict(name=name, sprite=7, origin=[100, -200], sprite_sector=3,
                    destination=[1700, 900], destination_sector=9, supplied=-1,
                    points=[[500, -200], [1500, 800], [2100, 1000]],
                    point_sectors=[4, 5, 6], cache=[-1, 0x13572468],
                    floor=0, ceiling=0, flag=0, visible=[], width=3, high_bits=False)
        case.update(updates)
        result.append(case)
    for distance in (0, 127, 128, 129, 2399, 2400, 2401, 2500):
        add(f'cache_distance_{distance}', cache=[100 + distance, -200], flag=255)
    for dx, dy in ((-128, 0), (0, -127), (0, 2400), (-2401, 0), (77, 103), (46341, 46341)):
        add(f'cache_vector_{dx}_{dy}', cache=[100 + dx, -200 + dy], flag=0)
    for floor, ceiling in ((0, 0), (37, 0), (0, -91), (37, -91)):
        for flag in (0, 255):
            add(f'direct_floor{floor}_ceiling{ceiling}_flag{flag}', floor=floor,
                ceiling=ceiling, visible=[1, 1], flag=flag)
    # Forced route selection exercises both trace outcomes, short returns,
    # row/column indexing, selected visibility, and the nearest-sprite fallback.
    for supplied in (-1, 0, 1, 2):
        for selected_visible in (0, 1):
            add(f'route_supplied{supplied}_visible{selected_visible}', supplied=supplied,
                floor=13, ceiling=-29, visible=([0, 1] if supplied == -1 else []) + [selected_visible],
                flag=255 if selected_visible else 0)
    for dx, dy in ((0, 0), (2500, 0), (5000, 0), (10000, 0), (19999, 0), (-10000, 10000)):
        add(f'repeated_radius_{dx}_{dy}', origin=[-300, 400],
            destination=[dx + 700, dy + 800], points=[[700, 800]],
            point_sectors=[17], width=1, floor=1, visible=[0, 1])
    add('nearest_ties_first_wins', origin=[0, 0], destination=[4000, 0],
        points=[[-500, 0], [500, 0], [3500, 0], [4500, 0]],
        point_sectors=[3, 4, 5, 6], width=4, floor=1, visible=[0, 1])
    add('waypoint_sentinel_at_50', supplied=49, points=[[200 + i * 30, -200] for i in range(50)],
        point_sectors=list(range(50)), width=50, visible=[1], flag=255)
    add('high_short_registers_and_stack', sprite=4095, sprite_sector=1023,
        destination_sector=0, supplied=2, floor=-500, ceiling=700,
        point_sectors=[0, 1023, 1], visible=[0x76540001], high_bits=True, flag=255)
    add('negative_sprite_and_sector_short', sprite=-1, sprite_sector=-1,
        destination_sector=1023, supplied=1, point_sectors=[-1, 1023, 0],
        floor=23, visible=[0], high_bits=True)
    add('direct_short_return_one', floor=12, ceiling=34, visible=[0x56780001, 0x9abc0001])
    add('direct_short_return_two_routes', floor=12, ceiling=34, visible=[2, 1, 1])
    add('destination_waypoint_index_zero', supplied=0, origin=[800, 800], visible=[1])
    add('nonzero_negative_cached_coordinates', origin=[-2000, -3000], cache=[-2200, -3200], flag=255)
    return result


def expected_behavior(case):
    """Independent geometric expectations and public helper arguments."""
    origin, destination = case['origin'], case['destination']
    srcsec, dstsec = case['sprite_sector'], case['destination_sector']
    visibility, traces = iter(case['visible']), []
    def trace(target, sector, offset, kind):
        # Every test provides each visibility outcome explicitly. Unexpected calls
        # cannot silently receive an accommodating default success.
        answer = next(visibility)
        zbase = lambda sec: (100000 + sec * 137 if kind == 'floor' else -50000 - sec * 83)
        traces.append(tuple(v & 0xffffffff for v in
                            (*origin, zbase(srcsec) + offset, srcsec,
                             *target, zbase(sector) + offset, sector)))
        return s16(answer) == 1
    target = list(destination)
    cache = list(case['cache'])
    if cache[0] != -1:
        target = list(cache)
    else:
        direct = False
        if case['supplied'] == -1:
            ceiling = trace(destination, dstsec, case['ceiling'], 'ceiling') if case['ceiling'] else True
            floor = trace(destination, dstsec, case['floor'], 'floor') if case['floor'] else True
            direct = ceiling and floor
        if direct:
            return target, cache, traces
        points = case['points']
        def nearest(position):
            for radius in (2500, 5000, 10000, 20000):
                eligible = [(isqrt(abs(s32(((position[0]-p[0])**2 + (position[1]-p[1])**2) & 0xffffffff))), i)
                            for i, p in enumerate(points)
                            if abs(position[0]-p[0]) < radius and abs(position[1]-p[1]) < radius]
                if eligible:
                    return min(eligible)[1]
            raise AssertionError('test accidentally requests an unbounded error path')
        dest_index = nearest(destination) if case['supplied'] == -1 else case['supplied']
        source_index = nearest(origin)
        selected = (source_index + dest_index + 1) % len(points)
        # Selected-waypoint visibility always traces the floor, even offset zero.
        visible = trace(points[selected], case['point_sectors'][selected], case['floor'], 'floor')
        target = list(points[selected if visible else source_index])
    distance = isqrt(abs(s32(((origin[0]-target[0])**2 + (origin[1]-target[1])**2) & 0xffffffff)))
    if 128 <= distance <= 2400:
        cache = list(target)
    else:
        cache[0] = -1  # The original deliberately preserves the old cached Y.
    return target, cache, traces


def exercise(body, case, entry=ENTRY):
    m = Machine(replace(CONTRACT, entry=entry), body, [Region('DS', DS, DATA_SIZE)])
    m.write(DS, INITIAL)
    def put(address, fmt, value):
        m.write(address, pack('<' + fmt, value & ((1 << (8 * {'B':1, 'H':2, 'I':4}[fmt])) - 1)))
    for name, value in zip(('sprite_x', 'sprite_y', 'sprite_sector'), (*case['origin'], case['sprite_sector'])):
        put(DS + A[name] + case['sprite'] * 44, 'H' if name == 'sprite_sector' else 'I', value)
    for sector in set([case['sprite_sector'], case['destination_sector'], *case['point_sectors']]):
        put(DS + A['sector_floor_z'] + sector * 40, 'I', 100000 + sector * 137)
        put(DS + A['sector_ceiling_z'] + sector * 40, 'I', -50000 - sector * 83)
    for i, point in enumerate([*case['points'], [-1, 0x76543210]]):
        for j, value in enumerate(point):
            put(POINTS + i * 8 + j * 4, 'I', value)
    for i, sector in enumerate(case['point_sectors']):
        put(SECTORS + i * 2, 'H', sector)
    count, width = len(case['points']), case['width']
    m.write(HOPS, bytes((row + col + 1) % count + 1 for row in range(count) for col in range(width)))
    for i, value in enumerate(case['cache']):
        put(CACHE + i * 4, 'I', value)
    answers = iter(case['visible'])
    def absolute(machine):
        value = machine.register('eax')
        result = abs(s32(value)) & 0xffffffff
        machine.record('absolute_int', value, result)
        return {'eax': result}
    def root(machine):
        value = machine.register('eax')
        result = isqrt(abs(s32(value)))
        machine.record('integer_square_root', value, result)
        return {'eax': result}
    def marker(machine):
        put(DS + 0x350000 + 4 * len(machine.calls), 'I', 0x12340000 + len(machine.calls))
    def cansee(machine):
        args = tuple(machine.register(reg) for reg in ('eax', 'edx', 'ebx', 'ecx'))
        args += unpack('<4I', machine.read(machine.register('esp') + 4, 16))
        try:
            result = next(answers)
        except StopIteration as error:
            raise AssertionError('unexpected extra visibility call') from error
        machine.record('cansee', args, result & 0xffffffff)
        marker(machine)
        return dict(CLOBBERS, eax=result)
    def move(machine):
        args = tuple(machine.register(reg) for reg in ('eax', 'edx', 'ebx', 'ecx'))
        machine.record('move_sprite_toward_target', args)
        marker(machine)
        return dict(CLOBBERS, eax=0xa1b2c3d4)
    def error(machine):
        raise AssertionError(f"unexpected report_error({machine.register('eax'):#x})")
    m.stub(A['absolute_int'], absolute)
    m.stub(A['integer_square_root'], root)
    m.add_code(A['cansee'], b'\xc2\x10\x00')
    m.stubs[A['cansee']] = cansee
    m.stub(A['move_sprite_toward_target'], move)
    m.stub(A['report_error'], error)
    shortarg = lambda value: (value & 0xffff) | (0x5a5a0000 if case['high_bits'] else 0)
    registers = dict(eax=shortarg(case['sprite']), edx=case['destination'][0],
        ebx=case['destination'][1], ecx=shortarg(case['destination_sector']),
        esi=0x11223344, edi=0x55667788, ebp=0x99aabbcc, eflags=0x202)
    stack = [shortarg(case['supplied']), POINTS, SECTORS, HOPS, shortarg(width),
             case['floor'], case['ceiling'], 0xa5b6c700 | case['flag'], CACHE]
    return m.run(registers, stack)


def check_oracle(case, observation):
    target, cache, traces = expected_behavior(case)
    external = [call for call in observation.calls if call[0] in ('cansee', 'move_sprite_toward_target')]
    actual_traces = [call[1] for call in external if call[0] == 'cansee']
    assert actual_traces == traces, f"{case['name']}: visibility arguments {actual_traces} != {traces}"
    moves = [call[1] for call in external if call[0] == 'move_sprite_toward_target']
    expected_move = tuple(v & 0xffffffff for v in (case['sprite'], *target, case['flag']))
    assert moves == [expected_move], f"{case['name']}: move {moves} != {expected_move}"
    offset = CACHE - DS
    actual_cache = unpack('<2i', observation.memory['DS'][offset:offset + 8])
    assert actual_cache == tuple(cache), f"{case['name']}: cache {actual_cache} != {cache}"



def linked_body(executable):
    body = bytearray(executable[ENTRY + 0x25600:ENTRY + 0x25600 + SIZE])
    assert len(body) == SIZE
    for site, target in pointer_range(read_le_fixups(executable)['pointers'], ENTRY, SIZE).items():
        body[site:site+4] = pack('<I', target)
    return bytes(body)

def check_objects(executable, build):
    """Reassemble the placed routine and run every complete, uncut C pass."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from sprite_path_layout import PUBLICS
    from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, LEAF_CODE_SLICES,
                               bind_leaf_details, parsed_leaf_object, verify_leaf_relocations)
    from verify_c_suite import OBJECT_NAMES

    original = linked_body(executable)
    moved = ENTRY + 0x18000
    values = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    pointers = read_le_fixups(executable)['pointers']
    blobs = {unit: (build / (unit + '.obj')).read_bytes() for unit in (*PUBLICS, 'ptidx')}
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)

    def boundaries(code):
        decoded = list(decoder.disasm_lite(code, 0))
        assert sum(size for _, size, _, _ in decoded) == len(code)
        return {pc for pc, _, _, _ in decoded} | {len(code)}

    limits = boundaries(original)
    edges, used, full = {}, {}, {}
    for name, (symbol, size, _) in PUBLICS.items():
        blob = blobs[name]
        whole, data = bind_leaf_details(blob, symbol, values, address=moved,
                                        functions=FUNCTION_ADDRESSES)
        fixes = parsed_leaf_object(blob)[4]
        assert len(whole) == size and len(data) == 13 and len(fixes) == 28
        assert sum(f.relative for f in fixes) == 15
        assert whole[:6] == original[:6] and whole[-9:] == original[-9:]
        full[name] = whole
        edges[name] = boundaries(whole)
        used[name] = set()

    placed = bytearray()
    shifted = bytearray()
    count = 0
    for symbol, (raw, size) in sorted(LEAVES.items(), key=lambda item: item[1][0]):
        start = raw - 0x25600 - ENTRY
        if not 0 <= start < SIZE:
            continue
        unit = OBJECT_NAMES[symbol]
        assert start == len(placed) and start in limits and start + size in limits
        if unit in PUBLICS:
            public, lo, hi, total = LEAF_CODE_SLICES[symbol]
            assert (public, total) == PUBLICS[unit][:2] and hi - lo == size
            assert lo in edges[unit] and hi in edges[unit]
            assert used[unit].isdisjoint(range(lo, hi)), 'repeated compiler bytes'
            used[unit].update(range(lo, hi))
        blob = blobs[unit]

        def bind(base, offsets):
            return bind_leaf_details(blob, symbol, offsets, address=base + start,
                                     functions=FUNCTION_ADDRESSES)

        raw_code, refs = bind(ENTRY, DATA_OFFSETS)
        assert raw_code == executable[raw:raw + size]
        verify_leaf_relocations(raw_code, refs, pointers, ENTRY + start)
        linked, loaded_refs = bind(ENTRY, values)
        relocated, other_refs = bind(moved, values)
        assert loaded_refs == other_refs
        count += len(refs)
        placed.extend(linked)
        shifted.extend(relocated)

    assert bytes(placed) == original and count == 13
    assert len(shifted) == SIZE
    assert {unit: len(sites) for unit, sites in used.items()} == {
        'pathtarg': 680, 'ptrace': 90, 'preload': 8, 'pcache': 42}
    # The four indexed conversions in ptidx provide the other 14 bytes.
    return moved, {'placed': bytes(shifted), **full}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--build', type=Path, help='Check the assembled and whole C routines as well')
    args = parser.parse_args()
    executable = args.exe.read_bytes()
    body = linked_body(executable)
    moved, objects = check_objects(executable, args.build) if args.build else (None, {})
    all_cases = cases()
    for case in all_cases:
        expected = exercise(body, case)
        check_oracle(case, expected)
        for label, code in objects.items():
            actual = exercise(code, case, moved)
            check_oracle(case, actual)
            difference = first_difference(expected, actual)
            assert difference is None, (label, case['name'], difference)
    named = {case['name']: case for case in all_cases}
    for address, before, after, name in (
        (0x19f7a, 0x60, 0x5f, 'cache_distance_2400'),
        (0x19f81, 0x80, 0x81, 'cache_distance_128'),
        (0x19fb0, 0x4c, 0x4d, 'cache_distance_128'),
    ):
        offset = address - ENTRY
        assert body[offset] == before, hex(address)
        changed = body[:offset] + bytes([after]) + body[offset+1:]
        try:
            check_oracle(named[name], exercise(changed, named[name]))
        except AssertionError:
            continue
        raise AssertionError(f'mutation survived at {address:#x}')
    print(f'PASS: {len(all_cases)} waypoint-target cases, {len(objects)} moved bodies and three mutation controls')

if __name__ == '__main__':
    main()
