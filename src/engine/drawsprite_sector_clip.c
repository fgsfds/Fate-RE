/* Clip projected sprite rows against sector planes and signed screen bounds.
 * The linker selects the arithmetic and frame reads. The wide products
 * and dispatch branches retain their original assembly. */
typedef struct {
    long wall_links, ceiling_z, floor_z;
    unsigned short ceiling_flags, floor_flags;
} ClipSector;
typedef struct {
    unsigned char padding[0x50];
    long bottom;
    long unused;
    long top;
    unsigned char before_sector[0x44];
    const volatile ClipSector *sector;
} ClipFrame;

extern volatile long view_z, screen_horizon;
extern void frame_address(volatile ClipFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern void frame_address_edx(volatile ClipFrame *);
#pragma aux frame_address_edx = "" parm [edx] modify exact [];
extern long in_eax(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern void wide_product(long, long);
#pragma aux wide_product = "" parm [eax] [ebx] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned short in_ax(unsigned short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];

#pragma aux clamp_sector_bounds parm [ecx] [esi] [eax] [edx] value [eax];
int clamp_sector_bounds(long ceiling, long floor, long top, long bottom)
{
    volatile ClipFrame frame;
    frame_address(&frame);
    frame.top = top;
    frame.bottom = bottom;
    top = in_eax(frame.top);
    top = in_eax(top >> 8);
    if (top > ceiling)
        ceiling = in_ecx(top);
    bottom = in_eax(frame.bottom);
    bottom = in_eax(bottom >> 8);
    if (bottom < floor)
        floor = in_esi(bottom);
    if (ceiling < -32768L)
        ceiling = in_ecx(-32768L);
    if (floor > 32767L)
        floor = in_esi(32767L);
    return ceiling < floor;
}

#pragma aux ceiling_plane_factor parm [ebx] [esi];
void ceiling_plane_factor(const volatile ClipSector *sector, long scale)
{
    volatile ClipFrame frame;
    long camera, z;
    frame_address(&frame);
    frame.sector = sector;
    sector = (const volatile ClipSector *)in_ebx((long)frame.sector);
    camera = in_edx(view_z);
    z = in_ebx(sector->ceiling_z);
    scale = in_eax(scale);
    wide_product(scale, (unsigned long)z - (unsigned long)camera);
}

#pragma aux floor_plane_factor parm [ebx] [esi];
void floor_plane_factor(const volatile ClipSector *sector, long scale)
{
    volatile ClipFrame frame;
    long camera, z;
    frame_address_edx(&frame);
    frame.sector = sector;
    sector = (const volatile ClipSector *)in_ebx((long)frame.sector);
    camera = in_edi(view_z);
    z = in_ebx(sector->floor_z);
    scale = in_eax(scale);
    wide_product(scale, (unsigned long)z - (unsigned long)camera);
}

#pragma aux finish_ceiling parm [eax] value [ecx];
long finish_ceiling(long projected)
{
    projected = in_eax((unsigned long)projected + (unsigned long)screen_horizon);
    return (unsigned long)projected - 1UL;
}

#pragma aux finish_floor parm [eax] value [esi];
long finish_floor(long projected)
{
    projected = in_eax((unsigned long)projected + (unsigned long)screen_horizon);
    return (unsigned long)projected + 1UL;
}

#pragma aux ceiling_clip_default value [ecx];
long ceiling_clip_default(void)
{
    return 0;
}

#pragma aux floor_clip_default value [esi];
long floor_clip_default(void)
{
    return 0x7fffffffL;
}

#pragma aux ceiling_clip_flags parm [eax] value [eax];
int ceiling_clip_flags(const volatile ClipSector *sector)
{
    volatile ClipFrame frame;
    union { unsigned short word; unsigned char byte[2]; } flags;
    frame_address_edx(&frame);
    frame.sector = sector;
    sector = (const volatile ClipSector *)in_eax((long)frame.sector);
    flags.word = in_ax(sector->ceiling_flags);
    flags.byte[1] = in_ah(0);
    flags.byte[0] = in_al(flags.byte[0] & 3);
    return !!in_eax((short)flags.word);
}

#pragma aux floor_clip_flags parm [eax] value [eax];
int floor_clip_flags(const volatile ClipSector *sector)
{
    volatile ClipFrame frame;
    union { unsigned short word; unsigned char byte[2]; } flags;
    frame_address_edx(&frame);
    frame.sector = sector;
    sector = (const volatile ClipSector *)in_eax((long)frame.sector);
    flags.word = in_ax(sector->floor_flags);
    flags.byte[1] = in_ah(0);
    flags.byte[0] = in_al(flags.byte[0] & 3);
    return !!in_eax((short)flags.word);
}
