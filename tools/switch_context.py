"""Use a complete compiler switch table and bounded runs from related objects."""
from hashlib import sha256


def bind_slice(blob, public, bounds, address, values, functions, code_bindings,
               table_address, size, digest, preceding=(), table_offset=0, dense_counts=(),
               shared_return=()):
    # The leaf verifier already checked the complete public and OMF record
    # hashes. Include the private prefix so a changed case addend also fails.
    from verify_c_leaf import parsed_leaf_object
    from bind_melee_group import bind_switch_groups
    segments, publics, *_ = parsed_leaf_object(bytes(blob))
    prefix = table_offset + size
    expected = tuple((1, off, name) for name, off in preceding) + ((1, prefix, public),)
    if (publics != expected or bool(preceding) != bool(table_offset)
            or sha256(segments[1]['data'][:prefix]).hexdigest() != digest):
        raise ValueError('Compiler switch prefix differs')
    if address is None:
        raise ValueError('Compiler switch requires loaded address')
    start, end = bounds
    start, end = start + prefix, end + prefix
    # Use the normal CODE base for each selected call's relative operand.
    # The indirect jump itself must remain at its native table placement.
    base = address - start
    # Earlier functions can supply a shared return or determine table
    # alignment. Validate every public and its fixups in the same object.
    ends = [off for _, off in preceding[1:]] + [table_offset]
    tables = [(off, 0, stop, name) for (name, off), stop in zip(preceding, ends)]
    tables.append((table_offset, size, None, public))
    code, data, pointers, calls = bind_switch_groups(
        blob, base=base, loaded=False, tables=tables,
        dense_counts={table_offset: dense_counts} if dense_counts else None,
        data_targets=values, call_targets=functions or {})
    if shared_return:
        # WCC emits a local near jump when a preceding public owns the
        # register restore. Rebind only its displacement when placed apart.
        name, offset, tail = shared_return
        entry = dict(preceding)[name] + offset
        site = len(code) - 4
        if (code[site-1] != 0xe9 or code[entry:entry+len(tail)] != tail
                or len(code) + int.from_bytes(code[site:], 'little', signed=True) != entry
                or any(k + 4 > site - 1 for k in data.keys() | pointers.keys() | calls.keys())
                or name not in (functions or {}) or site - 1 < start < len(code)
                or site - 1 < end < len(code)):
            raise ValueError('Invalid shared switch return')
        distance = functions[name] + offset - (base + len(code))
        code = code[:site] + distance.to_bytes(4, 'little', signed=True)
    for site in data.keys() | pointers.keys() | calls.keys():
        if site < start < site + 4 or site < end < site + 4:
            raise ValueError('Switch slice crosses a relocation')
    refs = {site - start: v for site, v in data.items() if start <= site < end}
    for site, value in pointers.items():
        if start <= site < end:
            if base + table_offset != table_address or code_bindings is None:
                raise ValueError('Switch dispatch requires native CODE binding')
            refs[site - start] = code_bindings[site - start] = value
    return code[start:end], refs


def bind_prefix(blob, public, base, size, *, dense_counts=()):
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details
    from bind_melee_group import bind_switch_groups
    bind_leaf_details(blob, public, DATA_OFFSETS, address=base + size,
                      functions=FUNCTION_ADDRESSES, code_bindings={})
    code, _, pointers, _ = bind_switch_groups(
        blob, base=base, loaded=False, tables=[(0, size, None, public)],
        dense_counts={0: dense_counts} if dense_counts else None,
        data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
    # The primary object's compiler-generated case offsets are already exact.
    # No slot translation or target list participates in the link.
    return code[:size], {}, {k: v for k, v in pointers.items() if k < size}, {}


def check_tables(blob, layout, filename, routine_rows, table_rows):
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details
    unit = filename.removesuffix('.obj')
    expected = {sym: (layout.ENTRY + start, size)
                for sym, name, start, _, size in layout.placements() if name == unit}
    if not expected or len(expected) != len(routine_rows) or set(expected) != {r['symbol'] for r in routine_rows}:
        raise ValueError('Switch context inventory differs')
    for row in routine_rows:
        address, size = expected[row['symbol']]
        code, refs = bind_leaf_details(blob, row['symbol'], DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES, code_bindings={})
        if (int(row['raw_offset'], 16) != address + 0x25600 or len(code) != size
                or size != row['bytes'] or sha256(code).hexdigest() != row['sha256']
                or len(refs) != row['le_pointers']):
            raise ValueError('Switch context placement differs')
    if len(table_rows) != int(unit == layout.OWNER):
        raise ValueError('Switch table inventory differs')
    if table_rows:
        row = table_rows[0]
        table, _, refs, _ = layout.bind(blob)
        if (int(row['raw_offset'], 16) != layout.BASE + 0x25600
                or len(table) != row['bytes'] or sha256(table).hexdigest() != row['sha256']
                or len(refs) != row['le_pointers']):
            raise ValueError('Compiler switch table differs')
    offset = getattr(layout, 'TABLE_OFFSETS', {}).get(unit, 0)
    return getattr(layout, 'TABLES', ((1, offset, layout.SIZE),))
