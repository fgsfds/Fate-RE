"""Derive placements for complete units sharing offsets with the image."""


def gaps(spans, size, owner):
    """Reject empty, overlapping or out-of-bounds ranges before placing their complement."""
    cursor = 0
    for start, count in sorted(spans):
        if start < cursor or count <= 0 or start + count > size:
            raise ValueError(f'Invalid {owner} placement')
        if cursor < start:
            yield cursor, start - cursor
        cursor = start + count
    if cursor < size:
        yield cursor, size - cursor


def comparison_slices(leaves, layout, prefix, expected):
    """Separate old compiler controls while retaining every named C instruction span."""
    base = layout.ENTRY + 0x25600
    previous = {name: (address, size) for name, (address, size) in leaves.items()
                if name.startswith(prefix) and base <= address < base + layout.LENGTH}
    if (len(previous), sum(n for _, n in previous.values())) != expected:
        raise ValueError(f'{layout.OWNER} split control inventory')
    for name, (offset, size) in layout.RETAIN.items():
        if previous.pop(name, None) != (base + offset, size):
            raise ValueError(f'{layout.OWNER} retained C span {name}')
    return previous
