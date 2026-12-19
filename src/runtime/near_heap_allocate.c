/* Allocate a DPMI or DOS backing block for a new near-heap region. */
typedef struct {
    unsigned short handle[2];
    unsigned long dos_selector;
    unsigned long heap_size;
} HeapBacking;
extern unsigned long dos_reserve_bytes;
extern unsigned short dos_reserve_high_word;
extern void release_empty_heaps(void);
#pragma aux release_empty_heaps modify exact [eax];
#define BACKING(addr) ((HeapBacking *)(addr))
#define HEAP_SIZE(addr) (*(unsigned long *)(addr))

/* These entries share the caller's frame. EAX enters with the requested size,
 * and both success paths return the new tag address (base + 8) in EAX. The
 * final stage is also the shared return used by release_empty_heaps. */
void allocate_dpmi_heap(void);
#pragma aux allocate_dpmi_heap aborts;
void allocate_dpmi_result(void);
#pragma aux allocate_dpmi_result aborts;
void allocate_dos_fallback(void);
#pragma aux allocate_dos_fallback aborts;
void allocate_dos_heap(void);
#pragma aux allocate_dos_heap aborts;
void allocate_heap_failure(void);
#pragma aux allocate_heap_failure aborts;
void discard_heap_request(void);
#pragma aux discard_heap_request aborts;
void heap_release_restore(void);
#pragma aux heap_release_restore aborts;

extern void save_heap_request(void);
#pragma aux save_heap_request = "push ebx" "push ecx" "push edx" "push esi" "push edi" "push eax" modify exact [];

extern void request_in_ax(void);
#pragma aux request_in_ax = "mov eax,[esp]" modify exact [eax];

extern void request_in_bx(void);
#pragma aux request_in_bx = "mov ebx,[esp]" modify exact [ebx];

extern void request_in_cx(void);
#pragma aux request_in_cx = "mov ecx,[esp]" modify exact [ecx];

extern void request_in_dx(void);
#pragma aux request_in_dx = "mov edx,[esp]" modify exact [edx];

/* DPMI 0501h allocates BX:CX bytes and returns BX:CX address and SI:DI handle. */
extern void dpmi_high(unsigned char);
#pragma aux dpmi_high = "" parm [ah] modify exact [];
extern void dpmi_low(unsigned char);
#pragma aux dpmi_low = "" parm [al] modify exact [];
extern void dpmi_allocate(void);
#pragma aux dpmi_allocate = "int 31h" "sbb eax,eax" "inc eax" "db 74h, 10h" /* marker-rel8 0,+1 */ modify exact [eax ebx ecx esi edi];

extern void require_dpmi_address(void);
#pragma aux require_dpmi_address = "test eax,eax" "db 74h, 19h" /* marker-rel8 +2,+3 */ modify exact [];

extern void finish_dpmi_allocation(void);
#pragma aux finish_dpmi_allocation = "jmp discard_heap_request" modify exact [];

extern void require_dos_size(void);
#pragma aux require_dos_size = "cmp dword ptr [esp],10000h" "db 77h, 5ch" /* marker-rel8 +10,+11 */ modify exact [];

extern void dos_allocate(void);
#pragma aux dos_allocate = "mov ah,48h" "int 21h" "rcl eax,1" "ror eax,1" modify exact [eax];

extern void check_reserve_selector(void);
#pragma aux check_reserve_selector = "test eax,eax" "db 7ch, 42h" /* marker-rel8 +8,+9 */ modify exact [];

extern void release_reserve_selector(void);
#pragma aux release_reserve_selector = "push es" "mov es,ax" "mov ah,49h" "int 21h" "rcl eax,1" "ror eax,1" "pop es" modify exact [eax];

extern void check_heap_selector(void);
#pragma aux check_heap_selector = "test esi,esi" "db 7ch, 1eh" /* marker-rel8 +4,+5 */ modify exact [];

/* DPMI 0006h returns the base of the DOS heap selector in CX:DX. */
extern void zero_dpmi_high(void);
#pragma aux zero_dpmi_high = "mov ah,0" modify exact [ah];
extern void set_dpmi_low(unsigned char);
#pragma aux set_dpmi_low = "" parm [al] modify exact [];
extern void segment_base(void);
#pragma aux segment_base = "int 31h" modify exact [eax ecx edx];

extern void finish_dos_allocation(void);
#pragma aux finish_dos_allocation = "db 0ebh, 02h" /* marker-rel8 0,+1 */ modify exact [];

extern void pop_heap_request(void);
#pragma aux pop_heap_request = "add esp,4" modify exact [];

extern void restore_heap_registers(void);
#pragma aux restore_heap_registers = "pop edi" "pop esi" "pop edx" "pop ecx" "pop ebx" "ret" modify exact [];

extern unsigned long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];
extern void in_ax(unsigned long);
#pragma aux in_ax = parm [eax] modify exact [];
extern unsigned long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern void in_bx(unsigned long);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];
extern void in_cx(unsigned long);
#pragma aux in_cx = parm [ecx] modify exact [];
extern unsigned long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];
extern void in_dx(unsigned long);
#pragma aux in_dx = parm [edx] modify exact [];
extern unsigned long from_si(void);
#pragma aux from_si = value [esi] modify exact [];
extern void in_si(unsigned long);
#pragma aux in_si = parm [esi] modify exact [];
extern unsigned char from_bl(void);
#pragma aux from_bl = value [bl] modify exact [];
extern void in_bl(unsigned char);
#pragma aux in_bl = parm [bl] modify exact [];
extern unsigned short from_bx_word(void);
#pragma aux from_bx_word = value [bx] modify exact [];
extern void in_ax_word(unsigned short);
#pragma aux in_ax_word = parm [ax] modify exact [];
extern unsigned short from_cx_word(void);
#pragma aux from_cx_word = value [cx] modify exact [];
extern unsigned short from_dx_word(void);
#pragma aux from_dx_word = value [dx] modify exact [];
extern unsigned short from_di_word(void);
#pragma aux from_di_word = value [di] modify exact [];
extern unsigned short from_si_word(void);
#pragma aux from_si_word = value [si] modify exact [];

void allocate_dpmi_heap(void)
{
    save_heap_request();
    release_empty_heaps();
    request_in_ax();
    in_ax(from_ax() >> 16);
    request_in_cx();
    in_bx(from_ax());
    dpmi_high(5);
    dpmi_low(1);
    dpmi_allocate();
    in_ax_word(from_bx_word());
    in_ax(from_ax() << 16);
    in_ax_word(from_cx_word());
    BACKING(from_ax())->handle[0] = from_di_word();
    BACKING(from_ax())->handle[1] = from_si_word();
}

void allocate_dpmi_result(void)
{
    require_dpmi_address();
    request_in_bx();
    in_dx(from_ax() + 8UL);
    in_bx(from_bx() - 8UL);
    HEAP_SIZE(from_dx()) = from_bx();
    BACKING(from_ax())->dos_selector = 0;
    in_ax(from_dx());
    finish_dpmi_allocation();
}

void allocate_dos_fallback(void)
{
    if (dos_reserve_high_word & 0xfff0)
        dos_reserve_bytes = 0xfffffUL;
}

void allocate_dos_heap(void)
{
    require_dos_size();
    in_bx(dos_reserve_bytes);
    in_bx(from_bx() >> 4);
    in_bl(from_bl() | 1U);
    dos_allocate();
    in_dx(from_ax());
    check_reserve_selector();
    request_in_bx();
    in_bx(from_bx() >> 4);
    dos_allocate();
    in_si(from_ax());
    in_bx(from_ax());
    in_ax(from_dx());
    release_reserve_selector();
    check_heap_selector();
    zero_dpmi_high();
    set_dpmi_low(6);
    segment_base();
    in_ax(from_cx());
    in_ax(from_ax() << 16);
    in_ax_word(from_dx_word());
    in_ax(from_ax() + 8UL);
    request_in_dx();
    *(volatile unsigned long *)(from_ax() - 4UL) = from_si();
    in_dx(from_dx() - 8UL);
    HEAP_SIZE(from_ax()) = from_dx();
    finish_dos_allocation();
}

void allocate_heap_failure(void)
{
    in_ax(0);
}

void discard_heap_request(void)
{
    pop_heap_request();
}

void heap_release_restore(void)
{
    restore_heap_registers();
}

extern unsigned char copy_low_byte(void);
#pragma aux copy_low_byte = value [al] modify exact [];
extern void set_low_byte(unsigned char);
#pragma aux set_low_byte = parm [al] modify exact [];
extern void reject_round_overflow(void);
/* The guard preserves EDX physically; reserve it to keep the size load after the branch. */
#pragma aux reject_round_overflow = "db 72h,40h" /* marker-rel8 +2,+2 */ modify exact [edx];
extern void minimum_size_mask(void);
#pragma aux minimum_size_mask = "cmc" "sbb ecx,ecx" modify exact [ecx];

/* Round the allocation to four bytes and enforce the 12-byte minimum. */
void round_allocation_size(void);
#pragma aux round_allocation_size modify exact [eax ecx edx] aborts;
void round_allocation_size(void)
{
    in_ax(from_ax() + 7UL);
    reject_round_overflow();
    set_low_byte(copy_low_byte() & 0xfc);
    in_dx(12);
    in_ax(from_ax() - from_dx());
    minimum_size_mask();
    in_ax(from_ax() & from_cx());
    in_ax(from_ax() + from_dx());
}

extern unsigned long allocation_from_di(void);
#pragma aux allocation_from_di = value [edi] modify exact [];
extern void require_split_size(void);
#pragma aux require_split_size = "cmp edx,0ch" "db 72h,1eh" /* marker-rel8 +6,+7 */ modify exact [];

/* Update the heap's free cursor and allocation count before splitting. */
void prepare_heap_split(void);
#pragma aux prepare_heap_split modify exact [edx ecx] aborts;
void prepare_heap_split(void)
{
    in_dx(from_dx() - from_ax());
    *(volatile unsigned long *)(from_bx() + 16) = allocation_from_di();
    ++*(volatile unsigned long *)(from_bx() + 24);
    in_cx(*(const volatile unsigned long *)(from_si() + 8));
    require_split_size();
}

extern unsigned long retain_accumulator(unsigned long);
#pragma aux retain_accumulator = "" parm [eax] value [eax] modify exact [eax];

extern void set_allocated_tag(void);
#pragma aux set_allocated_tag = "or dword ptr [esi],1" modify exact [];

void mark_allocated_heap_block(void);
#pragma aux mark_allocated_heap_block modify exact [eax] aborts;
void mark_allocated_heap_block(void)
{
    set_allocated_tag();
    in_ax(retain_accumulator(from_si()) + 4UL);
}

extern unsigned long allocation_from_di(void);
#pragma aux allocation_from_di = value [edi] modify exact [];
extern void allocation_in_di(unsigned long);
#pragma aux allocation_in_di = parm [edi] modify exact [];
extern void require_free_block(void);
#pragma aux require_free_block = "cmp eax,edx" "db 76h,1ah" /* marker-rel8 +3,+4 */ modify exact [];
extern void check_next_free_node(void);
#pragma aux check_next_free_node = "cmp esi,edx" "db 75h,0e7h" /* marker-rel8 -5,-4 */ modify exact [];

/* Scan the circular free list while retaining the largest skipped block. */
void scan_heap_free_block(void);
#pragma aux scan_heap_free_block modify exact [ecx edx esi edi] aborts;
void scan_heap_free_block(void)
{
    in_dx(*(const volatile unsigned long *)from_si());
    require_free_block();
    allocation_in_di(allocation_from_di() - from_dx());
    minimum_size_mask();
    allocation_in_di(allocation_from_di() & from_cx());
    allocation_in_di(allocation_from_di() + from_dx());
    in_dx(from_bx() + 32UL);
    in_si(*(const volatile unsigned long *)(from_si() + 8UL));
    check_next_free_node();
    *(volatile unsigned long *)(from_bx() + 20UL) = allocation_from_di();
}

extern unsigned long retain_allocation_index(unsigned long);
#pragma aux retain_allocation_index = "" parm [edi] value [edi] modify exact [edi];
extern unsigned long retain_heap_link(unsigned long);
#pragma aux retain_heap_link = "" parm [ebx] value [ebx] modify exact [ebx];
extern void finish_heap_split(void);
#pragma aux finish_heap_split = "db 0ebh,15h" /* marker-rel8 +2,+3 */ modify exact [] aborts;

/* Replace the free block with its remainder and relink both neighbors. */
void split_heap_block(void);
#pragma aux split_heap_block modify exact [ebx edi] aborts;
void split_heap_block(void)
{
    allocation_in_di(retain_allocation_index(from_si()) + from_ax());
    *(volatile unsigned long *)(from_bx() + 12UL) = allocation_from_di();
    *(volatile unsigned long *)allocation_from_di() = from_dx();
    *(volatile unsigned long *)from_si() = from_ax();
    in_bx(*(const volatile unsigned long *)(from_si() + 4UL));
    *(volatile unsigned long *)(allocation_from_di() + 4UL) = from_bx();
    *(volatile unsigned long *)(allocation_from_di() + 8UL) = from_cx();
    *(volatile unsigned long *)(from_bx() + 8UL) = allocation_from_di();
    in_bx(retain_heap_link(from_cx()));
    *(volatile unsigned long *)(from_bx() + 4UL) = allocation_from_di();
    finish_heap_split();
}

extern unsigned long retain_heap_source(unsigned long);
#pragma aux retain_heap_source = "" parm [esi] value [esi] modify exact [esi];

/* Unlink a free block consumed in full and advance the heap cursor. */
void unlink_allocated_heap_block(void);
#pragma aux unlink_allocated_heap_block modify exact [eax ebx esi edi] aborts;
void unlink_allocated_heap_block(void)
{
    --*(volatile unsigned long *)(from_bx() + 28UL);
    in_ax(retain_accumulator(from_si()));
    allocation_in_di(retain_allocation_index(from_cx()));
    in_si(retain_heap_source(*(const volatile unsigned long *)(from_si() + 4UL)));
    *(volatile unsigned long *)(from_si() + 8UL) = allocation_from_di();
    *(volatile unsigned long *)(allocation_from_di() + 4UL) = from_si();
    *(volatile unsigned long *)(from_bx() + 12UL) = from_si();
    in_si(from_ax());
}

extern void require_heap_capacity(void);
#pragma aux require_heap_capacity = "cmp eax,[ebx+14h]" "db 77h,2bh" /* marker-rel8 +5,+6 */ modify exact [];
extern void select_cached_cursor(void);
#pragma aux select_cached_cursor = "cmp eax,edi" "db 77h,05h" /* marker-rel8 +2,+3 */ modify exact [];

/* Start at the cached free cursor when the largest block can satisfy the request. */
void select_heap_free_cursor(void);
#pragma aux select_heap_free_cursor modify exact [esi edi] aborts;
void select_heap_free_cursor(void)
{
    require_heap_capacity();
    in_si(*(const volatile unsigned long *)(from_bx() + 12UL));
    allocation_in_di(*(const volatile unsigned long *)(from_bx() + 16UL));
    select_cached_cursor();
    in_si(*(const volatile unsigned long *)(from_bx() + 40UL));
    {
        unsigned long skipped = allocation_from_di();
        allocation_in_di(skipped - skipped);
    }
}

/* Update the cached free block and largest size after insertion or coalescing. */
void update_free_heap_counters(unsigned long size);
#pragma aux update_free_heap_counters parm [ecx] modify exact [] aborts;
void update_free_heap_counters(unsigned long size)
{
    --*(volatile unsigned long *)(from_bx() + 24UL);
    if (from_si() < *(const volatile unsigned long *)(from_bx() + 12UL)) {
        if (size > *(const volatile unsigned long *)(from_bx() + 16UL))
            *(volatile unsigned long *)(from_bx() + 16UL) = size;
    }
    if (size > *(const volatile unsigned long *)(from_bx() + 20UL))
        *(volatile unsigned long *)(from_bx() + 20UL) = size;
}

/* Insert the released block between its two free-list neighbors. */
void insert_free_heap_block(void);
#pragma aux insert_free_heap_block modify exact [edi] aborts;
void insert_free_heap_block(void)
{
    ++*(volatile unsigned long *)(from_bx() + 28UL);
    *(volatile unsigned long *)(from_si() + 8UL) = from_dx();
    *(volatile unsigned long *)(from_si() + 4UL) = allocation_from_di();
    *(volatile unsigned long *)(allocation_from_di() + 8UL) = from_si();
    allocation_in_di(retain_allocation_index(from_dx()));
    *(volatile unsigned long *)(allocation_from_di() + 4UL) = from_si();
}

extern void exchange_free_neighbors(void);
#pragma aux exchange_free_neighbors = "xchg edx,edi" modify exact [edx edi];
extern void require_adjacent_free_block(unsigned long, unsigned long);
#pragma aux require_adjacent_free_block = "cmp eax,esi" "db 75h,10h" /* marker-rel8 +4,+5 */ parm [eax] [esi] modify exact [];
extern void check_free_cursor(unsigned long);
#pragma aux check_free_cursor = "cmp esi,[ebx+0ch]" "db 75h,03h" /* marker-rel8 +2,+3 */ parm [esi] modify exact [];
extern void finish_free_merge(void);
#pragma aux finish_free_merge = "db 0ebh,11h" /* marker-rel8 +3,+4 */ modify exact [] aborts;

/* Coalesce with the preceding free block when their addresses meet. */
void merge_previous_free_block(void);
#pragma aux merge_previous_free_block modify exact [eax ecx edx esi edi] aborts;
void merge_previous_free_block(void)
{
    in_dx(*(const volatile unsigned long *)(allocation_from_di() + 4UL));
    in_cx(*(const volatile unsigned long *)from_si());
    exchange_free_neighbors();
    in_ax(retain_accumulator(allocation_from_di()) +
          *(const volatile unsigned long *)allocation_from_di());
    require_adjacent_free_block(from_ax(), from_si());
    in_cx(from_cx() + *(const volatile unsigned long *)allocation_from_di());
    *(volatile unsigned long *)allocation_from_di() = from_cx();
    check_free_cursor(from_si());
    *(volatile unsigned long *)(from_bx() + 12UL) = allocation_from_di();
    in_si(allocation_from_di());
    finish_free_merge();
}

extern void require_list_scan(void);
#pragma aux require_list_scan = "cmp eax,ecx" "db 73h,25h" /* marker-rel8 +5,+6 */ modify exact [];
extern unsigned long retain_heap_count(unsigned long);
#pragma aux retain_heap_count = "" parm [ecx] value [ecx] modify exact [ecx];

/* Estimate whether walking physical blocks is cheaper than the free list. */
void estimate_heap_scan(void);
#pragma aux estimate_heap_scan modify exact [eax ecx edx] aborts;
void estimate_heap_scan(void)
{
    unsigned long count = retain_accumulator(*(const volatile unsigned long *)(from_bx() + 24UL));
    unsigned long divisor = retain_heap_count(*(const volatile unsigned long *)(from_bx() + 28UL) + 1UL);
    in_ax(count / divisor);
    in_cx(from_cx() - 1UL);
    require_list_scan();
}

/* Choose the first free-list cursor at or above the released block. */
void select_free_list_cursor(unsigned long block);
#pragma aux select_free_list_cursor parm [esi] modify exact [edi] aborts;
void select_free_list_cursor(unsigned long block)
{
    unsigned long cursor = retain_allocation_index(*(const volatile unsigned long *)(from_bx() + 12UL));
    if (block < cursor)
        allocation_in_di(retain_allocation_index(*(const volatile unsigned long *)(from_bx() + 40UL)));
}

/* Advance in groups of three through the sorted free list. */
void scan_free_list_cursor(unsigned long block);
#pragma aux scan_free_list_cursor parm [esi] modify exact [edi] aborts;
void scan_free_list_cursor(unsigned long block)
{
    unsigned long cursor = allocation_from_di();
check:
    if (block < cursor)
        goto done;
    cursor = retain_allocation_index(*(const volatile unsigned long *)(cursor + 8UL));
    if (block < cursor)
        goto done;
    cursor = retain_allocation_index(*(const volatile unsigned long *)(cursor + 8UL));
    if (block < cursor)
        goto done;
    cursor = retain_allocation_index(*(const volatile unsigned long *)(cursor + 8UL));
    goto check;
done:
    ;
}

extern void save_heap_link(void);
#pragma aux save_heap_link = "push ebx" modify exact [];
extern void restore_heap_link(void);
#pragma aux restore_heap_link = "pop ebx" modify exact [ebx];
extern void resume_free_scan(void);
#pragma aux resume_free_scan = "db 0ebh,7ch" /* marker-rel8 +12,+13 widen */ modify exact [] aborts;

/* Coalesce the following free block, then remove its list node. */
void merge_next_free_block(unsigned long size, unsigned long next);
#pragma aux merge_next_free_block parm [eax] [edi] modify exact [eax ebx edi] aborts;
void merge_next_free_block(unsigned long size, unsigned long next)
{
    if (next == *(const volatile unsigned long *)(from_bx() + 12UL))
        *(volatile unsigned long *)(from_bx() + 12UL) = from_si();
    size = retain_accumulator(size + *(const volatile unsigned long *)next);
    *(volatile unsigned long *)from_si() = size;
    save_heap_link();
    in_bx(*(const volatile unsigned long *)(next + 4UL));
    allocation_in_di(retain_allocation_index(*(const volatile unsigned long *)(next + 8UL)));
    *(volatile unsigned long *)(from_bx() + 8UL) = allocation_from_di();
    *(volatile unsigned long *)(allocation_from_di() + 4UL) = from_bx();
    restore_heap_link();
    --*(volatile unsigned long *)(from_bx() + 28UL);
    resume_free_scan();
}

/* Reserve EDI across the guard so the successor calculation stays after it. */
extern void require_allocated_tag(void);
#pragma aux require_allocated_tag = "test al,1" "db 74h,0e6h" /* marker-rel8 -7,-6 */ modify exact [edi];
extern void check_following_free(void);
#pragma aux check_following_free = "test dword ptr [edi],1" "db 75h,1fh" /* marker-rel8 +8,+9 */ modify exact [];

/* Recover the block tag and locate its physical successor. */
void inspect_released_block(unsigned long address);
#pragma aux inspect_released_block parm [eax] modify exact [eax esi edi] aborts;
void inspect_released_block(unsigned long address)
{
    in_si(retain_heap_source(address));
    in_si(retain_heap_source(from_si()) - 4UL);
    in_ax(*(const volatile unsigned long *)from_si());
    require_allocated_tag();
    set_low_byte(copy_low_byte() & 0xfe);
    allocation_in_di(retain_allocation_index(from_si()));
    allocation_in_di(retain_allocation_index(allocation_from_di()) + from_ax());
    check_following_free();
}

extern unsigned char free_tag_low_byte(void);
#pragma aux free_tag_low_byte = value [dl] modify exact [];
extern void set_free_tag_low_byte(unsigned char);
#pragma aux set_free_tag_low_byte = parm [dl] modify exact [];
extern void stop_at_free_tag(void);
#pragma aux stop_at_free_tag = "test dl,1" "db 74h,2eh" /* marker-rel8 +10,+11 */ modify exact [];

/* Walk physical blocks when the allocation count makes that scan cheaper. */
void scan_physical_free_blocks(unsigned long count);
#pragma aux scan_physical_free_blocks parm [eax] modify exact [eax edx edi] aborts;
void scan_physical_free_blocks(unsigned long count)
{
    allocation_in_di(retain_allocation_index(from_si()));
    allocation_in_di(retain_allocation_index(allocation_from_di()) +
                     *(const volatile unsigned long *)from_si());
    do {
        in_dx(*(const volatile unsigned long *)allocation_from_di());
        stop_at_free_tag();
        if (from_dx() == ~0UL)
            break;
        set_free_tag_low_byte(free_tag_low_byte() & 0xfe);
        allocation_in_di(retain_allocation_index(allocation_from_di()) + from_dx());
    } while (--count);
}

extern void check_previous_free_limit(unsigned long, unsigned long);
#pragma aux check_previous_free_limit = "cmp esi,[edi+4]" "db 77h,6eh" /* marker-rel8 +14,+15 widen-jcc */ parm [esi] [edi] modify exact [];
extern void check_first_free_limit(unsigned long, unsigned long);
#pragma aux check_first_free_limit = "cmp esi,edi" "db 72h,67h" /* marker-rel8 +13,+14 widen-jcc */ parm [esi] [edi] modify exact [];
extern void skip_free_scan_estimate(void);
#pragma aux skip_free_scan_estimate = "db 0ebh,0fh" /* marker-rel8 +2,+3 */ modify exact [] aborts;
extern void check_next_free_limit(unsigned long, unsigned long);
#pragma aux check_next_free_limit = "cmp esi,edi" "db 72h,5eh" /* marker-rel8 +12,+13 widen-jcc */ parm [esi] [edi] modify exact [];
extern void check_last_free_limit(unsigned long);
#pragma aux check_last_free_limit = "cmp esi,[ebx+24h]" "db 77h,56h" /* marker-rel8 +10,+11 */ parm [esi] modify exact [];

/* Choose the insertion point or continue to the scan cost estimate. */
void find_free_insert_position(unsigned long tag, unsigned long block);
#pragma aux find_free_insert_position parm [eax] [esi] modify exact [edi] aborts;
void find_free_insert_position(unsigned long tag, unsigned long block)
{
    *(volatile unsigned long *)from_si() = from_ax();
    allocation_in_di(retain_allocation_index(*(const volatile unsigned long *)(from_bx() + 12UL)));
    if (from_si() < allocation_from_di()) {
        check_previous_free_limit(from_si(), allocation_from_di());
        allocation_in_di(retain_allocation_index(*(const volatile unsigned long *)(from_bx() + 40UL)));
        check_first_free_limit(from_si(), allocation_from_di());
        skip_free_scan_estimate();
    }
    allocation_in_di(retain_allocation_index(*(const volatile unsigned long *)(allocation_from_di() + 8UL)));
    check_next_free_limit(from_si(), allocation_from_di());
    allocation_in_di(retain_allocation_index(from_bx() + 32UL));
    check_last_free_limit(from_si());
}

extern volatile unsigned long largest_prior_free_block;

/* Advance the region cursor and remember the largest free block seen. */
void update_largest_heap_free(void);
#pragma aux update_largest_heap_free modify exact [eax ecx edx] aborts;
void update_largest_heap_free(void)
{
    in_ax(retain_accumulator(largest_prior_free_block));
    in_dx(*(const volatile unsigned long *)(from_cx() + 20UL));
    if (from_dx() > from_ax())
        largest_prior_free_block = from_dx();
    in_cx(*(const volatile unsigned long *)(from_cx() + 8UL));
}

/* Enforce the minimum size used by the near-heap search. */
void select_minimum_heap_size(void);
#pragma aux select_minimum_heap_size modify exact [eax] aborts;
void select_minimum_heap_size(void)
{
    in_ax(allocation_from_di());
    if (allocation_from_di() < 12UL)
        in_ax(12UL);
}

extern volatile unsigned long near_heap_head, near_heap_rover;

/* Restart at the head when the cached region cannot serve the request. */
void select_near_heap_region(void);
#pragma aux select_near_heap_region modify exact [ecx] aborts;
void select_near_heap_region(void)
{
    if (from_ax() <= largest_prior_free_block)
        in_cx(0);
    else
        in_cx(near_heap_rover);
    if (!from_cx()) {
        largest_prior_free_block = from_cx();
        in_cx(near_heap_head);
    }
}

extern unsigned long heap_frame(void);
#pragma aux heap_frame = value [ebp] modify exact [];
extern void in_bx(unsigned long);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned long heap_data_selector(void);
#pragma aux heap_data_selector = 0x8c 0xda value [edx] modify exact [edx];
extern unsigned long allocate_heap_region(unsigned long, unsigned long, unsigned long);
#pragma aux allocate_heap_region "__MemAllocator" parm [eax] [ebx] [edx] value [eax] modify exact [eax];

/* Try the current region with its data selector and requested size. */
void try_near_heap_region(void);
#pragma aux try_near_heap_region modify exact [eax ebx edx] aborts;
void try_near_heap_region(void)
{
    in_dx(heap_data_selector());
    in_ax(heap_frame());
    near_heap_rover = from_cx();
    in_dx(from_dx() & 0xffffUL);
    in_ax(from_si());
    in_bx(from_cx());
    in_bx(allocate_heap_region(from_ax(), from_bx(), from_dx()));
}

extern volatile unsigned char near_heap_clean;
extern unsigned char high_heap_byte(void);
#pragma aux high_heap_byte = value [ch] modify exact [];
extern void set_high_heap_byte(unsigned char);
#pragma aux set_high_heap_byte = parm [ch] modify exact [];

/* Mark the heap dirty and return the allocation result. */
void finish_heap_search(void);
#pragma aux finish_heap_search modify exact [eax ecx] aborts;
void finish_heap_search(void)
{
    set_high_heap_byte(0);
    in_ax(from_bx());
    near_heap_clean = high_heap_byte();
}

extern unsigned short heap_low_word(void);
#pragma aux heap_low_word = value [di] modify exact [];
extern void set_heap_low_word(unsigned short);
#pragma aux set_heap_low_word = parm [di] modify exact [];

/* Align the request while preserving the upper half of the register. */
void align_heap_request(void);
#pragma aux align_heap_request modify exact [edi] aborts;
void align_heap_request(void)
{
    allocation_in_di(retain_allocation_index(from_si() + 3UL));
    set_heap_low_word(heap_low_word() & ~3U);
}

extern void set_high_accumulator_byte(unsigned char);
#pragma aux set_high_accumulator_byte = parm [ah] modify exact [];

/* Clear the retry flag and the pending allocation result. */
void clear_heap_search_state(void);
#pragma aux clear_heap_search_state modify exact [eax ebx] aborts;
void clear_heap_search_state(void)
{
    set_high_accumulator_byte(0);
    in_bx(0);
}

/* Reject zero requests and sizes that would overflow the heap header. */
void validate_heap_request(unsigned long size);
#pragma aux validate_heap_request parm [eax] modify exact [eax esi] aborts;
void validate_heap_request(unsigned long size)
{
    in_si(size);
    if (!from_ax() || from_ax() > ~43UL)
        in_ax(0);
}
