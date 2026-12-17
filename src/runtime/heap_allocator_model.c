/* Flat-address model of the Watcom near-heap allocator.
 * The caller supplies the region and a nonzero request in its data segment.
 * Free-list links are addresses in that same segment.
 */
typedef struct FreeBlock FreeBlock;
struct FreeBlock {
    unsigned long size;
    FreeBlock *previous, *next;
};

typedef struct {
    unsigned long reserved[3];
    FreeBlock *cursor;
    unsigned long largest_before_cursor, largest_free;
    unsigned long allocations, free_blocks;
    FreeBlock sentinel;
} HeapRegion;

void *allocate_region_model(unsigned long, HeapRegion *);
#pragma aux allocate_region_model parm [eax] [ebx] value [eax] modify exact [eax ecx edx];
void *allocate_region_model(unsigned long request, HeapRegion *heap)
{
    unsigned long size, skipped, available, remainder;
    FreeBlock *block, *next, *previous, *rest;

    if (!request || request > ~0UL - 7UL)
        return 0;
    size = (request + 7UL) & ~3UL;
    if (size < 12UL)
        size = 12UL;
    if (size > heap->largest_free)
        return 0;

    block = heap->cursor;
    skipped = heap->largest_before_cursor;
    if (size <= skipped) {
        block = heap->sentinel.next;
        skipped = 0;
    }
    for (;;) {
        available = block->size;
        if (size <= available)
            break;
        if (available > skipped)
            skipped = available;
        block = block->next;
        if (block == &heap->sentinel) {
            heap->largest_free = skipped;
            return 0;
        }
    }

    remainder = available - size;
    heap->largest_before_cursor = skipped;
    ++heap->allocations;
    next = block->next;
    if (remainder >= 12UL) {
        rest = (FreeBlock *)((unsigned char *)block + size);
        heap->cursor = rest;
        rest->size = remainder;
        block->size = size;
        previous = block->previous;
        rest->previous = previous;
        rest->next = next;
        previous->next = rest;
        next->previous = rest;
    } else {
        --heap->free_blocks;
        previous = block->previous;
        previous->next = next;
        next->previous = previous;
        heap->cursor = previous;
    }
    block->size |= 1UL;
    return (unsigned char *)block + 4;
}
