typedef struct Region Region;
struct Region { unsigned size; Region *previous, *next; unsigned reserved[4]; };
extern Region *near_heap_head;
extern void set_region(Region *);
#pragma aux set_region = parm [edx] modify exact [];
extern Region *current_region(void);
#pragma aux current_region = value [edx] modify exact [];
extern void load_next(Region *);
#pragma aux load_next = "mov ebp,[edx+8]" parm [edx] modify exact [];
extern Region *next_from_bp(void);
#pragma aux next_from_bp = value [ebp] modify exact [];
extern unsigned base(void);
#pragma aux base = value [ebx] modify exact [];
extern void in_bx(unsigned);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned ax(void);
#pragma aux ax = value [eax] modify exact [];
extern void in_ax(unsigned);
#pragma aux in_ax = parm [eax] modify exact [];
extern unsigned cx(void);
#pragma aux cx = value [ecx] modify exact [];
extern void in_cx(unsigned);
#pragma aux in_cx = parm [ecx] modify exact [];
extern unsigned si(void);
#pragma aux si = value [esi] modify exact [];
extern void in_si(unsigned);
#pragma aux in_si = parm [esi] modify exact [];
extern void save_ax(void);
#pragma aux save_ax = "mov [esp],eax" modify exact [];
extern void save_si(void);
#pragma aux save_si = "mov [esp],esi" modify exact [];
extern unsigned stack_si(void);
#pragma aux stack_si = "mov esi,[esp]" value [esi] modify exact [esi];
extern unsigned stack_bp(void);
#pragma aux stack_bp = "mov ebp,[esp]" value [ebp] modify exact [];
extern unsigned stack_ax(void);
#pragma aux stack_ax = "mov eax,[esp]" value [eax] modify exact [eax];
extern Region *link_and_initialize_heap(Region *);
#pragma aux link_and_initialize_heap parm [eax] value [eax] modify exact [eax];
extern void free(void *);
#pragma aux free parm [eax] modify exact [eax];
extern void fail_heap_growth(void);
#pragma aux fail_heap_growth modify exact [] aborts;

void region_checks(void);
#pragma aux region_checks modify exact [eax ebx ecx edx esi] aborts;
void region_checks(void)
{
    set_region(near_heap_head);
    save_ax();
    goto check_region;
inspect:
    load_next(current_region());
    if (!next_from_bp()) goto contiguous;
    if ((unsigned)current_region() <= base() && base() < (unsigned)next_from_bp())
        goto contiguous;
    set_region(((volatile Region *)current_region())->next);
check_region:
    if (current_region()) goto inspect;
contiguous:
    if (!current_region()) goto create;
    in_ax(current_region()->size);
    in_cx(base() - 4);
    in_ax(ax() + (unsigned)current_region());
    if (cx() != ax()) goto create;
    stack_si();
    in_si(si() + 4);
    save_si();
    ((volatile Region *)current_region())->size += si();
    stack_bp();
    in_cx(ax() + (unsigned)next_from_bp());
    in_bx(ax());
    *(volatile unsigned *)cx() = ~0U;
    goto release;
create:
    if (stack_ax() < 0x38) fail_heap_growth();
    *(volatile unsigned *)base() = ax();
    in_ax(base());
    set_region((Region *)base());
    link_and_initialize_heap((Region *)ax());
    in_bx(ax());
    in_ax(*(volatile unsigned *)ax());
    save_ax();
release:
    stack_ax();
    *(volatile unsigned *)base() = ax() | 1;
    ++((volatile Region *)current_region())->reserved[3];
    in_ax(base() + 4);
    ((volatile Region *)current_region())->reserved[2] = ~0U;
    free((void *)ax());
    in_ax(1);
}



