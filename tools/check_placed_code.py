"""Compare whole direct-control Watcom functions and their registered C placements."""
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES


def flow(code, start, calls):
    """Return the ordered block exits and block membership of each instruction."""
    rows = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, start))
    ends = start + len(code)
    assert rows[-1][0] + rows[-1][1] == ends
    positions = {pc for pc, *_ in rows}
    transfers = {}
    leaders = {start}
    for pc, size, op, args in rows:
        if op == 'ret':
            assert not args and pc == ends - 1
            target = None
        elif op == 'call':
            target = int(args, 16)
            assert target in calls
        elif op.startswith('j'):
            target = int(args, 16)
            assert target in positions
            leaders.add(target)
        else:
            continue
        if pc + size < ends:
            leaders.add(pc + size)
        transfers[pc] = op, target

    blocks = {pc: i for i, pc in enumerate(sorted(leaders))}
    current = 0
    owners = {}
    exits = []
    for pc, size, op, args in rows:
        current = blocks.get(pc, current)
        owners[pc - start] = (current, size, op)
        if pc in transfers:
            name, target = transfers[pc]
            exits.append((current, name, blocks.get(target, target)))
    owners[len(code)] = None
    return exits, owners, len(blocks)


def check_placements(executable, build, layout, *, earlier, replay, calls, shape, frame,
                     sites_expected, data_sites, call_count, exercise, check_candidate):
    """Check each uncut compiler output, then rebind the placements twice."""
    from le_fixups import read_le_fixups
    from verify_c_leaf import (LEAVES, LEAF_CODE_SLICES, bind_leaf_details,
                               parsed_leaf_object, verify_leaf_relocations)
    from verify_c_suite import OBJECT_NAMES

    entry, size = layout.ENTRY, layout.LENGTH
    prologue, epilogue = frame
    values = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    pointers = read_le_fixups(executable)['pointers']
    expected = image(executable)[entry:entry + size]
    edges, owners, blocks = flow(expected, entry, calls)
    assert (blocks, len(edges)) == shape
    sites = sorted((raw - 0x25600 - entry, name, n) for name, (raw, n) in LEAVES.items()
                   if entry <= raw - 0x25600 < entry + size)
    units = {OBJECT_NAMES[name] for _, name, _ in sites}
    assert units == set(layout.PUBLICS) | earlier
    blobs = {unit: (build / (unit + '.obj')).read_bytes() for unit in units}
    contexts, used = {}, {}
    for unit, (public, object_size, _) in layout.PUBLICS.items():
        blob = blobs[unit]
        body, refs = bind_leaf_details(blob, public, values, address=replay, functions=FUNCTION_ADDRESSES)
        assert len(body) == object_size and len(refs) == layout.COUNTS[unit][1]
        assert sum(f.relative for f in parsed_leaf_object(blob)[4] if f.segment == 1) == call_count
        assert body[:prologue] == expected[:prologue] and body[-epilogue:] == expected[-epilogue:]
        private_edges, contexts[unit], count = flow(body, replay, calls)
        assert count == blocks and private_edges == edges, unit
        used[unit] = set()
        check_candidate(replay, body)

    # Earlier fragments name destinations inside the same function as externals.
    # Move those symbols with the function and leave the external helpers fixed.
    relocated = {k: replay + addr - entry if entry <= addr < entry + size else addr
                 for k, addr in FUNCTION_ADDRESSES.items()}
    placed, moved = bytearray(), bytearray()
    count = 0
    for start, name, n in sites:
        assert start == len(placed) and start in owners and start + n in owners
        unit = OBJECT_NAMES[name]
        if unit in layout.PUBLICS:
            public, lo, hi, total = LEAF_CODE_SLICES[name]
            assert (public, total) == layout.PUBLICS[unit][:2] and hi - lo == n
            assert lo in contexts[unit] and hi in contexts[unit]
            assert used[unit].isdisjoint(range(lo, hi))
            used[unit].update(range(lo, hi))
            # Literal jump bytes alone are insufficient. Every selected instruction
            # must occupy the corresponding block with the same width and operation.
            offset = 0
            while offset < n:
                info = owners[start + offset]
                assert contexts[unit][lo + offset] == info, (unit, name, offset)
                offset += info[1]
            assert offset == n

        def bind(base, offsets):
            functions = relocated if base == replay else FUNCTION_ADDRESSES
            return bind_leaf_details(blobs[unit], name, offsets, address=base + start,
                                     functions=functions)

        raw = entry + 0x25600 + start
        code, refs = bind(entry, DATA_OFFSETS)
        assert code == executable[raw:raw + n]
        verify_leaf_relocations(code, refs, pointers, entry + start)
        loaded, bound = bind(entry, values)
        alternate, shifted = bind(replay, values)
        assert bound == shifted
        count += len(refs)
        placed.extend(loaded)
        moved.extend(alternate)

    assert bytes(placed) == expected
    assert len(moved) == size and count == data_sites
    assert len(sites) == sites_expected and all(len(used[k]) == layout.COUNTS[k][0] for k in used)
    assert flow(moved, replay, calls) == (edges, owners, blocks)
    exercise(entry, bytes(placed))
    exercise(replay, bytes(moved))
