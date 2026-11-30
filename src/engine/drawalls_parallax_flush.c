/* Flush the remaining parallax columns using their selected sky tiles.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long bunch;
    long next_picture;
    unsigned char before_width[0x2c];
    union { Dword bits; unsigned char low; } width;
    long base_picture;
    unsigned char before_scan[4];
    long scan;
} SkyFrame;

extern volatile short picture;
extern const volatile short pskyoff[], bunchlast[];
extern const volatile unsigned char tile_dimensions[];
extern const volatile long right_bound[], sky_columns[];
extern short upper_plane_edge[], lower_plane_edge[];
extern short upper_clip_edge[], lower_clip_edge[];
extern long sky_values[];
extern void wallscan(long, long, short *, short *, long *, const volatile long *);

extern Dword eax(Dword), ebx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_edx(void), from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned char in_al(unsigned char), in_cl(unsigned char), from_cl(void);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
extern short in_ax(short), in_bx(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
#pragma aux in_bx = "" parm [bx] value [bx] modify exact [];
extern void sky_frame(volatile SkyFrame *);
#pragma aux sky_frame = "" parm [edi] modify exact [];

int record_sky_scan(void)
{
    volatile SkyFrame frame;
    Dword column, scan;
    sky_frame(&frame);
    frame.scan = from_eax();
    column = edx(from_esi());
    scan = ebx(frame.scan);
    edx(column * 4);
    return (long)scan >= 0;
}

int sky_has_columns(void)
{
    return (long)from_esi() >= 0;
}

int load_sky_final_range(void)
{
    volatile SkyFrame frame;
    Dword base, bunch, right, right_bytes, column_offset, angle;
    unsigned char bits;
    sky_frame(&frame);
    base = eax(picture);
    frame.base_picture = base;
    bits = in_al(tile_dimensions[base]);
    bits = in_al(bits & 15);
    frame.width.bits = eax(bits);
    in_cl(frame.width.low);
    column_offset = from_edx();
    angle = eax(*(const volatile long *)((const volatile unsigned char *)sky_columns + column_offset));
    angle = eax((long)angle >> (from_cl() & 31));
    base = ebx(frame.base_picture);
    in_ax(pskyoff[angle]);
    base = ebx(base + from_eax());
    bunch = eax(frame.bunch);
    right_bytes = edi((Dword)bunchlast[bunch] * 4);
    picture = in_bx(base);
    right = ebx(*(const volatile long *)((const volatile unsigned char *)right_bound + right_bytes));
    angle = eax(*(const volatile long *)((const volatile unsigned char *)sky_columns + column_offset));
    angle = eax(angle ^ sky_columns[right]);
    in_cl(frame.width.low);
    angle = eax((long)angle >> (from_cl() & 31));
    return angle != 0;
}

int sky_column_in_range(void)
{
    volatile SkyFrame frame;
    Dword scan, column;
    sky_frame(&frame);
    column = from_esi();
    scan = eax(bunchlast[eax(frame.bunch)]);
    return (long)column <= right_bound[scan];
}

int select_sky_column_picture(void)
{
    volatile SkyFrame frame;
    Dword column, angle, next_picture, previous_picture;
    sky_frame(&frame);
    in_cl(frame.width.low);
    column = from_esi();
    angle = eax(sky_columns[column]);
    angle = eax((long)angle >> (from_cl() & 31));
    next_picture = edx(frame.base_picture);
    next_picture = edx(next_picture + eax(pskyoff[angle]));
    previous_picture = eax(picture);
    frame.next_picture = next_picture;
    return previous_picture == next_picture;
}

void update_sky_run(void)
{
    volatile SkyFrame frame;
    Dword next_picture;
    sky_frame(&frame);
    next_picture = eax(frame.next_picture);
    edi(from_esi());
    picture = in_ax(next_picture);
}

void restore_sky_picture(void)
{
    volatile SkyFrame frame;
    sky_frame(&frame);
    picture = in_ax(frame.base_picture);
}

/* Independent EDI and ESI argument moves retain their linked order. */
#define DRAW_SKY_RUNS(name, plane, clip) \
void name(void) \
{ \
    long first = from_edi(), column = from_esi(); \
    wallscan(first, column - 1, plane, clip, sky_values, sky_columns); \
}

DRAW_SKY_RUNS(draw_ceiling_sky_run, upper_plane_edge, upper_clip_edge)
DRAW_SKY_RUNS(draw_floor_sky_run, lower_plane_edge, lower_clip_edge)

void begin_sky_runs(void)
{
    edi(from_esi());
}

void advance_sky_column(void)
{
    esi(from_esi() + 1);
}

int sky_last_run_has_columns(void)
{
    return (long)from_edi() <= (long)from_esi();
}

#define DRAW_SKY_TAILS(name, left, right, plane, clip) \
void name(void) \
{ \
    wallscan(left(), right(), plane, clip, sky_values, sky_columns); \
}

DRAW_SKY_TAILS(draw_ceiling_sky_uniform, from_esi, from_ebx, upper_plane_edge, upper_clip_edge)
DRAW_SKY_TAILS(draw_floor_sky_uniform, from_esi, from_ebx, lower_plane_edge, lower_clip_edge)
DRAW_SKY_TAILS(draw_ceiling_sky_tail, from_edi, from_esi, upper_plane_edge, upper_clip_edge)
DRAW_SKY_TAILS(draw_floor_sky_tail, from_edi, from_esi, lower_plane_edge, lower_clip_edge)
