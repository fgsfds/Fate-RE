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
