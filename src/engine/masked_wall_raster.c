/* Record the masked-wall pick and dispatch the original rasterizers.
 * The production frame remains in assembly. EBP carries the scan. */
extern volatile short scan_wall[], pick_sector, pick_wall, pick_type, pick_state;
extern volatile unsigned char orientation, orientation_high;
extern volatile long left_bound[], right_bound[];
extern short upper_clip[], lower_clip[];
extern long wall_depth[], wall_texture[];
extern long scan_in_ebp(void);
#pragma aux scan_in_ebp = "" value [ebp] modify exact [];
extern unsigned char as_al(unsigned char);
#pragma aux as_al = "" parm [al] value [al] modify exact [];
extern short as_ax(short);
#pragma aux as_ax = "" parm [ax] value [ax] modify exact [];
extern long as_eax(long);
#pragma aux as_eax = "" parm [eax] value [eax] modify exact [];
extern long as_edi(long);
#pragma aux as_edi = "" parm [edi] value [edi] modify exact [];

#pragma aux record_wall_pick parm [eax];
void record_wall_pick(long sector)
{
    short wall;
    long type, picked;
    pick_sector = (short)sector;
    wall = as_ax(scan_wall[scan_in_ebp()]);
    type = as_edi(4);
    pick_wall = wall;
    picked = as_eax(1);
    pick_type = (short)type;
    pick_state = (short)picked;
}

extern void maskwallscan(long, long, short *, short *, long *, long *);
#pragma aux maskwallscan parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx esi edi];
extern void transmaskwallscan(long, long);
#pragma aux transmaskwallscan parm [eax] [edx] modify exact [eax ebx ecx edx esi edi];
extern void settransreverse(void), settransnormal(void);

void draw_opaque(void)
{
    /* Watcom samples the right bound first and pushes texture before depth. */
    maskwallscan(left_bound[scan_in_ebp()], right_bound[scan_in_ebp()],
                 upper_clip, lower_clip, wall_depth, wall_texture);
}

void draw_transparency(void)
{
    long first, last;
    if (orientation_high & 2)
        settransreverse();
    else
        settransnormal();
    last = right_bound[scan_in_ebp()];
    first = left_bound[scan_in_ebp()];
    transmaskwallscan(first, last);
}

void draw_raster(void)
{
    unsigned char flags = as_al(orientation);
    if (flags & 0x80)
        draw_transparency();
    else
        draw_opaque();
}
