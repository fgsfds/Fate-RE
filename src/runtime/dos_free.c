/* Return near-heap allocations to the heap that owns them. */
typedef struct FreeHeap FreeHeap;
struct FreeHeap {
    unsigned long start;
    FreeHeap *previous;
    FreeHeap *next;
    unsigned long reserved[2];
    unsigned long largest_free_block;
};

extern volatile FreeHeap *near_heap_head;
extern volatile FreeHeap * volatile near_heap_rover;
extern volatile unsigned long largest_prior_free_block;
extern volatile unsigned char near_heap_clean;

extern unsigned long block_in_ebx(unsigned long);
#pragma aux block_in_ebx = "mov ebx, eax" parm [eax] value [ebx] modify exact [];
extern volatile FreeHeap *heap_in_ecx(volatile FreeHeap *);
#pragma aux heap_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long value_in_eax(unsigned long);
#pragma aux value_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long next_in_edx(unsigned long);
#pragma aux next_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long heap_largest_in_edx(unsigned long);
#pragma aux heap_largest_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long load_largest_in_ebp(void);
#pragma aux load_largest_in_ebp = "mov ebp, dword ptr [largest_prior_free_block]" value [ebp] modify exact [];
extern unsigned long from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void save_ebp(void);
#pragma aux save_ebp = "push ebp" modify exact [];
extern void restore_ebp(void);
#pragma aux restore_ebp = "pop ebp" modify exact [];

extern unsigned long read_data_selector(const volatile void *address_context);
#pragma aux read_data_selector = 0x8c 0xda parm [eax] value [edx] modify exact [edx];
extern unsigned char high_byte_in_ax(unsigned char);
#pragma aux high_byte_in_ax = parm [ah] value [ah] modify exact [eax];
extern void release_heap_block(unsigned long block, FreeHeap *heap,
                               unsigned long selector);
#pragma aux release_heap_block "__MemFree" parm [eax] [ebx] [edx] modify exact [eax edx];

void free(void *allocation);
#pragma aux free parm [eax] modify exact [eax];

void free(void *allocation)
{
    unsigned long block;
    volatile FreeHeap *heap;
    volatile FreeHeap *next;
    unsigned long selector;
    register unsigned long heap_largest;

    save_ebp();
    block = block_in_ebx((unsigned long)allocation);
    heap = heap_in_ecx(near_heap_head);
    goto check_heap_link;
check_heap_range:
    if ((unsigned long)heap > block)
        goto advance_heap;
    if (block < (unsigned long)next)
        goto release_block;
advance_heap:
    heap = heap->next;
check_heap_link:
    next = (volatile FreeHeap *)next_in_edx((unsigned long)heap->next);
    if (next != 0)
        goto check_heap_range;
release_block:
    selector = read_data_selector(&near_heap_head);
    selector &= 0xffffUL;
    block = value_in_eax(block);
    release_heap_block(block, (FreeHeap *)heap, selector);
    if (heap != near_heap_rover) {
        load_largest_in_ebp();
        heap_largest = heap_largest_in_edx(heap->largest_free_block);
        if (heap_largest > from_ebp())
            largest_prior_free_block = heap_largest;
    }
    near_heap_clean = high_byte_in_ax(0);
    restore_ebp();
}
