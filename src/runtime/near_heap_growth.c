/* Grow the Watcom near heap with a separate DPMI or DOS allocation. */
typedef struct NearHeap NearHeap;
struct NearHeap {
    unsigned size;
    NearHeap *previous;
    NearHeap *next;
    unsigned reserved[6];
    unsigned long *last_free_block;
};
enum { LargestFree = 2, Allocations = 3 };
extern long runtime_hook;
extern long memory_limit;
extern unsigned char dos_extender_type;

/* These stages share the caller's frame. The request is passed on the stack;
 * success returns 1 (or 0) via the shared discard/restore epilogue in
 * near_heap_allocate.c. */
void expand_separate_heap(void);
#pragma aux expand_separate_heap aborts;
void expand_return_zero(void);
#pragma aux expand_return_zero aborts;
void expand_check_limit(void);
#pragma aux expand_check_limit aborts;
void expand_allocate_dos(void);
#pragma aux expand_allocate_dos aborts;
void expand_check_block(void);
#pragma aux expand_check_block aborts;

extern void discard_heap_request(void);
#pragma aux discard_heap_request aborts modify exact [];
extern unsigned long round_heap_request(unsigned long *);
#pragma aux round_heap_request parm [eax] value [eax] modify exact [eax];
extern unsigned long *allocate_dpmi_heap(unsigned long);
#pragma aux allocate_dpmi_heap parm [eax] value [eax] modify exact [eax];
extern unsigned long *link_and_initialize_heap(NearHeap *);
#pragma aux link_and_initialize_heap parm [eax] value [eax] modify exact [eax];
extern void free(void *);
#pragma aux free parm [eax] modify exact [eax];
#define HEAP(addr) ((NearHeap *)(addr))
#define TAG(addr) (*(unsigned long *)(addr))

extern void save_expand_registers(void);
#pragma aux save_expand_registers = "push ebx" "push ecx" "push edx" "push esi" "push edi" "push eax" modify exact [];

extern void check_runtime_hook(void);
#pragma aux check_runtime_hook = "cmp dword ptr [runtime_hook],0" "db 75h, 04h" /* marker-rel8 +2,+2 */ modify exact [];

extern void finish_expand_short(void);
#pragma aux finish_expand_short = "db 0ebh, 0e4h" /* marker-rel8 -3,-2 */ modify exact [];

extern void check_memory_limit(void);
#pragma aux check_memory_limit = "cmp dword ptr [memory_limit],0fffffffeh" "db 74h, 0f3h" /* marker-rel8 -4,-3 */ modify exact [];

extern unsigned long stack_in_eax(void);
#pragma aux stack_in_eax = "mov eax,esp" value [eax] modify exact [eax];

extern void require_round_result(void);
#pragma aux require_round_result = "test eax,eax" "db 74h, 0d0h" /* marker-rel8 -6,-5 */ modify exact [];

extern void check_extender_type(void);
#pragma aux check_extender_type = "cmp byte ptr [dos_extender_type],1" "db 75h, 17h" /* marker-rel8 +5,+5 */ modify exact [];

extern void request_in_ax(void);
#pragma aux request_in_ax = "mov eax,[esp]" modify exact [eax];

extern void require_allocation(void);
#pragma aux require_allocation = "test eax,eax" "db 74h, 22h" /* marker-rel8 +4,+4 */ modify exact [];

extern void request_out_ax(void);
#pragma aux request_out_ax = "mov [esp],eax" modify exact [];

extern void go_check_block(void);
#pragma aux go_check_block = "db 0ebh, 1bh" /* marker-rel8 +2,+2 */ modify exact [];

extern void dos_allocate_block(void);
#pragma aux dos_allocate_block = "mov ebx,[esp]" "mov eax,80004800h" "int 21h" "sbb ebx,ebx" "not ebx" "and eax,ebx" \
    "mov ecx,[esp]" "sub ecx,4" "mov edx,eax" "mov [esp],ecx" modify exact [eax ebx ecx edx];

extern void check_block_result(void);
#pragma aux check_block_result = "test edx,edx" "db 74h, 0a9h" /* marker-rel8 -11,-10 */ modify exact [];

extern void request_in_si(void);
#pragma aux request_in_si = "mov esi,[esp]" modify exact [esi];

extern void require_block_bounds(void);
#pragma aux require_block_bounds = "sub eax,4" "cmp eax,esi" "db 77h, 9ch" /* marker-rel8 -14,-13 widen-jcc */ modify exact [];

extern void require_min_size(void);
#pragma aux require_min_size = "cmp eax,38h" "db 72h, 94h" /* marker-rel8 -16,-15 widen-jcc */ modify exact [];

extern void store_marked_size(void);
#pragma aux store_marked_size = "mov [ebx],eax" modify exact [];


/* End the accumulator lifetime after the store so Watcom keeps EAX as its
 * source until the store and reloads the next argument afterward. */
extern volatile unsigned long *block_size_address(void);
#pragma aux block_size_address = value [edx] modify exact [];
extern unsigned long retain_block_size(unsigned long);
#pragma aux retain_block_size = parm [eax] value [eax] modify exact [];
extern void release_accumulator(void);
#pragma aux release_accumulator = "" modify exact [eax];

extern void finish_expand_block(void);
#pragma aux finish_expand_block = "mov eax,1" "jmp discard_heap_request" modify exact [];

extern unsigned long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];
extern void in_ax(unsigned long);
#pragma aux in_ax = parm [eax] modify exact [];
extern unsigned long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern void in_bx(unsigned long);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];
extern void in_dx(unsigned long);
#pragma aux in_dx = parm [edx] modify exact [];
extern unsigned long from_di(void);
#pragma aux from_di = value [edi] modify exact [];
extern void in_di(unsigned long);
#pragma aux in_di = parm [edi] modify exact [];
extern unsigned char from_al(void);
#pragma aux from_al = value [al] modify exact [];
extern void in_al(unsigned char);
#pragma aux in_al = parm [al] modify exact [];

void expand_separate_heap(void)
{
    save_expand_registers();
    check_runtime_hook();
}

void expand_return_zero(void)
{
    in_ax(0);
    finish_expand_short();
}

void expand_check_limit(void)
{
    check_memory_limit();
    in_ax(stack_in_eax());
    round_heap_request((unsigned long *)from_ax());
    require_round_result();
    check_extender_type();
    request_in_ax();
    allocate_dpmi_heap(from_ax());
    in_bx(from_ax());
    in_dx(from_ax());
    require_allocation();
    in_ax(TAG(from_ax()));
    request_out_ax();
    go_check_block();
}

void expand_allocate_dos(void)
{
    dos_allocate_block();
}

void expand_check_block(void)
{
    check_block_result();
    request_in_ax();
    request_in_si();
    require_block_bounds();
    request_out_ax();
    require_min_size();
    *block_size_address() = retain_block_size(from_ax());
    release_accumulator();
    in_ax(from_dx());
    link_and_initialize_heap(HEAP(from_ax()));
    in_bx(from_ax());
    in_ax(TAG(from_ax()));
    request_out_ax();
    in_al(from_al() | 1);
    store_marked_size();
    in_di(HEAP(from_dx())->reserved[Allocations]);
    *(volatile unsigned *)&HEAP(from_dx())->reserved[LargestFree] = ~0U;
    in_di(from_di() + 1UL);
    in_ax(from_bx() + 4UL);
    HEAP(from_dx())->reserved[Allocations] = from_di();
    free((void *)from_ax());
    finish_expand_block();
}

extern unsigned long heap_limit_in_cx(unsigned long);
#pragma aux heap_limit_in_cx = parm [ecx] value [ecx] modify exact [];
extern unsigned long heap_limit_from_cx(void);
#pragma aux heap_limit_from_cx = value [ecx] modify exact [];

void expand_heap_limit_calc(unsigned long request);
#pragma aux expand_heap_limit_calc parm [edx] modify exact [eax ecx edx] aborts;
void expand_heap_limit_calc(unsigned long request)
{
    unsigned long limit = heap_limit_in_cx(memory_limit);
    in_dx(from_dx() + limit);
    if (from_dx() < heap_limit_from_cx())
        in_dx(~1UL);
    in_ax(from_dx());
}

/* Release the initial allocated block into the newly extended heap. */
void release_initial_heap_block(void);
#pragma aux release_initial_heap_block modify exact [eax] aborts;
void release_initial_heap_block(void)
{
    request_in_ax();
    in_al(from_al() | 1);
    TAG(from_bx()) = from_ax();
    ++*(volatile unsigned *)&HEAP(from_dx())->reserved[Allocations];
    in_ax(from_bx() + 4UL);
    *(volatile unsigned *)&HEAP(from_dx())->reserved[LargestFree] = ~0U;
    free((void *)from_ax());
    in_ax(1);
}

extern unsigned long from_bp(void);
#pragma aux from_bp = value [ebp] modify exact [];
extern unsigned long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];
extern void in_cx(unsigned long);
#pragma aux in_cx = parm [ecx] modify exact [];
extern unsigned long from_si(void);
#pragma aux from_si = value [esi] modify exact [];
extern void in_si(unsigned long);
#pragma aux in_si = parm [esi] modify exact [];
/* EBP belongs to the original shared frame and is restored by its epilogue. */
extern void load_span_in_bp(void);
#pragma aux load_span_in_bp = "mov ebp,[esp]" modify exact [];
extern void request_out_si(void);
#pragma aux request_out_si = "mov [esp],esi" modify exact [];
extern void continue_heap_release(void);
#pragma aux continue_heap_release = "db 0ebh, 1fh" /* marker-rel8 +2,+2 */ modify exact [];

void extend_contiguous_heap(void);
#pragma aux extend_contiguous_heap modify exact [esi ecx ebx] aborts;
void extend_contiguous_heap(void)
{
    request_in_si();
    in_si(from_si() + 4UL);
    request_out_si();
    *(volatile unsigned *)&HEAP(from_dx())->size += from_si();
    load_span_in_bp();
    in_cx(from_ax() + from_bp());
    in_bx(from_ax());
    *(volatile unsigned long *)from_cx() = ~0UL;
    continue_heap_release();
}

extern unsigned long resize_data_segment(unsigned long);
#pragma aux resize_data_segment parm [eax] value [eax] modify exact [eax];
extern void require_resize_address(void);
#pragma aux require_resize_address = "cmp eax,-1" "db 74h,9bh" /* marker-rel8 -7,-6 */ modify exact [];
extern void require_resize_range(void);
#pragma aux require_resize_range = "cmp eax,-8" "db 77h,94h" /* marker-rel8 -12,-11 widen-jcc */ modify exact [];
extern void require_resize_growth(void);
#pragma aux require_resize_growth = "cmp edx,eax" "db 76h,90h" /* marker-rel8 -16,-15 widen-jcc */ modify exact [];
extern void save_growth_span(void);
#pragma aux save_growth_span = "mov [esp],edx" modify exact [];
extern void require_growth_span(void);
#pragma aux require_growth_span = "cmp eax,edx" "db 77h,84h" /* marker-rel8 -28,-27 widen-jcc */ modify exact [];
extern unsigned long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern void in_bx(unsigned long);
#pragma aux in_bx = parm [ebx] modify exact [];

/* Reject failed or undersized segment growth before scanning the heap list. */
void resize_heap_growth_segment(void);
#pragma aux resize_heap_growth_segment modify exact [eax ebx edx] aborts;
void resize_heap_growth_segment(void)
{
    in_ax(from_dx());
    resize_data_segment(from_ax());
    require_resize_address();
    in_bx(from_ax());
    require_resize_range();
    require_resize_growth();
    in_dx(from_dx() - from_ax());
    in_ax(from_dx() - 4UL);
    save_growth_span();
    require_growth_span();
}

/* Initialize a new region when the extension is not contiguous. */
void initialize_new_heap_region(void);
#pragma aux initialize_new_heap_region modify exact [eax ebx edx] aborts;
void initialize_new_heap_region(void)
{
    request_in_ax();
    *(volatile unsigned long *)from_bx() = from_ax();
    in_ax(from_bx());
    in_dx(from_bx());
    link_and_initialize_heap(HEAP(from_ax()));
    in_bx(from_ax());
    in_ax(TAG(from_ax()));
    request_out_ax();
}

/* Check whether the resized segment immediately follows this heap. */
int is_contiguous_heap_region(NearHeap *heap, unsigned long end);
#pragma aux is_contiguous_heap_region parm [edx] [ebx] value [eax] modify exact [eax ecx];
int is_contiguous_heap_region(NearHeap *heap, unsigned long end)
{
    if (!heap)
        return 0;
    in_ax(heap->size);
    in_cx(end - 4UL);
    in_ax(from_ax() + from_dx());
    return from_cx() == from_ax();
}
