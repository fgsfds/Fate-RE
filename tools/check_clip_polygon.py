"""Exercise complete linked-loop clipping, including the shared return."""
from collections import Counter
from pathlib import Path
from struct import pack, unpack, unpack_from
import sys

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn import x86_const as x86

from check_clippoly_first_pass import (CASES, FRAME, SCREEN, STACK, RX1, RY1, RX2, RY2,
                                        IN_LINKS, OUT_LINKS, CUTS, trunc)
from check_start_hook import DS, image
from le_fixups import read_le_fixups
import verify_c_leaf as leaf
import check_clippoly_stitching as stitching

ENTRY, SIZE, RESTORE, STOP = 0x5b230, 3463, 0x50347, 0x3fff00
SAVED = (x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_ESI,
         x86.UC_X86_REG_EDI, x86.UC_X86_REG_EBP)
DATA = (RX1, RY1, RX2, RY2, IN_LINKS, OUT_LINKS, CUTS)


def polygon(loops):
    points, links = [], []
    for loop in loops:
        start = len(points)
        points.extend((x << 16, y << 16) for x, y in loop)
        links.extend([*range(start+1, len(points)), start])
    return points, links


def model(points, links, flags):
    """Walk and rejoin surviving loops after each selected clipping plane."""
    left, top, right, bottom = SCREEN
    planes = []
    if flags & 10:
        planes.extend(((0, -1, left), (1, -1, top)))
    if flags & 5:
        planes.extend(((0, 1, right+1), (1, 1, bottom+1)))
    for axis, sign, limit in planes:
        def side(p):
            return sign * (p[axis] - (limit << 16))

        result, successors, cuts = [], [], []
        pending = set(range(len(points)))
        while pending:
            start = len(result)
            i = min(pending)
            while i in pending:
                pending.remove(i)
                a, b = points[i], points[links[i]]
                d, e = side(a), side(b)
                if d < 0:
                    result.append(a)
                if (d < 0) != (e < 0):
                    if d < 0:
                        cuts.append(len(result))
                    result.append(tuple(x + trunc((y-x)*d, d-e) for x, y in zip(a, b)))
                i = links[i]
            if len(result) - start < 3:
                del result[start:]
            else:
                successors.extend([*range(start+1, len(result)), start])
        if len(result) < 3:
            return [], []

        def distance(a, b):
            return sum(abs(x-y) for x, y in zip(result[a], result[b]))

        for i, a in enumerate(cuts):
            for b in cuts[:i]:
                x, y = successors[a], successors[b]
                if distance(a, y) + distance(b, x) < distance(a, x) + distance(b, y):
                    successors[a], successors[b] = y, x
        points, links = result, successors
    return points, links


def cases():
    yield from CASES
    loops = (
        ((-19, 41), (48, -31), (406, 48), (257, 301), (51, 207)),
        ((-11, 125), (131, -17), (347, 101), (151, 262)),
    )
    for flags in range(16):
        yield flags, loops
    for dx, dy in ((-400, 0), (0, -400), (400, 0), (0, 400)):
        yield 15, (tuple((x+dx, y+dy) for x, y in ((36, 34), (83, 89), (42, 67))),)
    # A comb creates three separate boundary links. Rotate the cut onto each
    # side of the viewport, exercising both outcomes of the cost comparison.
    comb = ((-20, 25), (63, 26), (63, 46), (-7, 46), (-7, 78), (59, 81),
            (51, 94), (-5, 96), (-4, 130), (81, 135), (85, 176), (-20, 173))
    for axis in (0, 1):
        for far in (False, True):
            limit = (302, 198)[axis]
            loop = tuple((limit-x if far else x, y) for x, y in comb)
            if axis:
                loop = tuple((y, x) for x, y in loop)
            yield 15, (loop,)
            yield 15, (loop[::-1],)
    yield 15, (((10, 17), (302, 17), (302, 198), (10, 198)),)


def run(memory, pc, body, points, links, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(pc, body)
    cpu.mem_write(STACK, pack('<I', STOP))
    for site, value in zip((0x286b9c, 0x286b94, 0x286b98, 0x286b90), SCREEN):
        cpu.mem_write(DS + site, pack('<i', value))
    for table, values in zip((RX1, RY1, IN_LINKS), (*zip(*points), links)):
        cpu.mem_write(DS + table, pack(f'<{len(values)}i', *values))
    seed = tuple(0x531405da + i*15631 + flags for i in range(len(SAVED)))
    for reg, value in zip(SAVED, seed):
        cpu.reg_write(reg, value)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    cpu.reg_write(x86.UC_X86_REG_EAX, len(points))
    cpu.reg_write(x86.UC_X86_REG_EDX, flags)
    visited, writes = [], []
    local_return = len(body) == SIZE+1

    def step(_, address, width, user):
        if local_return and pc+SIZE-5 <= address < pc+SIZE+1:
            visited.append(address - (pc+SIZE-5) + SIZE)
        elif RESTORE <= address < RESTORE+6:
            assert not local_return
            visited.append(address - RESTORE + SIZE)
        else:
            assert pc <= address and address+width <= pc+SIZE
            visited.append(address - pc)

    def record(_, access, address, width, value, user):
        assert (FRAME <= address and address + width <= STACK or
                any(DS + a <= address and address + width <= DS + a + 512 for a in DATA))
        writes.append((address, width, value))

    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.hook_add(UC_HOOK_MEM_WRITE, record)
    cpu.emu_start(pc, STOP, count=100000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    assert tuple(cpu.reg_read(reg) for reg in SAVED) == seed
    assert visited[-6:] == list(range(SIZE, SIZE+6))
    count = cpu.reg_read(x86.UC_X86_REG_EAX)
    assert count <= 128

    def values(table):
        return list(unpack(f'<{count}i', cpu.mem_read(DS + table, count*4))) if count else []

    return ((list(zip(values(RX1), values(RY1))), values(IN_LINKS)), visited, writes,
            cpu.reg_read(x86.UC_X86_REG_EDX), cpu.reg_read(x86.UC_X86_REG_EFLAGS))


def check_stitching(memory, visited):
    # True clip intersections share a boundary coordinate, which makes
    # half of the absolute value negations in the reconnection loops dead.
    # Supply independent point sets at the pair loop entries for both axes.
    for stage in range(len(stitching.PASSES)):
        for case in stitching.CASES:
            stitching.check(memory, stage, *case, visited=visited)

def exercise(memory, bodies):
    whole, tally = set(), Counter()
    for number, (flags, loops) in enumerate(cases(), 1):
        points, links = polygon(loops)
        expected = model(points, links, flags)
        original = run(memory, ENTRY, memory[ENTRY:ENTRY+SIZE], points, links, flags)
        assert original[0] == expected, (number, original[0], expected)
        for pc, body in bodies:
            expected_run = original
            if len(body) == SIZE+1:
                # A local epilogue falls through into its five pops and RET.
                expected_run = (original[0], [i for i in original[1] if i != SIZE-5], *original[2:])
            assert run(memory, pc, body, points, links, flags) == expected_run, (number, pc)
        whole.update(original[1])
        tally['rejected' if not expected[0] else 'accepted'] += 1
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    starts = {offset for offset, *_ in decoder.disasm_lite(memory[ENTRY:ENTRY+SIZE], 0)}
    assert len(starts) == 906 and whole - starts == set(range(SIZE, SIZE+6))
    unseen = starts - whole
    assert len(unseen) == 16
    assert all(memory[ENTRY+i:ENTRY+i+2] == b'\xf7\xd8' for i in unseen)
    visited = set()
    check_stitching(memory, visited)
    assert unseen <= {pc - ENTRY for pc in visited}, sorted(unseen - {pc - ENTRY for pc in visited})
    return len(starts) - len(unseen), len(unseen), tally


def main(exe, build):
    import clip_polygon_layout as layout
    assert (layout.ENTRY, layout.LENGTH, layout.JUMP) == (ENTRY, SIZE, SIZE-5)
    memory = bytes(image(exe))
    target = memory[ENTRY:ENTRY+SIZE]
    epilogue = memory[RESTORE:RESTORE+6]
    assert epilogue == bytes.fromhex('5d5f5e595bc3') and target[-5] == 0xe9
    assert ENTRY + SIZE + unpack_from('<i', target, SIZE-4)[0] == RESTORE
    pointers = read_le_fixups(exe)['pointers']
    values = {k: DS+n for k, n in leaf.DATA_OFFSETS.items()}
    bodies, offsets = [], set()
    for unit, (public, size, _) in layout.PUBLICS.items():
        blob = (build / (unit+'.obj')).read_bytes()
        shared = unit == 'clreturn'
        relative = [f for f in leaf.parsed_leaf_object(blob)[4] if f.relative]
        assert [f.offset for f in relative] == ([SIZE-4] if shared else [])

        def bind(symbol, data, pc):
            return leaf.bind_leaf_details(blob, symbol, data, address=pc, functions=leaf.FUNCTION_ADDRESSES)

        raw, data = bind(public, leaf.DATA_OFFSETS, ENTRY)
        assert len(raw) == size and len(data) == 196
        end = SIZE if shared else SIZE-5
        assert raw[:end] == exe[ENTRY+0x25600:ENTRY+0x25600+end]
        leaf.verify_leaf_relocations(raw[:end], data, pointers, ENTRY)
        pc = 0x330000 if shared else 0x340000
        loaded, bound = bind(public, values, pc)
        assert bound == {site: DS+offset for site, offset in data.items()}
        assert loaded[:SIZE-5] == target[:SIZE-5]
        if shared:
            assert loaded[-5] == 0xe9 and pc+SIZE+unpack_from('<i', loaded, SIZE-4)[0] == RESTORE
        else:
            assert loaded[SIZE-5:] == epilogue
        bodies.append((pc, loaded))
        for symbol, owner, start, source, length in layout.placements():
            if unit != owner:
                continue
            assert start == source and start+length <= end
            assert not offsets.intersection(range(start, start+length))
            offsets.update(range(start, start+length))
            part, fields = bind(symbol, leaf.DATA_OFFSETS, ENTRY+start)
            assert part == raw[source:source+length]
            leaf.verify_leaf_relocations(part, fields, pointers, ENTRY+start)
    kept = {i for start, size in layout.RETAIN.values() for i in range(start, start + size)}
    assert len(layout.placements()) == 42 and len(offsets) == 3123 and len(kept) == 340
    assert set(range(SIZE)) - offsets == kept
    complete, isolated, tally = exercise(memory, bodies)
    print(f'PASS polygon clipper: {dict(tally)}, {complete} instructions in complete calls, '
          f'{isolated} additional negations in stitching tests, {len(offsets)} placed bytes')


if __name__ == '__main__':
    main(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]))
