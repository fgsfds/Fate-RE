/* Near-heap allocation and growth retry. */
#include "heapreg.h"

/* Empty register constraints shape the Watcom live ranges without emitting code. */
extern unsigned rounding_input(unsigned, unsigned char);
#pragma aux rounding_input = parm [edi] [ah] value [edi] modify exact [];
extern unsigned request_in_di(unsigned);
#pragma aux request_in_di = parm [edi] value [edi] modify exact [];
extern unsigned in_eax(unsigned);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern unsigned in_edx(unsigned);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern unsigned result_in_b(unsigned);
#pragma aux result_in_b = parm [ebx] value [ebx] modify exact [];

/* The allocator may change the caller's ES, FS and GS selectors. */
extern unsigned allocate_region(HeapRegion *, unsigned, unsigned);
#pragma aux allocate_region "__MemAllocator" parm [ebx] [eax] [edx] value [eax] modify exact [eax es fs gs];
extern unsigned grow_region(unsigned);
#pragma aux grow_region "expand_dgroup_" parm [eax] value [eax] modify exact [eax];
extern unsigned request_region(unsigned);
#pragma aux request_region "request_more_heap_" parm [eax] value [eax] modify exact [eax];

void *near_allocate(unsigned size);
#pragma aux near_allocate parm [eax] value [eax] modify exact [eax];
void *near_allocate(unsigned size)
{
    unsigned minimum, result, rounded;
    unsigned char expanded;
    HeapRegion *heap;
    HeapRegion **head;

    /* Reject a size that cannot accommodate the heap header and rounding. */
    if (!size || size > ~0U - (sizeof(HeapRegion) - 1U))
        return 0;
    expanded = 0;
    result = 0;
    head = &near_heap_head;
    rounded = rounding_input(request_in_di(size + 3U), expanded) & ~3U;

    for (;;) {
        minimum = rounded;
        if (minimum < sizeof(FreeBlock))
            minimum = sizeof(FreeBlock);
        /* A smaller request may fit before the rover. Restart in that
           case and also when the rover is empty. */
        if (minimum > largest_prior_free_block) {
            heap = near_heap_rover;
            if (!heap) {
                largest_prior_free_block = 0;
                heap = near_heap_head;
            }
        } else {
            largest_prior_free_block = 0;
            heap = near_heap_head;
        }

        for (; heap; heap = heap->next) {
            /* A near region lives in DS. Watcom materializes its selector. */
            unsigned short selector = (__segment)heap;
            near_heap_rover = heap;
            hold_heap_head(head);
            result = result_in_b(allocate_region(heap, size, selector));
            if (result)
                goto done;
            {
                unsigned largest = in_eax(largest_prior_free_block);
                unsigned available = in_edx(heap->largest_free);
                if (available > largest)
                    largest_prior_free_block = available;
            }
        }

        /* Try growing once before asking the memory hook to retry. */
        if (expanded || !grow_region(size)) {
            if (!request_region(size))
                break;
            expanded = 0;
        } else {
            expanded = 1;
        }
    }
done:
    near_heap_clean = 0;
    return (void *)result;
}
