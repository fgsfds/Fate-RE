/* Return near-heap allocations to the heap that owns them. */
#include "heapreg.h"

extern unsigned block_in_ebx(unsigned);
#pragma aux block_in_ebx = parm [ebx] value [ebx] modify exact [];

/* WCC386 rejects EBP as a parameter. Preserve it around the cache
   read and reserve EBX until the save has completed. */
extern unsigned load_largest_in_ebp(void);
#pragma aux load_largest_in_ebp = "mov ebp, dword ptr [largest_prior_free_block]" value [ebp] modify exact [];
extern void save_ebp(void);
extern void restore_ebp(void);
#pragma aux save_ebp = "push ebp" modify exact [ebx];
#pragma aux restore_ebp = "pop ebp" modify exact [];

extern unsigned selector_edx(unsigned);
#pragma aux selector_edx = parm [edx] value [edx] modify exact [eax];
extern unsigned value_in_eax(unsigned);
#pragma aux value_in_eax = parm [eax] value [eax] modify exact [];
extern HeapRegion *next_in_edx(HeapRegion *);
#pragma aux next_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned size_in_edx(unsigned);
#pragma aux size_in_edx = parm [edx] value [edx] modify exact [];
extern HeapRegion *heap_in_ecx(HeapRegion *);
#pragma aux heap_in_ecx = parm [ecx] value [ecx] modify exact [];
extern unsigned char high_byte_in_ax(unsigned char);
#pragma aux high_byte_in_ax = parm [ah] value [ah] modify exact [eax];
extern void release_heap_block(unsigned block, HeapRegion *heap,
                               unsigned selector);
#pragma aux release_heap_block "__MemFree" parm [eax] [ebx] [edx] modify exact [eax edx];

void free(void *allocation);
#pragma aux free parm [eax] modify exact [eax];

void free(void *allocation)
{
    unsigned block;
    HeapRegion *heap;
    HeapRegion *next;
    unsigned short selector;
    unsigned segment;
    unsigned heap_largest;

    save_ebp();
    block = block_in_ebx((unsigned)allocation);
    heap = heap_in_ecx(near_heap_head);
    /* Even a null block is passed to __MemFree in this runtime. The
       last region catches any block outside the bounded intervals. */
    for (; (next = next_in_edx(heap->next)) != 0; heap = heap->next) {
        if ((unsigned)heap <= block && block < (unsigned)next)
            break;
    }

    selector = (__segment)heap;
    hold_heap_head(&near_heap_head);
    segment = selector_edx(selector);
    block = value_in_eax(block);
    release_heap_block(block, heap, segment);
    if (heap != near_heap_rover) {
        unsigned largest = load_largest_in_ebp();
        heap_largest = size_in_edx(heap->largest_free);
        if (heap_largest > largest)
            largest_prior_free_block = heap_largest;
    }
    near_heap_clean = high_byte_in_ax(0);
    restore_ebp();
}
