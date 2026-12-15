"""Bind placements for one synchronous pass over frozen compiler inputs."""
from bisect import bisect_left

import bind_board_actor as group
import verify_c_leaf as v


def actor_slice_binder(blob, public, values, **options):
    """Prepare a fixed DATA-only public, or delegate each placement to the original binder."""
    from restoration_registry import section_binders

    def bind(symbol, address, fields):
        return v.bind_leaf_details(blob, symbol, values, address=address, code_bindings=fields, **options)

    literal = v.LEAF_CONTEXT_LITERALS.get(public)
    if (public not in group.CONTEXTS or public not in group.PUBLICS
            or public in v.LEAF_CODE_SLICES or public in v.LEAF_ENTRY_PREFIXES
            or public in v.LEAF_ENTRY_PREFIX_FIXUPS or public in v.INTERNAL_LEAF_JUMPS
            or public in v.INTERNAL_SHORT_RETURNS or public in v.LEAF_SECTION_BRANCHES
            or public in v.LEAF_SWITCH_PREFIXES or public in section_binders()
            or (literal is not None and (len(literal) != 3 or literal[0] or literal[2]))):
        return bind
    _, publics, _, _, fixups = v.parsed_leaf_object(blob)
    if (len(publics) != 1 or publics[0][1:] != (0, public)
            or any(f.width != 4 or f.relative or f.target[0] != 2 for f in fixups)):
        return bind

    # Freeze layout and binding inputs for this synchronous pass. Preparation
    # never caches validation success for a later batch.
    # The full binder still checks all CODE, OMF structure, and fixups.
    code_fields = {}
    code, data = v.bind_leaf_details(blob, public, values, code_bindings=code_fields, **options)
    if code_fields:
        return bind
    sites = sorted(data)

    def extract(symbol, address, fields):
        if (not symbol.startswith('board_actor_') or not isinstance(fields, dict) or fields
                or symbol not in v.LEAF_CODE_SLICES or v.leaf_public_name(symbol) != public):
            return bind(symbol, address, fields)
        start, end = v.leaf_code_bounds(symbol, len(code))
        first, last = bisect_left(sites, start), bisect_left(sites, end)
        if ((first and sites[first-1]+4 > start) or (last and sites[last-1]+4 > end)):
            raise ValueError('Relocation crosses selected leaf boundary')
        return code[start:end], {site-start: data[site] for site in sites[first:last]}

    return extract


def production_binder(values, functions, absolute_code):
    """Reuse eligible actor contexts only within this link, verification or focused check."""
    prepared = {}
    values = dict(values)
    options = dict(functions=dict(functions), absolute_code=dict(absolute_code))

    def bind(blob, symbol, address, fields):
        if symbol.startswith('board_actor_') and symbol in v.LEAF_CODE_SLICES:
            public = v.leaf_public_name(symbol)
            if public in group.CONTEXTS:
                data = bytes(blob)
                key = public, data
                if key not in prepared:
                    prepared[key] = actor_slice_binder(data, public, values, **options)
                return prepared[key](symbol, address, fields)
        return v.bind_leaf_details(blob, symbol, values, address=address, code_bindings=fields, **options)

    return bind
