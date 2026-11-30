/* Test the wall against the ray, publish tagged hits, and queue reachable sectors.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} TagWord;
typedef struct {
    Dword hit_z, hit_y, hit_x;
    Dword ray_y_delta, wall_start_x;
    unsigned char before_sprite_scan[8];
    Dword sprite_cursor, start_z, wall_index, start_y, ray_end_z, ray_end_y, ray_end_x;
    Dword wall_start_y, ray_x_delta, start_x;
    TagWord sector_count;
    Dword last_wall;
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










extern volatile short clipsectorlist[];
extern unsigned char al(unsigned char), ah(unsigned char), from_al(void);
extern short from_si(void), from_bx(void), from_dx(void);
extern Dword from_edx(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

extern int lintersect(Dword x, Dword y, Dword z, Dword ray_x, Dword ray_y, Dword ray_z,
                      Dword x0, Dword y0, Dword x1, Dword y1,
                      volatile Dword *hit_x, volatile Dword *hit_y, volatile Dword *hit_z);
#pragma aux lintersect parm [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];

int near_tag_wall_faces_ray(void)
{
    volatile NearTagFrame frame;
    Dword x = eax(frame.wall_start_x);
    Dword origin_x = edx(frame.start_x);
    Dword origin_y = ebx(frame.start_y);
    Dword y, a, b;
    x = eax(x - origin_x);
    y = edx(from_esi());
    y = edx(y - origin_y);
    a = ebx(x);
    a = ebx(a * y);
    origin_x = ecx(frame.start_x);
    x = edx(from_edi());
    y = eax(frame.wall_start_y);
    x = edx(x - origin_x);
    y = eax(y - frame.start_y);
    b = eax(y * x);
    return (long)a >= (long)b;
}

int intersect_near_tag_wall_and_ray(void)
{
    volatile NearTagFrame frame;
    return lintersect(eax(frame.start_x), edx(frame.start_y), ebx(frame.start_z),
                      ecx(frame.ray_end_x), edx(frame.ray_end_y), eax(frame.ray_end_z),
                      edi(frame.wall_start_x), esi(frame.wall_start_y), from_edi(), from_esi(),
                      &frame.hit_x, &frame.hit_y, &frame.hit_z) == 1;
}

int near_tag_intersection_has_tags(void)
{
    volatile NearTagFrame frame;
    esi(frame.tag_flags.value);
    return from_si() != 0;
}

int near_tag_has_sector_hit(void)
{
    eax(from_esi());
    ah(0);
    al(from_al() & 1);
    return eax(from_ax()) != 0;
}

int near_tag_has_wall_hit(void)
{
    volatile NearTagFrame frame;
    eax(frame.tag_flags.value);
    ah(0);
    al(from_al() & 2);
    return eax(from_ax()) != 0;
}

void publish_near_tag_sector_hit(void)
{
    volatile NearTagFrame frame;
    volatile short *result = (volatile short *)edx((Dword)frame.tagged_sector);
    eax(frame.next_sector.value);
    *result = from_ax();
}

void publish_near_tag_wall_hit(void)
{
    volatile NearTagFrame frame;
    volatile short *result = (volatile short *)edx((Dword)frame.tagged_wall);
    eax(frame.wall_index);
    *result = from_ax();
}

void shorten_near_tag_search_ray(void)
{
    volatile NearTagFrame frame;
    volatile long *out = (volatile long *)edx((Dword)frame.tagged_distance);
    *out = from_eax();
    frame.ray_end_x = eax(frame.hit_x);
    frame.ray_end_y = eax(frame.hit_y);
    frame.ray_end_z = eax(frame.hit_z);
}

int near_tag_can_visit_neighbor(void)
{
    volatile NearTagFrame frame;
    return frame.next_sector.words.low >= 0;
}

void start_near_tag_duplicate_search(void)
{
    volatile NearTagFrame frame;
    eax(frame.sector_count.words.low);
    ebx(frame.next_sector.value);
}

int near_tag_neighbor_already_seen(void)
{
    return from_bx() == clipsectorlist[from_eax()];
}

int scan_previous_near_tag_sector(void)
{
    return (long)eax(from_eax() - 1) >= 0;
}

int near_tag_found_duplicate(void)
{
    return (long)from_eax() >= 0;
}

void queue_near_tag_neighbor(void)
{
    volatile NearTagFrame frame;
    Dword position = eax(frame.sector_count.words.low);
    Dword count = ecx(frame.sector_count.value);
    edx(frame.next_sector.value);
    count = ecx(count + 1);
    clipsectorlist[position] = from_dx();
    frame.sector_count.value = count;
}

/* Argument pushes shift the caller frame while the intersection inputs are staged. */
void stage_near_tag_ray_z_and_y(void)
{
    struct {
        Dword arguments[7];
        NearTagFrame frame;
    } volatile stack;
    eax(stack.frame.ray_end_z);
    edx(stack.frame.ray_end_y);
}

void stage_near_tag_ray_x_and_z(void)
{
    struct {
        Dword arguments[8];
        NearTagFrame frame;
    } volatile stack;
    ecx(stack.frame.ray_end_x);
    ebx(stack.frame.start_z);
}

void stage_near_tag_start_xy(void)
{
    struct {
        Dword arguments[9];
        NearTagFrame frame;
    } volatile stack;
    eax(stack.frame.start_x);
    edx(stack.frame.start_y);
}

extern const volatile short range_sine[];
extern short di(short), from_di(void), dx(short);
#pragma aux di = "" parm [di] value [di] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];

void prepare_near_tag_projected_distance_y(void)
{
    volatile NearTagFrame frame;
    Dword angle = edx(frame.direction);
    Dword phase = eax(angle + 0x800);
    Dword y = esi(frame.hit_y);
    phase = eax(phase & 2047);
    ebx(frame.start_y);
    ecx(frame.start_x);
    di(range_sine[phase]);
    phase = eax(angle + 0xa00);
    esi(y - from_ebx());
    eax(phase & 2047);
    edi(from_di());
}

void prepare_near_tag_projected_distance_x(void)
{
    volatile NearTagFrame frame;
    dx(range_sine[from_eax()]);
    eax(frame.hit_x);
    ebx(from_dx());
    eax(from_eax() - from_ecx());
}
