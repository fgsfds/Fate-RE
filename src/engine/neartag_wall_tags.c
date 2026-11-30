/* Read the wall endpoints and distinguish tagged walls from tagged neighbors.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} TagWord;
typedef struct {
    unsigned char before_y_delta[0xc];
    Dword ray_y_delta, wall_start_x;
    unsigned char before_sprite_scan[8];
    Dword sprite_cursor, start_z, wall_index, start_y, ray_end_z, ray_end_y, ray_end_x;
    Dword wall_start_y, ray_x_delta, start_x, sector_count, last_wall;
    TagWord sector_cursor;
    TagWord tag_flags, sector_index, next_sector;
    unsigned char before_direction[0x10];
    short direction, direction_padding;
    volatile short *tagged_sector, *tagged_wall, *tagged_sprite;
    volatile long *tagged_distance;
    Dword max_distance;
    unsigned char tag_mode;
} NearTagFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];









extern const volatile char wall[];
extern const volatile short neighbor_low_tag[], neighbor_high_tag[];
extern short ax(short), from_cx(void);
extern unsigned char al(unsigned char), from_al(void);
extern Dword from_edx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

int load_near_tag_wall_endpoints(void)
{
    volatile NearTagFrame frame;
    const volatile Dword *from = (const volatile Dword *)from_ebp();
    Dword to = eax(*(const volatile short *)((const volatile char *)from + 8));
    Dword x = edx(from[0]);
    Dword y;
    ecx(0);
    to = eax(to << 5);
    frame.wall_start_x = x;
    to = eax(to + (Dword)wall);
    frame.tag_flags.words.low = from_cx();
    y = edx(from[1]);
    edi(*(const volatile Dword *)to);
    esi(*(const volatile Dword *)(to + 4));
    ax(*(const volatile short *)((const volatile char *)from + 0xc));
    frame.wall_start_y = y;
    frame.next_sector.value = from_eax();
    return from_ax() < 0;
}

int near_tag_searches_low_tags(void)
{
    volatile NearTagFrame frame;
    al(frame.tag_mode);
    al(from_al() & 1);
    return eax(from_eax() & 255) != 0;
}

int near_tag_searches_high_tags(void)
{
    volatile NearTagFrame frame;
    al(frame.tag_mode);
    al(from_al() & 2);
    return eax(from_eax() & 255) != 0;
}

int near_tag_neighbor_has_low_tag(void)
{
    volatile NearTagFrame frame;
    Dword index = edx(frame.next_sector.words.low);
    Dword stride = eax(index);
    stride = eax(stride << 2);
    stride = eax(stride + index);
    return neighbor_low_tag[stride * 4] != 0;
}

int near_tag_neighbor_has_high_tag(void)
{
    volatile NearTagFrame frame;
    Dword index = edx(frame.next_sector.words.low);
    Dword stride = eax(index);
    stride = eax(stride << 2);
    stride = eax(stride + index);
    return neighbor_high_tag[stride * 4] != 0;
}

void mark_near_tag_neighbor_low(void)
{
    volatile NearTagFrame frame;
    frame.tag_flags.words.low = 1;
}

void mark_near_tag_neighbor_high(void)
{
    volatile NearTagFrame frame;
    ((volatile unsigned char *)&frame.tag_flags.value)[0] |= 1;
}

int near_tag_wall_has_low_tag(void)
{
    const volatile short *wall = (const volatile short *)from_ebp();
    return wall[13] != 0;
}

int near_tag_wall_has_high_tag(void)
{
    const volatile short *wall = (const volatile short *)from_ebp();
    return wall[14] != 0;
}

void mark_near_tag_wall(void)
{
    volatile NearTagFrame frame;
    ((volatile unsigned char *)&frame.tag_flags.value)[0] |= 2;
}

int near_tag_wall_or_sector_has_tag(void)
{
    volatile NearTagFrame frame;
    return frame.tag_flags.words.low != 0;
}

int near_tag_wall_has_neighbor(void)
{
    volatile NearTagFrame frame;
    return frame.next_sector.words.low >= 0;
}
