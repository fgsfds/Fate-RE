"""Ownership of the source-built small-model heap and break members.

WLINK consumes both entire objects. The exact profile keeps the earlier
compiler-generated register transfers inside four DOS service wrappers.
No entry below supplies a relocation or an instruction to the compiler.
"""

ENTRY = 0x65151
RAW = ENTRY + 0x25600
SIZE = 1439
LAYOUT = (
    ('__unlink_', 0),
    ('__FreeDPMIBlocks_', 63),
    ('__ReAllocDPMIBlock_', 157),
    ('__LinkUpNewMHeap_', 416),
    ('__LastFree_', 532),
    ('RationalAlloc_', 610),
    ('__CreateNewNHeap_', 821),
    ('__ExpandDGROUP_', 996),
    ('__AdjustAmount_', 1320),
)
LOCALS = ('__unlink_', '__LinkUpNewMHeap_', 'RationalAlloc_',
          '__CreateNewNHeap_', '__AdjustAmount_')
DIGEST = '2d417b7fcaf61861cf75259953175b5644b9265fb4ea11ee88de9ba16b13f7d8'

# Measured inline parts of the original Watcom service wrappers, in
# member offsets. The earlier C transfers between them stay outside.
SERVICES = {
    (0x084, 0x086): 'dpmi_free',
    (0x08a, 0x096): 'dos_free',
    (0x114, 0x11b): 'dpmi_resize',
    (0x243, 0x24a): 'ds_limit',
    (0x27c, 0x283): 'dpmi_alloc',
    (0x2da, 0x2e2): 'dos_alloc',
    (0x2ee, 0x2f6): 'dos_alloc',
    (0x2fc, 0x308): 'dos_free',
    (0x30c, 0x30e): 'segment_address',
    (0x310, 0x312): 'segment_address',
    (0x384, 0x38c): 'builder_alloc',
    (0x453, 0x45a): 'ds_limit',
}

# The second member shares DPMI allocation, CodeBuilder allocation and
# the segment-limit read. Its service offsets use the sbrk386 entry.
BREAK_RAW = 0x90569
BREAK_SIZE = 385
BREAK_SERVICES = {
    (0x04b, 0x052): 'dpmi_alloc',
    (0x06b, 0x073): 'builder_alloc',
    (0x0a0, 0x0a7): 'ds_limit',
    (0x0ec, 0x0ee): 'data_selector',
    (0x0f1, 0x100): 'query_selector',
    (0x108, 0x110): 'change_limit',
    (0x114, 0x116): 'data_selector',
    (0x11a, 0x122): 'change_limit',
    (0x163, 0x165): 'data_selector',
}


def service_owner(obj, ordinal, name, start, end, lo, hi):
    if (ordinal, name, start, end) == ('crt/3', 'grownear', RAW, RAW + SIZE):
        if obj == 'grownear.obj':
            return SERVICES.get((lo - start, hi - start))
    elif (ordinal, name, start, end) == ('crt/308', 'sbrk386', BREAK_RAW, BREAK_RAW + BREAK_SIZE):
        span = (lo - start, hi - start)
        owner = 'heapall.obj' if span == (0x04b, 0x052) else 'sbrk386.obj'
        if obj == owner:
            return BREAK_SERVICES.get(span)
    return None


# Offsets in the member, lengths and earlier compiler contexts. These
# are generated instructions on either side of the actual interrupts.
RETAIN = (
    ('free_dpmi_service_', 0x080, 4, 'release_empty_heaps_'),
    ('resize_dpmi_handle_', 0x109, 11, 'resize_heap_target_'),
    ('resize_dpmi_address_', 0x11b, 16, 'resize_heap_target_'),
    ('allocate_dpmi_service_', 0x278, 4, 'allocate_dpmi_heap_'),
    ('allocate_dpmi_address_', 0x283, 16, 'allocate_dpmi_heap_'),
    ('dos_base_service_', 0x30e, 2, 'allocate_dos_heap_'),
    ('dos_base_address_', 0x312, 8, 'allocate_dos_heap_'),
)


def install(leaves, controls, slices):
    """Keep the independent controls and assign each CODE byte once."""
    previous = {name: (start, size) for name, (start, size) in leaves.items()
                if RAW <= start < RAW + SIZE}
    cursor = RAW
    offsets = dict(LAYOUT)
    for start, size in sorted(previous.values()):
        # The separate growth fragments are fully superseded.
        if cursor == RAW + offsets['__CreateNewNHeap_']:
            cursor = RAW + offsets['__AdjustAmount_']
        if start != cursor or size <= 0:
            raise ValueError('Unexpected near-heap control boundary')
        cursor += size
    if cursor != RAW + SIZE or len(previous) != 21 or previous.keys() & controls.keys():
        raise ValueError('Incomplete near-heap controls')
    controls.update(previous)
    for name in previous:
        del leaves[name]

    native = []
    for (public, lo), hi in zip(LAYOUT, [p for _, p in LAYOUT[1:]] + [SIZE]):
        pos = lo
        gaps = [(start, size) for _, start, size, _ in RETAIN if lo <= start < hi]
        if gaps:
            controls[public] = (RAW + lo, hi - lo)
        for end, skip in gaps + [(hi, 0)]:
            if not pos < end <= hi or (skip and not end < end + skip < hi):
                raise ValueError('Invalid near-heap register transfer')
            symbol = public if not gaps else f'grownear_{pos:x}_'
            leaves[symbol] = (RAW + pos, end - pos)
            if gaps:
                slices[symbol] = (public, pos - lo, end - lo, hi - lo)
            native.append(symbol)
            pos = end + skip

    for name, start, size, owner in RETAIN:
        base, extent = previous[owner]
        offset = RAW + start - base
        if not 0 <= offset < offset + size <= extent or owner in slices:
            raise ValueError('Invalid original near-heap context')
        leaves[name] = (RAW + start, size)
        slices[name] = (owner, offset, offset + size, extent)
    return native
