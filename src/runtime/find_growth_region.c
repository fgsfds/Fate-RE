/* Scan the near-heap list in the caller's saved register frame.
 * EDX is the current region and EBX the new segment base. The shared
 * frame owns EBP and restores it after this fall-through fragment.
 */
typedef struct Region Region;
struct Region { unsigned size; Region *previous, *next; };
extern Region *near_heap_head;

extern void load_next(Region *);
#pragma aux load_next = "mov ebp,[edx+8]" parm [edx] modify exact [];
extern Region *next_from_bp(void);
#pragma aux next_from_bp = value [ebp] modify exact [];
extern Region *current_region(void);
#pragma aux current_region = value [edx] modify exact [];
extern unsigned growth_base(void);
#pragma aux growth_base = value [ebx] modify exact [];
extern void set_region(Region *);
#pragma aux set_region = parm [edx] modify exact [];
extern void save_span(void);
#pragma aux save_span = "mov [esp],eax" modify exact [];

void find_growth_region(void);
#pragma aux find_growth_region modify exact [edx] aborts;
void find_growth_region(void)
{
    set_region(near_heap_head);
    save_span();
    goto check_region;
inspect_region:
    load_next(current_region());
    if (!next_from_bp())
        return;
    if ((unsigned)current_region() <= growth_base() && growth_base() < (unsigned)next_from_bp())
        return;
    set_region(((volatile Region *)current_region())->next);
check_region:
    if (current_region())
        goto inspect_region;
}
