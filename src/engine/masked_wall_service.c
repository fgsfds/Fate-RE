/* Project masked-wall bounds and prepare the original renderer frame.
 * The register-only auxiliaries describe the original handoffs. */
typedef struct { unsigned char prefix[12]; short next_sector; } WallLink;
extern short upper_clip[], lower_clip[], upper_sample[], lower_sample[];
extern long scan_in_ebp(void);
#pragma aux scan_in_ebp = "" value [ebp] modify exact [];
extern void wallmost(short *, long, long, long);
#pragma aux wallmost parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx esi edi];
extern void prepwall(long, const WallLink *);
#pragma aux prepwall parm [eax] [edx] modify exact [eax ebx ecx edx esi edi];
extern short *as_eax(short *);
#pragma aux as_eax = "" parm [eax] value [eax] modify exact [];
extern long as_ebx(long);
#pragma aux as_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long as_ecx(long);
#pragma aux as_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long as_edx(long);
#pragma aux as_edx = "" parm [edx] value [edx] modify exact [];

#pragma aux portal_prep parm [edi];
void portal_prep(const WallLink *wall)
{
    prepwall(scan_in_ebp(), wall);
}

#pragma aux project_front_upper parm [ebx];
void project_front_upper(long sector)
{
    long scan = as_edx(scan_in_ebp());
    long down = as_ecx(0);
    short *dst = as_eax(upper_clip);
    wallmost(dst, scan, sector, down);
}

#pragma aux project_back_upper parm [edi];
void project_back_upper(const volatile WallLink *wall)
{
    short *dst = as_eax(upper_sample);
    long scan = as_edx(scan_in_ebp());
    long sn = as_ebx(wall->next_sector);
    long down = as_ecx(0);
    wallmost(dst, scan, sn, down);
}

#pragma aux project_front_lower parm [ebx];
void project_front_lower(long sector)
{
    long down = as_ecx(1);
    short *dst = as_eax(lower_clip);
    long scan = as_edx(scan_in_ebp());
    wallmost(dst, scan, sector, down);
}

#pragma aux project_back_lower parm [edi];
void project_back_lower(const volatile WallLink *wall)
{
    long down = as_ecx(1);
    short *dst = as_eax(lower_sample);
    long scan = as_edx(scan_in_ebp());
    long sn = as_ebx(wall->next_sector);
    wallmost(dst, scan, sn, down);
}

typedef struct { unsigned char data[40]; } Sector;
typedef struct { unsigned char data[32]; } Wall;
extern Sector sectors[];
extern Wall walls[];
extern volatile unsigned long occluder_count;
extern unsigned long offset_as_eax(unsigned long);
#pragma aux offset_as_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long offset_as_ecx(unsigned long);
#pragma aux offset_as_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long offset_as_edx(unsigned long);
#pragma aux offset_as_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long as_edi(unsigned long);
#pragma aux as_edi = "" parm [edi] value [edi] modify exact [];
extern void portal_addresses_ready(Sector *,Wall *);
#pragma aux portal_addresses_ready = "" parm [edx] [edi] modify exact [];
extern void interval_offsets_ready(unsigned long,unsigned long);
#pragma aux interval_offsets_ready = "" parm [ecx] [edx] modify exact [];

#pragma aux portal_addresses parm [eax] [edi];
void portal_addresses(unsigned long sn, unsigned long wn)
{
    unsigned long width = offset_as_edx(sn);
    unsigned long pos = offset_as_eax(sn * 4UL);
    unsigned long scaled_wall;
    unsigned long sector_bytes;
    Sector *sector;
    Wall *wall;
    pos = offset_as_eax(pos + width);
    sector = (Sector *)offset_as_edx((unsigned long)sectors);
    sector_bytes = offset_as_eax(pos * 8UL);
    scaled_wall = as_edi(wn * 32UL);
    sector = (Sector *)offset_as_edx((unsigned long)sector + sector_bytes);
    wall = (Wall *)as_edi((unsigned long)walls + scaled_wall);
    portal_addresses_ready(sector, wall);
}

#pragma aux interval_offsets parm [esi];
void interval_offsets(unsigned long other)
{
    unsigned long a = offset_as_ecx(other);
    unsigned long b = offset_as_edx(scan_in_ebp());
    a = offset_as_ecx(a * 4UL);
    b = offset_as_edx(b * 4UL);
    interval_offsets_ready(a, b);
}

typedef struct {
    long ceiling, floor, sector;
    void *front;
    unsigned long occluder;
} MaskFrame;
extern void frame_bounds(volatile MaskFrame *);
#pragma aux frame_bounds = "" parm [edi] modify exact [];
extern unsigned long scan_bytes(unsigned long);
#pragma aux scan_bytes = "" parm [ebx] value [ebx] modify exact [];
extern long slot_in_eax(long);
#pragma aux slot_in_eax = "" parm [eax] value [eax] modify exact [];
extern void occluder_inputs(long, unsigned long);
#pragma aux occluder_inputs = "" parm [eax] [ebx] modify exact [];

/* The original occlusion body consumes the slot and scaled scan. */
void run_occlusion(void)
{
    volatile MaskFrame frame;
    unsigned long offset;
    long slot;
    frame_bounds(&frame);
    for (frame.occluder = occluder_count - 1UL;; --frame.occluder) {
        offset = scan_bytes(scan_in_ebp());
        slot = slot_in_eax((long)frame.occluder);
        offset = scan_bytes(offset * 4UL);
        if (slot < 0)
            break;
        occluder_inputs(slot, offset);
    }
}
