/* Resolve the scan, stage the original frame fields, and classify occluders.
 * The predicates set the original flags for the retained branch instructions. */
typedef struct {
    long ceiling, floor, sector;
    void *front;
    unsigned long occluder;
} MaskFrame;
extern long scan_in_ebp(void);
#pragma aux scan_in_ebp = "" value [ebp] modify exact [];
extern int wallfront(long, long);
#pragma aux wallfront parm [eax] [edx] value [eax] modify exact [eax ecx edx];
extern void frame_bounds(volatile MaskFrame *);
#pragma aux frame_bounds = "" parm [edi] modify exact [];
extern long to_eax(long);
#pragma aux to_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long to_edx(unsigned long);
#pragma aux to_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long to_esi(unsigned long);
#pragma aux to_esi = "" parm [esi] value [esi] modify exact [];
extern long to_edi(long);
#pragma aux to_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long to_ecx(unsigned long);
#pragma aux to_ecx = "" parm [ecx] value [ecx] modify exact [];
extern void merge_inputs(unsigned long, unsigned long);
#pragma aux merge_inputs = "" parm [esi] [ecx] modify exact [];
extern void reject_inputs(long);
#pragma aux reject_inputs = "" parm [edi] modify exact [];
extern volatile unsigned char occluder_kind[];

#pragma aux reject_not_in_front parm [esi] value [eax];
int reject_not_in_front(long other)
{
    long scan = to_edx(scan_in_ebp());
    long candidate = to_eax(other);
    return wallfront(candidate, scan) != 0;
}

#pragma aux current_scan_bytes value [edx];
unsigned long current_scan_bytes(void)
{
    unsigned long scan = to_edx(scan_in_ebp());
    return scan * 4UL;
}

extern unsigned char kind_in_dl(void);
#pragma aux kind_in_dl = "" value [dl] modify exact [];

#pragma aux skip_profile parm [ecx] value [eax];
int skip_profile(long right)
{
    long endpoint = to_edi(right);
    reject_inputs(endpoint);
    return kind_in_dl() < 1U;
}

#pragma aux is_upper_profile value [eax];
int is_upper_profile(void)
{
    return kind_in_dl() <= 1U;
}

#pragma aux is_lower_profile value [eax];
int is_lower_profile(void)
{
    return kind_in_dl() == 2U;
}

#pragma aux is_zero_profile value [eax];
int is_zero_profile(void)
{
    return kind_in_dl() == 0U;
}

#pragma aux intersection_nonempty parm [eax] [ecx] value [eax];
int intersection_nonempty(long left, long right)
{
    return left <= right;
}

#pragma aux load_clip_kind parm [eax] value [dl];
unsigned char load_clip_kind(unsigned long slot)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.occluder = slot;
    return occluder_kind[to_edx(frame.occluder)];
}

#pragma aux profile_offsets parm [eax] [esi];
void profile_offsets(unsigned long slot, unsigned long scan)
{
    volatile MaskFrame frame;
    unsigned long offset;
    frame_bounds(&frame);
    frame.occluder = slot;
    offset = to_ecx(frame.occluder);
    scan = to_esi(scan * 4UL);
    offset = to_ecx(offset * 2UL);
    merge_inputs(scan, offset);
}

extern short mask_slot_in_ax(void);
#pragma aux mask_slot_in_ax = "" value [ax] modify exact [];

/* Sign-extend the incoming AX. EBP receives the signed slot. */
#pragma aux masked_scan_ax value [ebp];
long masked_scan_ax(void)
{
    return mask_slot_in_ax();
}

extern volatile short maskwall[];
extern long mask_slot_in_ebp(void);
#pragma aux mask_slot_in_ebp = "" value [ebp] modify exact [];

/* The incoming EBP is a full-width valid index. EBP receives the signed scan. */
#pragma aux masked_scan_lookup value [ebp];
long masked_scan_lookup(void)
{
    return maskwall[mask_slot_in_ebp()];
}

/* The private locals explain the frame layout. Only the matching
 * reads and stores enter the existing production frame. */
#pragma aux portal_frame_init parm [eax] [edx];
void portal_frame_init(long sector, void *front)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.sector = sector;
    frame.front = front;
}

#pragma aux frame_front_ebx parm [eax] value [ebx];
void *frame_front_ebx(void *front)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.front = front;
    return frame.front;
}

#pragma aux frame_front_eax parm [edx] value [eax];
void *frame_front_eax(void *front)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.front = front;
    return frame.front;
}

#pragma aux frame_sector_ebx parm [eax] value [ebx];
long frame_sector_ebx(long sector)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.sector = sector;
    return frame.sector;
}

#pragma aux frame_sector_eax parm [ebx] value [eax];
long frame_sector_eax(long sector)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.sector = sector;
    return frame.sector;
}

extern void *front_in_ebx(void *);
#pragma aux front_in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux frame_height_ceiling parm [edx] [eax] value [ebx];
void *frame_height_ceiling(long height, void *front)
{
    volatile MaskFrame frame;
    void *sector;
    frame_bounds(&frame);
    frame.front = front;
    sector = front_in_ebx(frame.front);
    frame.ceiling = height;
    return sector;
}

#pragma aux frame_height_floor parm [eax];
void frame_height_floor(long height)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.floor = height;
}

#pragma aux frame_load_ceiling parm [eax] value [edx];
long frame_load_ceiling(long height)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.ceiling = height;
    return frame.ceiling;
}

#pragma aux frame_load_floor parm [eax] value [esi];
long frame_load_floor(long height)
{
    volatile MaskFrame frame;
    frame_bounds(&frame);
    frame.floor = height;
    return frame.floor;
}
