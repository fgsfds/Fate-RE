/* Accept sprite bounds and advance the getzrange collision scan.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long z;
    unsigned char before_floor[0x24];
    long floor_z, ceiling_z;
    unsigned char before_index[0x38];
    Dword sprite_index;
    unsigned char before_sector_cursor[12];
    long sector_cursor;
    unsigned char before_overlap[8];
    unsigned char overlap;
    unsigned char before_outputs[0x13];
    volatile long *ceiling;
    volatile Dword *ceiling_hit;
    volatile long *floor;
    volatile Dword *floor_hit;
} RangeSpriteFrame;

extern const volatile short range_next_sector_sprite[], range_clip_sector_count;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern Dword from_eax(void), from_edx(void), from_ecx(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void sprite_frame(volatile RangeSpriteFrame *);
#pragma aux sprite_frame = "" parm [ebx] modify exact [];

int range_sprite_overlaps(void)
{
    volatile RangeSpriteFrame frame;
    sprite_frame(&frame);
    return frame.overlap != 0;
}

#pragma aux range_sprite_ceiling_z value [ebp];
Dword range_sprite_ceiling_z(void)
{
    volatile RangeSpriteFrame frame;
    sprite_frame(&frame);
    eax(frame.z);
    return frame.ceiling_z;
}

int range_sprite_below_ceiling(void)
{
    return (long)from_eax() > (long)from_ebp();
}

int range_sprite_tightens_ceiling(void)
{
    volatile RangeSpriteFrame frame;
    const volatile long *bound;
    sprite_frame(&frame);
    bound = (const volatile long *)edx((Dword)frame.ceiling);
    return (long)from_ebp() > *bound;
}

void range_sprite_accept_ceiling(void)
{
    volatile RangeSpriteFrame frame;
    Dword index;
    volatile Dword *hit;
    sprite_frame(&frame);
    index = eax(frame.sprite_index);
    *(volatile long *)from_edx() = (long)from_ebp();
    hit = (volatile Dword *)edx((Dword)frame.ceiling_hit);
    *hit = eax(index + 0xc000);
}

int range_sprite_above_floor(void)
{
    volatile RangeSpriteFrame frame;
    long z, floor;
    sprite_frame(&frame);
    z = (long)eax(frame.z);
    floor = (long)ecx(frame.floor_z);
    return z < floor;
}

int range_sprite_tightens_floor(void)
{
    volatile RangeSpriteFrame frame;
    const volatile long *bound;
    sprite_frame(&frame);
    bound = (const volatile long *)edx((Dword)frame.floor);
    return (long)from_ecx() < *bound;
}

void range_sprite_accept_floor(void)
{
    volatile RangeSpriteFrame frame;
    Dword index;
    volatile Dword *hit;
    sprite_frame(&frame);
    index = eax(frame.sprite_index);
    *(volatile long *)from_edx() = (long)from_ecx();
    hit = (volatile Dword *)edx((Dword)frame.floor_hit);
    *hit = eax(index + 0xc000);
}

int range_advance_sprite(void)
{
    volatile RangeSpriteFrame frame;
    Dword index;
    sprite_frame(&frame);
    index = eax(frame.sprite_index);
    frame.sprite_index = eax(range_next_sector_sprite[index]);
    return (long)ebx(frame.sprite_index) >= 0;
}

int range_advance_sprite_sector(void)
{
    volatile RangeSpriteFrame frame;
    long cursor, count;
    sprite_frame(&frame);
    ++frame.sector_cursor;
    cursor = (long)edx(frame.sector_cursor);
    count = (long)eax(range_clip_sector_count);
    return count > cursor;
}
