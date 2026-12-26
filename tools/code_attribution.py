"""Report the active CODE providers while keeping raw assembler placements intact."""
from bisect import bisect_right
from collections import Counter
import json


# Both exact profiles use C and assembled source for all CODE.
# Vendor comparisons are opt-in. Keep their ownership checks independent.
DEFAULT_PRECOMPILED_CODE = False


def assembly_bytes(standalone, inline, precompiled):
    """Split the selected library bytes out of the standalone fallback inventory."""
    if (any(type(n) is not int or n < 0 for n in (standalone, inline, precompiled))
            or precompiled > standalone):
        raise ValueError('Invalid assembly or precompiled CODE count')
    source = standalone - precompiled
    return dict(standalone=source, inline=inline, combined=source + inline,
                precompiled=precompiled)


def assembly_plan(spans):
    """Partition assembly in the active CODE image, including tables and padding."""
    keep = pending = 0
    for row in spans:
        if (row['region'] != 'CODE' or row.get('library_role') == 'default'
                or row['implementation'] not in ('standalone assembly', 'inline assembly',
                                                  'assembly table or alignment')):
            continue
        if row.get('historical_assembly'):
            keep += row['bytes']
        else:
            pending += row['bytes']
    return dict(keep=keep, reconstruct=pending)


def selected_libraries(spans):
    """Count active providers only. Alternate links can use assembly for the same ranges."""
    totals = Counter()
    for row in spans:
        if row.get('library_role') == 'default':
            if (row['region'] != 'CODE' or row['implementation'] not in
                    ('standalone assembly', 'assembly table or alignment') or row['bytes'] <= 0):
                raise ValueError('Invalid precompiled CODE owner')
            totals[row['library_provider']] += row['bytes']
    return dict(totals)


def marker_progress(categories, total, precompiled):
    """Convert the raw marker partition to source and dependency shares for display."""
    counts = {k: v['bytes'] for k, v in categories.items()}
    parts = assembly_bytes(counts['standalone_assembly'], counts['inline_assembly'], precompiled)
    counts.update(standalone_assembly=parts['standalone'], precompiled_libraries=parts['precompiled'])
    if sum(counts.values()) != total:
        raise ValueError('Marker progress does not cover CODE')
    return {key: dict(bytes=count, percent=100 * count / total) for key, count in counts.items()}


LIBRARIES = (
    ('Watcom GRAPH.LIB', 'historical-graphics105-bindings'),
    ('Watcom CLIB3R.LIB', 'historical-clib105-bindings'),
    ('Watcom EMU387.LIB', 'historical-emu387-bindings'),
)


def library_code_bytes(rows, assembly, compiled=()):
    """A selected library range needs an assembly fallback and no C object owner."""
    spans = sorted((int(r['raw_offset'], 16), r['bytes']) for r in assembly)
    selected = sorted((r['address'] + 0x25600 + start, size)
                      for r in rows for start, size in r.get('slices', [[0, r['size']]]))
    if any(size <= 0 for _, size in selected) or any(
            a + n > b for (a, n), (b, _) in zip(selected, selected[1:])):
        raise ValueError('Overlapping historical CODE selections')
    # Only selected slices are precompiled. A matching member may also contain
    # parts rebuilt from source. Compare half-open file ranges, including tables.
    ends = [start + size for start, size in selected]
    for row in compiled:
        start = int(row['raw_offset'], 16)
        index = bisect_right(ends, start)
        if index < len(selected) and selected[index][0] < start + row['bytes']:
            raise ValueError(f'Precompiled CODE overlaps a C object at {max(start, selected[index][0]):#x}')
    for start, size in selected:
        covered = sum(max(0, min(start + size, a + n) - max(start, a)) for a, n in spans)
        if covered != size:
            raise ValueError('Historical CODE selection lacks assembly ownership')
    return sum(size for _, size in selected)


def comparison_library_counts(directory):
    assembly = json.loads((directory / 'matching-assembly.json').read_text(encoding='utf-8'))
    spans = assembly['spans'] + assembly.get('non_routine_code_spans', [])
    rows = [(label, json.loads((directory / (name + '.json')).read_text(encoding='utf-8')))
            for label, name in LIBRARIES]
    complete = [row for _, members in rows for row in members]
    compiled = json.loads((directory / 'matching-routines.json').read_bytes())
    library_code_bytes(complete, spans, compiled['spans'] + compiled.get('non_routine_code_spans', []))
    selected = [(label, library_code_bytes(members, spans)) for label, members in rows]
    return selected, sum(row['size'] for row in complete)


def default_library_counts(directory):
    possible, matched = comparison_library_counts(directory)
    return (possible if DEFAULT_PRECOMPILED_CODE else []), matched
