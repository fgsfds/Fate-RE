/* Register-bound accessors for the near-heap free list. */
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

FreeBlock *heap_cursor(HeapRegion *);
#pragma aux heap_cursor parm [ebx] value [esi] modify exact [esi];
FreeBlock *heap_cursor(HeapRegion *heap) { return heap->cursor; }

unsigned long heap_skipped_size(HeapRegion *);
#pragma aux heap_skipped_size parm [ebx] value [edi] modify exact [edi];
unsigned long heap_skipped_size(HeapRegion *heap) { return heap->largest_before_cursor; }

FreeBlock *heap_first_free(HeapRegion *);
#pragma aux heap_first_free parm [ebx] value [esi] modify exact [esi];
FreeBlock *heap_first_free(HeapRegion *heap) { return heap->sentinel.next; }

unsigned long heap_block_size(FreeBlock *);
#pragma aux heap_block_size parm [esi] value [edx] modify exact [edx];
unsigned long heap_block_size(FreeBlock *block) { return block->size; }

FreeBlock *heap_next_free(FreeBlock *);
#pragma aux heap_next_free parm [esi] value [esi] modify exact [esi];
FreeBlock *heap_next_free(FreeBlock *block) { return block->next; }

FreeBlock *heap_sentinel(HeapRegion *);
#pragma aux heap_sentinel parm [ebx] value [edx] modify exact [edx];
FreeBlock *heap_sentinel(HeapRegion *heap) { return &heap->sentinel; }

void record_heap_allocation(HeapRegion *, unsigned long);
#pragma aux record_heap_allocation parm [ebx] [edi] modify exact [];
void record_heap_allocation(HeapRegion *heap, unsigned long skipped)
{
    heap->largest_before_cursor = skipped;
    ++heap->allocations;
}

void record_largest_free(HeapRegion *, unsigned long);
#pragma aux record_largest_free parm [ebx] [edi] modify exact [];
void record_largest_free(HeapRegion *heap, unsigned long size) { heap->largest_free = size; }

void set_heap_cursor(HeapRegion *, FreeBlock *);
#pragma aux set_heap_cursor parm [ebx] [edi] modify exact [];
void set_heap_cursor(HeapRegion *heap, FreeBlock *block) { heap->cursor = block; }

void count_heap_allocation(HeapRegion *);
#pragma aux count_heap_allocation parm [ebx] modify exact [];
void count_heap_allocation(HeapRegion *heap) { ++heap->allocations; }

unsigned exceeds_heap_capacity(HeapRegion *, unsigned long);
#pragma aux exceeds_heap_capacity parm [ebx] [eax] value [eax] modify exact [eax];
unsigned exceeds_heap_capacity(HeapRegion *heap, unsigned long size)
{
    return size > heap->largest_free;
}

FreeBlock *heap_next_in_count(FreeBlock *);
#pragma aux heap_next_in_count parm [esi] value [ecx] modify exact [ecx];
FreeBlock *heap_next_in_count(FreeBlock *block) { return block->next; }

FreeBlock *heap_previous_in_base(FreeBlock *);
#pragma aux heap_previous_in_base parm [esi] value [ebx] modify exact [ebx];
FreeBlock *heap_previous_in_base(FreeBlock *block) { return block->previous; }

void set_block_size(FreeBlock *, unsigned long);
#pragma aux set_block_size parm [edi] [edx] modify exact [];
void set_block_size(FreeBlock *block, unsigned long size) { block->size = size; }

void set_allocated_size(FreeBlock *, unsigned long);
#pragma aux set_allocated_size parm [esi] [eax] modify exact [];
void set_allocated_size(FreeBlock *block, unsigned long size) { block->size = size; }

void set_block_previous(FreeBlock *, FreeBlock *);
#pragma aux set_block_previous parm [edi] [ebx] modify exact [];
void set_block_previous(FreeBlock *block, FreeBlock *previous) { block->previous = previous; }

void set_block_next(FreeBlock *, FreeBlock *);
#pragma aux set_block_next parm [edi] [ecx] modify exact [];
void set_block_next(FreeBlock *block, FreeBlock *next) { block->next = next; }

void set_previous_next(FreeBlock *, FreeBlock *);
#pragma aux set_previous_next parm [ebx] [edi] modify exact [];
void set_previous_next(FreeBlock *block, FreeBlock *next) { block->next = next; }

void set_next_previous(FreeBlock *, FreeBlock *);
#pragma aux set_next_previous parm [ebx] [edi] modify exact [];
void set_next_previous(FreeBlock *block, FreeBlock *previous) { block->previous = previous; }
