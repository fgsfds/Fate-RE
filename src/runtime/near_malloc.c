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

extern unsigned allocate_region(unsigned, HeapRegion *, unsigned);
#pragma aux allocate_region "__MemAllocator" parm [eax] [ebx] [edx] value [eax] modify exact [eax];
extern unsigned grow_region(unsigned);
#pragma aux grow_region "expand_dgroup_" parm [eax] value [eax] modify exact [eax];
extern unsigned request_region(unsigned);
#pragma aux request_region "request_more_heap_" parm [eax] value [eax] modify exact [eax];
extern unsigned data_selector(void);
#pragma aux data_selector = "xor eax,eax" 0x8c 0xd8 value [eax] modify exact [eax];

void *near_allocate(unsigned size);
#pragma aux near_allocate parm [eax] value [eax] modify exact [eax];
void *near_allocate(unsigned size)
{
    unsigned minimum, result;
    unsigned char expanded = 0;
    HeapRegion *heap;

    if (!size || size > ~0U - 0x2bU)
        return 0;
    minimum = (size + 3U) & ~3U;
    if (minimum < 12U)
        minimum = 12U;
    for (;;) {
        if (minimum > largest_prior_free_block)
            heap = near_heap_rover;
        else
            heap = 0;
        if (!heap) {
            largest_prior_free_block = 0;
            heap = near_heap_head;
        }
        while (heap) {
            near_heap_rover = heap;
            result = allocate_region(size, heap, data_selector());
            if (result) {
                near_heap_clean = 0;
                return (void *)result;
            }
            if (heap->largest_free > largest_prior_free_block)
                largest_prior_free_block = heap->largest_free;
            heap = heap->next;
        }
        if (!expanded && grow_region(size)) {
            expanded = 1;
        } else {
            if (!request_region(size)) {
                near_heap_clean = 0;
                return 0;
            }
            expanded = 0;
        }
    }
}
