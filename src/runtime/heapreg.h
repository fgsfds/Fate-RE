#ifndef RUNTIME_HEAPREG_H
#define RUNTIME_HEAPREG_H

typedef struct FreeBlock FreeBlock;
struct FreeBlock {
    unsigned long size;
    FreeBlock *previous, *next;
};

/* Regions form an address-ordered list. Each region has a circular
   free list with a sentinel embedded at the end of this header. */
typedef struct HeapRegion HeapRegion;
struct HeapRegion {
    unsigned size;
    HeapRegion *previous, *next;
    FreeBlock *cursor;
    unsigned largest_before_cursor, largest_free;
    unsigned allocations, free_blocks;
    FreeBlock sentinel;
};

typedef char free_block_size_check[sizeof(FreeBlock) == 12 ? 1 : -1];
typedef char heap_region_size_check[sizeof(HeapRegion) == 44 ? 1 : -1];

extern HeapRegion *near_heap_head, *near_heap_rover;
extern unsigned largest_prior_free_block;
extern unsigned char near_heap_clean;

/* Keep the list head's address live during the data selector read. */
extern void hold_heap_head(HeapRegion **);
#pragma aux hold_heap_head = parm [eax] modify exact [];

#endif
