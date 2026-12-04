/* Initialize a tagged-object trace and select the first sector's walls.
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








extern const volatile short range_sine[];
extern volatile short clipsectorlist[];
extern const volatile short near_sector_first_wall[], near_sector_wall_count[];
extern const volatile char wall[];
extern short ax(short), dx(short), from_cx(void), from_dx(void);
extern unsigned char al(unsigned char);
extern Dword from_edx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

int clear_near_tag_results(void)
{
    volatile NearTagFrame frame;
    volatile short *hit;
    volatile long *distance;
    edi(frame.max_distance);
    frame.start_x = from_eax();
    frame.start_y = from_edx();
    frame.start_z = from_ebx();
    hit = (volatile short *)eax((Dword)frame.tagged_sector);
    *hit = -1;
    hit = (volatile short *)eax((Dword)frame.tagged_wall);
    *hit = -1;
    hit = (volatile short *)eax((Dword)frame.tagged_sprite);
    *hit = -1;
    distance = (volatile long *)eax((Dword)frame.tagged_distance);
    *distance = 0;
    return from_cx() < 0;
}

int near_tag_mode_is_valid(void)
{
    volatile NearTagFrame frame;
    eax(0);
    al(frame.tag_mode);
    return (long)from_eax() >= 1;
}

int near_tag_mode_is_supported(void)
{
    return (long)from_eax() <= 3;
}

void load_near_tag_ray_x_sine(void)
{
    volatile NearTagFrame frame;
    Dword phase = esi(frame.direction);
    Dword angle = eax(phase + 0xa00);
    short sine = ax(range_sine[eax(angle & 2047)]);
    ebx(from_edi());
    eax(sine);
}

void finish_near_tag_x_and_load_y_sine(void)
{
    volatile NearTagFrame frame;
    Dword x = edx(frame.start_x);
    Dword angle;
    frame.ray_x_delta = from_eax();
    x = edx(x + from_eax());
    angle = eax(from_esi() + 0x800);
    eax(ax(range_sine[eax(angle & 2047)]));
    frame.ray_end_x = x;
}

void initialize_near_tag_sector_scan(void)
{
    volatile NearTagFrame frame;
    Dword y = edx(frame.start_y);
    frame.ray_y_delta = from_eax();
    clipsectorlist[0] = from_cx();
    ebx(from_ebx() ^ from_edi());
    y = edx(y + from_eax());
    frame.ray_end_z = from_ebx();
    frame.ray_end_y = y;
    edx(0);
    ebx(1);
    frame.sprite_cursor = from_edx();
    edx(0);
    frame.sector_count = from_ebx();
    frame.sector_cursor.value = from_edx();
}

void near_tag_load_sector_wall_bounds(void)
{
    volatile NearTagFrame frame;
    Dword index = eax(frame.sector_cursor.words.low);
    Dword sector, stride;
    ax(clipsectorlist[index]);
    sector = edx(from_ax());
    frame.sector_index.value = from_eax();
    stride = eax(sector);
    stride = eax(stride << 2);
    stride = eax(stride + sector);
    dx(near_sector_first_wall[stride * 4]);
    ax(near_sector_wall_count[from_eax() * 4]);
    eax(from_eax() + from_edx());
    frame.last_wall = eax(from_eax() - 1);
    eax(from_dx());
}

#pragma aux near_tag_compute_first_wall_byte_offset value [ebp];
Dword near_tag_compute_first_wall_byte_offset(void)
{
    return from_eax() << 5;
}

void near_tag_save_first_wall_index(void)
{
    volatile NearTagFrame frame;
    frame.wall_index = from_eax();
}

#pragma aux near_tag_point_to_first_wall value [ebp];
Dword near_tag_point_to_first_wall(void)
{
    return from_ebp() + (Dword)wall;
}
