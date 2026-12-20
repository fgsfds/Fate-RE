/* Near-heap allocation and growth retry. */
typedef struct HeapRegion HeapRegion;
struct HeapRegion {
    unsigned size;
    HeapRegion *previous, *next;
    unsigned reserved[2];
    unsigned largest_free;
};
extern HeapRegion *near_heap_head, *near_heap_rover;
extern unsigned largest_prior_free_block;
extern unsigned char near_heap_clean;

/* Empty register constraints shape the Watcom live ranges without emitting code. */
extern unsigned rounding_input(unsigned, unsigned char);
#pragma aux rounding_input = parm [edi] [ah] value [edi] modify exact [];
extern unsigned request_in_di(unsigned);
#pragma aux request_in_di = parm [edi] value [edi] modify exact [];
extern void hold_heap_head(HeapRegion **);
#pragma aux hold_heap_head = parm [eax] modify exact [];

extern unsigned result_in_b(unsigned);
#pragma aux result_in_b = parm [ebx] value [ebx] modify exact [];

/* The allocator may change the caller's ES, FS and GS selectors. */
extern unsigned allocate_region(HeapRegion *, unsigned, unsigned);
#pragma aux allocate_region "__MemAllocator" parm [ebx] [eax] [edx] value [eax] modify exact [eax es fs gs];
extern unsigned grow_region(unsigned);
#pragma aux grow_region "expand_dgroup_" parm [eax] value [eax] modify exact [eax];
extern unsigned request_region(unsigned);
#pragma aux request_region "request_more_heap_" parm [eax] value [eax] modify exact [eax];

/* MOV EDX,DS (no operand-size prefix). Only DX is defined for the caller. */
extern unsigned short data_selector(void);
#pragma aux data_selector = 0x8c 0xda value [dx] modify exact [eax];

void *near_allocate(unsigned size);
#pragma aux near_allocate parm [eax] value [eax] modify exact [eax];
void *near_allocate(unsigned size)
{
    unsigned minimum, result, rounded;
    unsigned char expanded;
    HeapRegion *heap;

    /* Reject a size that cannot accommodate the heap header and rounding. */
    if (!size || size > ~0U - 43U)
        return 0;
    expanded = 0;
    result = 0;
    rounded = rounding_input(request_in_di(size + 3U), expanded) & ~3U;

    for (;;) {
        minimum = rounded;
        if (minimum < 12U)
            minimum = 12U;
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
            unsigned short selector = data_selector();
            hold_heap_head(&near_heap_head);
            near_heap_rover = heap;
            result = result_in_b(allocate_region(heap, size, selector));
            if (result)
                goto done;
            if (heap->largest_free > largest_prior_free_block)
                largest_prior_free_block = heap->largest_free;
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
