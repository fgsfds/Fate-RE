/* Clamp wall-sprite Z bounds before the horizon calls and fill depth columns. */
typedef struct {
    long wall_links, ceiling_z, floor_z;
    unsigned short ceiling_flags, floor_flags;
} WallSector;

typedef struct {
    unsigned char before_bottom[0x34];
    long bottom;
    unsigned char before_column[4];
    unsigned long column;
    unsigned char before_sector[0x60];
    const volatile WallSector *sector;
} WallBandFrame;

typedef union {
    unsigned short raw;
    unsigned char bytes[2];
} Half;

extern const volatile long view_z, left_screen, right_screen, clipping_record_count;
extern short upper_clip[], lower_clip[];
extern volatile long depth_columns[];
extern long owallmost(short *, long, long);
#pragma aux owallmost parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern void frame_address(volatile WallBandFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern void frame_address_ecx(volatile WallBandFrame *);
#pragma aux frame_address_ecx = "" parm [ecx] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned long from_esi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
extern unsigned long from_edi(void);
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned short in_ax(unsigned short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = "" parm [ah] value [ah] modify exact [];

#pragma aux can_clamp_wall_ceiling parm [eax] value [eax];
int can_clamp_wall_ceiling(const volatile WallSector *sector)
{
    volatile WallBandFrame frame;
    Half flags;
    frame_address(&frame);
    frame.sector = sector;
    sector = (const volatile WallSector *)in_eax((unsigned long)frame.sector);
    flags.raw = in_ax(sector->ceiling_flags);
    flags.bytes[1] = in_ah(0);
    flags.bytes[0] = in_al(flags.bytes[0] & 1);
    return in_eax((short)flags.raw) == 0;
}

#pragma aux can_clamp_wall_floor parm [eax] value [eax];
int can_clamp_wall_floor(const volatile WallSector *sector)
{
    volatile WallBandFrame frame;
    Half flags;
    frame_address(&frame);
    frame.sector = sector;
    sector = (const volatile WallSector *)in_eax((unsigned long)frame.sector);
    flags.raw = in_ax(sector->floor_flags);
    flags.bytes[1] = in_ah(0);
    flags.bytes[0] = in_al(flags.bytes[0] & 1);
    return in_eax((short)flags.raw) == 0;
}

#pragma aux clamp_wall_ceiling parm [edx] [eax];
void clamp_wall_ceiling(const volatile WallSector *sector, long bottom)
{
    volatile WallBandFrame frame;
    long ceiling;
    frame_address(&frame);
    frame.sector = sector;
    frame.bottom = bottom;
    sector = (const volatile WallSector *)in_edx((unsigned long)frame.sector);
    bottom = in_eax(frame.bottom);
    ceiling = in_ebx(sector->ceiling_z);
    if (bottom < ceiling)
        frame.bottom = ceiling;
}

#pragma aux clamp_wall_floor parm [eax] value [ebp];
long clamp_wall_floor(const volatile WallSector *sector)
{
    volatile WallBandFrame frame;
    long floor, z;
    frame_address(&frame);
    frame.sector = sector;
    sector = (const volatile WallSector *)in_eax((unsigned long)frame.sector);
    floor = in_ecx(sector->floor_z);
    z = from_ebp();
    return z <= floor ? z : floor;
}

#pragma aux wall_upper_bound parm [eax];
void wall_upper_bound(unsigned long bottom)
{
    volatile WallBandFrame frame;
    unsigned long camera, scan;
    frame_address_ecx(&frame);
    frame.bottom = bottom;
    bottom = in_ebx(frame.bottom);
    camera = in_eax(view_z);
    scan = in_edx(2047);
    bottom = in_ebx(bottom - camera);
    owallmost(upper_clip, scan, bottom);
}

void wall_lower_bound(void)
{
    unsigned long camera = in_edx(view_z);
    unsigned long top = in_ebx(from_ebp());
    short *target = (short *)in_eax((unsigned long)lower_clip);
    top = in_ebx(top - camera);
    owallmost(target, 2047, top);
}

void wall_start_depth_columns(void)
{
    volatile WallBandFrame frame;
    frame_address(&frame);
    frame.column = in_eax(left_screen);
}

#pragma aux wall_reciprocal_sample value [eax];
unsigned long wall_reciprocal_sample(void)
{
    return from_esi();
}

#pragma aux store_wall_depth_column parm [eax] [ebx] [edx];
void store_wall_depth_column(unsigned long reciprocal, unsigned long sign, unsigned long column)
{
    volatile WallBandFrame frame;
    unsigned long advance, depth, next;
    frame_address_ecx(&frame);
    frame.column = column;
    reciprocal = in_eax(reciprocal ^ sign);
    depth = in_edx(reciprocal);
    advance = in_esi(from_esi() + from_edi());
    column = in_eax(frame.column);
    depth = in_edx(depth << 2);
    next = in_ecx(column + 1UL);
    depth_columns[column] = depth;
    frame.column = next;
    in_esi(advance);
}

#pragma aux more_wall_depth_columns parm [eax] value [eax];
int more_wall_depth_columns(unsigned long column)
{
    volatile WallBandFrame frame;
    frame_address(&frame);
    frame.column = column;
    column = in_eax(frame.column);
    return (long)column <= right_screen;
}
