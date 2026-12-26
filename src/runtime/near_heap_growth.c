/* Near heaps use a 44-byte header, a block chain, and a trailing sentinel.
   The high-memory allocator places its DPMI handle before the heap. */
typedef unsigned char Byte;
typedef struct Block Block;
typedef struct Heap Heap;
struct Block {
    unsigned size;
    Block *prev, *next;
};
struct Heap {
    unsigned size;
    Heap *prev, *next;
    Block *rover;
    unsigned before_rover, largest, allocated, available;
    Block free;
};
typedef struct {
    unsigned handle, selector;
} Backing;

extern Heap *__MiniHeapRover, *__nheapbeg;
extern unsigned __heap_enabled, _curbrk, _amblksiz, __minreal;
extern Byte _Extender, _ExtenderSubtype, _X32VM;
extern void nfree(void *);
#pragma aux nfree "_nfree_" modify exact [eax];
extern unsigned __brk(unsigned);
#pragma aux __brk modify exact [eax];

#define PHARLAP (_Extender >= 2 && _Extender <= 8)
#define SEPARATE ((_Extender == 1 && _ExtenderSubtype == 0) || _Extender == 9)
#define PAGE_MASK 4095U
#define PAGE_DOWN(n) (page_part((n) & ~0xf00U) & ~0xffU)
#define TAG sizeof(unsigned)
#define USER(p) ((Byte *)(p) + TAG)

/* DOS and DPMI service interfaces. The page allocator returns a linear
   address in BX:CX and the handle in SI:DI. The carry flag signals
   failure. Save the handle before returning the backing header. */
extern void dpmi_free(unsigned short, unsigned short);
#pragma aux dpmi_free = "mov ah,5" "mov al,2" "int 31h" \
    parm caller [si] [di] modify exact [eax esi edi];
extern int dos_free(unsigned);
#pragma aux dos_free = "push es" "mov es,ax" "mov ah,49h" "int 21h" \
    "rcl eax,1" "ror eax,1" "pop es" parm caller [eax] value [eax];
extern int dos_alloc(unsigned);
#pragma aux dos_alloc = "mov ah,48h" "int 21h" "rcl eax,1" "ror eax,1" \
    parm caller [ebx] value [eax];
extern Backing *dpmi_alloc(unsigned short, unsigned short);
#pragma aux dpmi_alloc = "mov ah,5" "mov al,1" "int 31h" "sbb eax,eax" "inc eax" \
    "jz short failed" "mov ax,bx" "shl eax,16" "mov ax,cx" \
    "mov [eax],di" "mov [eax+2],si" "failed:" \
    parm caller [bx] [cx] value [eax] modify exact [eax ebx ecx edi esi];
extern Backing *dpmi_resize(Backing *, unsigned short, unsigned short);
#pragma aux dpmi_resize = "mov di,[eax]" "mov si,[eax+2]" "mov ah,5" "mov al,3" \
    "int 31h" "sbb eax,eax" "inc eax" "jz short failed" "mov ax,bx" "shl eax,16" \
    "mov ax,cx" "mov [eax],di" "mov [eax+2],si" "failed:" \
    parm caller [eax] [bx] [cx] value [eax] modify exact [eax ebx ecx edi esi];
/* 8c d8 reads DS without the extra operand-size prefix emitted for AX. */
extern unsigned ds_limit(void);
#pragma aux ds_limit = "xor eax,eax" "db 8ch,0d8h" "lsl eax,ax" \
    value [eax] modify exact [eax];
extern Backing *segment_address(unsigned short);
#pragma aux segment_address = "mov ah,0" "mov al,6" "int 31h" "mov eax,ecx" \
    "shl eax,16" "mov ax,dx" parm caller [bx] value [eax] modify exact [eax ebx ecx edx];
extern Heap *builder_alloc(unsigned);
#pragma aux builder_alloc = "mov eax,80004800h" "int 21h" "sbb ebx,ebx" \
    "not ebx" "and eax,ebx" parm [ebx] value [eax] modify exact [eax ebx];

/* Empty Watcom auxiliaries express register choices without emitting
   instructions. The DPMI size halves, split position and last tag are
   still calculated in C. Keep EDI live across the heap search so the
   compiler uses the same saved registers and shared epilogues. */
extern unsigned high_word(unsigned);
#pragma aux high_word = "" parm [eax] value [eax] modify exact [];

extern Heap *hold_allocation(Heap *);
#pragma aux hold_allocation = "" parm [ebx] value [ebx] modify exact [];

extern unsigned page_part(unsigned);
#pragma aux page_part = "" parm [edx] value [edx] modify exact [];

extern Block *split_position(Block *);
#pragma aux split_position = "" parm [ecx] value [ecx] modify exact [];

extern void heap_scan_registers(void);
#pragma aux heap_scan_registers = "" parm nomemory modify exact nomemory [ecx];

extern unsigned split_size(unsigned, Block *);
#pragma aux split_size = "" parm [edx] [ecx] value [edx] modify exact nomemory [];

extern unsigned *tag_addr(unsigned *);
#pragma aux tag_addr = "" parm [ecx] value [ecx] modify exact [];

extern Block *main_block(Block *);
#pragma aux main_block = "" parm [ebx] value [ebx] modify exact [];

extern void tag_registers(void);
#pragma aux tag_registers = "" parm nomemory modify exact nomemory [ebx ecx esi];

extern unsigned growth_size(unsigned);
#pragma aux growth_size = parm [esi] value [esi] modify exact [];

extern unsigned caller_di(void);
#pragma aux caller_di = value [edi] modify exact [];
extern void preserve_di(unsigned);
#pragma aux preserve_di = parm [edi] modify exact [];

static int __AdjustAmount(unsigned *request);
static Block *__LinkUpNewMHeap(Heap *heap);

static void __unlink(Heap *heap)
{
    Heap *prev, *next;
    if (__MiniHeapRover == heap)
        __MiniHeapRover = heap->next;
    if (__nheapbeg == heap)
        __nheapbeg = heap->next;
    prev = heap->prev;
    next = heap->next;
    if (prev)
        prev->next = next;
    if (next)
        next->prev = prev;
}

void __FreeDPMIBlocks(void)
{
    Heap *heap = __nheapbeg;
    while (heap) {
        if (heap->free.prev->size + sizeof(Heap) == heap->size) {
            Backing *src = (Backing *)heap - 1;
            Heap *next = heap->next;
            __unlink(heap);
            heap = next;
            if (src->selector == 0)
                dpmi_free(high_word(src->handle >> 16), (unsigned short)src->handle);
            else
                dos_free(src->selector);
        } else {
            heap = heap->next;
        }
    }
}

void *__ReAllocDPMIBlock(Block *block, unsigned request)
{
    Heap *heap;
    Backing *mem;
    Block *first, *rest;
    unsigned bytes, rounded;

    __FreeDPMIBlocks();
    for (heap = __nheapbeg; heap; heap = heap->next) {
        heap_scan_registers();
        if ((unsigned)heap > (unsigned)block)
            break;
        if ((Block *)(heap + 1) != block || heap->allocated != 1)
            continue;
        __unlink(heap);
        mem = (Backing *)heap - 1;
        if (mem->selector)
            return 0;
        /* Only the sole block of a DPMI heap can be resized this way.
           Include the backing header and the end tag in the request. */
        bytes = heap->size + sizeof(Backing) + TAG;
        bytes += request - (block->size - TAG);
        rounded = PAGE_DOWN(bytes + PAGE_MASK);
        mem = dpmi_resize(mem, rounded >> 16, rounded);
        if (!mem)
            return 0;
        heap = (Heap *)(mem + 1);
        mem->selector = 0;
        heap->size = rounded - sizeof(Backing) - TAG;
        first = __LinkUpNewMHeap(heap);
        heap->allocated = 1;
        request = (request + 1) & ~1U;
        bytes = split_size(first->size - request, first);
        first = split_position(first);
        /* Pass a usable tail through the ordinary free-list path. */
        if (bytes >= sizeof(Block)) {
            first->size = request | 1;
            rest = (Block *)((Byte *)first + request);
            rest->size = bytes | 1;
            ++heap->allocated;
            heap->largest = ~0U;
            nfree(USER(rest));
        } else {
            first->size |= 1;
        }
        return first;
    }
    return 0;
}

static Block *__LinkUpNewMHeap(Heap *heap)
{
    Heap *prev = 0, *next;
    unsigned bytes;
    for (next = __nheapbeg; next; next = next->next) {
        if ((unsigned)heap < (unsigned)next)
            break;
        prev = next;
    }
    heap->prev = prev;
    heap->next = next;
    if (prev)
        prev->next = heap;
    else
        __nheapbeg = heap;
    if (next)
        next->prev = heap;

    bytes = heap->size - sizeof(Heap);
    /* The free-list anchor initially points to itself. */
    heap->free.size = 0;
    heap->free.prev = &heap->free;
    heap->free.next = &heap->free;
    heap->rover = &heap->free;
    heap->before_rover = 0;
    heap->allocated = 0;
    heap->available = 0;
    ++heap;
    ((Block *)heap)->size = bytes;
    *(unsigned *)((Byte *)heap + bytes) = ~0U;
    return (Block *)heap;
}

unsigned __LastFree(void)
{
    Block *last;
    unsigned end;
    if (!__nheapbeg)
        return 0;
    last = __nheapbeg->free.prev;
    end = (unsigned)last + last->size + TAG;
    if (PHARLAP && !_X32VM)
        _curbrk = ds_limit() + 1;
    if (end == _curbrk)
        return last->size;
    return 0;
}

/* If the extender cannot allocate high memory, try one DOS segment
   after protecting the requested low-memory reserve. */
static Heap *RationalAlloc(unsigned bytes)
{
    Backing *mem;
    Heap *heap;
    int reserve, segment;
    __FreeDPMIBlocks();
    mem = dpmi_alloc(high_word(bytes >> 16), bytes);
    if (mem) {
        heap = (Heap *)(mem + 1);
        heap->size = bytes - sizeof(Backing);
        mem->selector = 0;
        return heap;
    }
    if (__minreal & 0xfff00000UL)
        __minreal = 0xfffff;
    if (bytes <= 0x10000) {
        reserve = dos_alloc((__minreal >> 4) | 1);
        if (reserve >= 0) {
            segment = dos_alloc(bytes >> 4);
            dos_free(reserve);
            if (segment >= 0) {
                mem = segment_address(segment);
                mem->selector = segment;
                heap = (Heap *)(mem + 1);
                heap->size = bytes - sizeof(Backing);
                return heap;
            }
        }
    }
    return 0;
}

static int __CreateNewNHeap(unsigned amount)
{
    Heap *heap;
    Block *first;

    if (!__heap_enabled)
        return 0;
    if (_curbrk == ~1U)
        return 0;
    if (!__AdjustAmount(&amount))
        return 0;
    if (_Extender == 1) {
        heap = RationalAlloc(amount);
        hold_allocation(heap);
        if (heap)
            amount = heap->size;
    } else {
        heap = builder_alloc(amount);
        amount -= TAG;
    }
    if (!heap)
        return 0;
    if (amount - TAG > amount)
        return 0;
    amount -= TAG;
    if (amount < sizeof(Heap) + sizeof(Block))
        return 0;
    heap->size = amount;
    first = __LinkUpNewMHeap(heap);
    amount = first->size;
    first->size = amount | 1;
    ++heap->allocated;
    heap->largest = ~0U;
    nfree(USER(first));
    return 1;
}

int __ExpandDGROUP(unsigned amount)
{
    Heap *heap;
    Block *first;
    unsigned next, base, saved, old;

    saved = caller_di();
    if (SEPARATE)
        return __CreateNewNHeap(amount);
    if (!__heap_enabled)
        return 0;
    if (_curbrk == ~1U)
        return 0;
    if (!__AdjustAmount(&amount))
        return 0;
    if (PHARLAP && !_X32VM)
        _curbrk = ds_limit() + 1;
    next = amount + _curbrk;
    if (next < _curbrk)
        next = ~1U;
    old = __brk(next);
    if (old == ~0U)
        return 0;
    base = old;
    if (base > ~7U)
        return 0;
    if (next <= base)
        return 0;
    {
        unsigned span = next - base;
        unsigned usable = span - TAG;
        /* Preserve the gross size until the sentinel fits. */
        amount = span;
        if (usable > span)
            return 0;
        amount = usable;
    }
    for (heap = __nheapbeg; heap; heap = heap->next) {
        if (!heap->next)
            break;
        if ((unsigned)heap <= base && base < (unsigned)heap->next)
            break;
    }
    /* A contiguous extension reuses the end tag of the preceding heap. */
    if (heap && base - TAG == (unsigned)heap + heap->size) {
        unsigned *end;
        base = (unsigned)heap + heap->size;
        amount = growth_size(amount + TAG);
        heap->size += amount;
        {
            unsigned current = amount;
            tag_registers();
            end = tag_addr((unsigned *)(base + current));
        }
        first = main_block((Block *)base);
        *end = ~0U;
    } else {
        if (amount < sizeof(Heap) + sizeof(Block))
            return 0;
        heap = (Heap *)base;
        heap->size = amount;
        first = __LinkUpNewMHeap(heap);
        amount = first->size;
    }
    preserve_di(saved);
    first->size = amount | 1;
    ++((volatile Heap *)heap)->allocated;
    heap->largest = ~0U;
    nfree(USER(first));
    return 1;
}

static int __AdjustAmount(unsigned *request)
{
    unsigned amount = (*request + 3) & ~3U;
    if (!amount)
        return 0;
    if (SEPARATE)
        amount += sizeof(Backing);
    else
        amount -= __LastFree();
    *request = amount;
    amount += TAG + sizeof(Block) + sizeof(Heap);
    if (amount < *request)
        return 0;
    if (amount < _amblksiz)
        amount = _amblksiz & ~1U;
    *request = amount;
    amount += PAGE_MASK;
    if (amount < *request)
        return 0;
    amount = PAGE_DOWN(amount);
    *request = amount;
    return amount != 0;
}
