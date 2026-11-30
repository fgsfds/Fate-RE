/* Set up automap clipping, view axes and sector traversal.
 * Register-only Watcom declarations preserve the surrounding renderer ABI.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_inverse_sine[0x48];
    Dword inverse_sine, inverse_cosine, first_wall, scaled_cosine, scaled_sine;
    Dword aspect_sine, aspect_cosine, bottom, left, top, right;
    const volatile char *sector_record;
    Dword sprite_count, previous_index, wall_count, vertex_count, sector_index;
    const volatile char *wall_record;
    Dword corner_x, corner_y, clip_flags;
} AutomapFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
extern short ax(short), from_ax(void), from_dx(void);
extern unsigned char al(unsigned char), dl(unsigned char), from_al(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

extern const volatile Dword window_left, window_top, window_right, window_bottom, viewingrange;
extern const volatile short numsectors, sintable[];
extern volatile Dword permanent_sprite_phase;
extern volatile unsigned char automap_drawn_sectors[];
extern const volatile unsigned char show_2d_sectors[], pow2char[];
extern const volatile char sector[], wall[];

void automap_viewport_area(void)
{
    Dword l, t, r, b;
    esi(from_ebx());
    edx(from_ecx());
    l = ecx(window_left);
    b = eax(window_bottom);
    ebx(0);
    t = edi(window_top);
    permanent_sprite_phase = from_ebx();
    r = ebx(window_right);
    b = eax(b + 1);
    r = ebx(r + 1);
    b = eax(b - t);
    r = ebx(r - l);
    eax(b * r);
    ecx(numsectors);
}

void automap_drawn_sector_clear_inputs(void)
{
    Dword words = ecx(from_ecx() + 31);
    edi((Dword)automap_drawn_sectors);
    ecx((long)words >> 5);
}

void automap_fixed_clip_window(void)
{
    volatile AutomapFrame frame;
    Dword r, b, angle, i;
    frame.left = eax(eax(window_left) << 16);
    frame.top = eax(eax(window_top) << 16);
    r = eax(window_right);
    r = eax(r + 1);
    r = eax(r << 16);
    i = edi(1536);
    r = eax(r - 1);
    angle = ecx(from_dx());
    frame.right = r;
    b = eax(window_bottom);
    i = edi(i - angle);
    b = eax(b + 1);
    i = edi(i & 2047);
    b = eax(b << 16);
    edi(i + from_edi());
    b = eax(b - 1);
    ebx(from_esi());
    frame.bottom = b;
}

void automap_cosine_dividend(void)
{
    const volatile short *component = (const volatile short *)((const volatile char *)sintable + from_edi());
    ax(*component);
    ebx(from_ebx() << 8);
    eax(from_ax());
    edx(from_eax());
    edx((long)from_edx() >> 4);
    eax(from_eax() << 28);
}

void automap_sine_dividend(void)
{
    volatile AutomapFrame frame;
    Dword i;
    frame.inverse_cosine = from_eax();
    eax(2048);
    eax(from_eax() - from_ecx());
    i = ecx(from_eax());
    i = ecx(i & 2047);
    i = ecx(i + from_ecx());
    ax(*(const volatile short *)((const volatile char *)sintable + i));
    eax(from_ax());
    edx(from_eax());
    edx((long)from_edx() >> 4);
    eax(from_eax() << 28);
}

void automap_sine_scale_inputs(void)
{
    volatile AutomapFrame frame;
    frame.inverse_sine = from_eax();
    ax(*(const volatile short *)((const volatile char *)sintable + from_ecx()));
    eax(from_ax());
}

void automap_cosine_scale_inputs(void)
{
    volatile AutomapFrame frame;
    frame.scaled_sine = from_eax();
    ax(*(const volatile short *)((const volatile char *)sintable + from_edi()));
    eax(from_ax());
}

void automap_aspect_sine_inputs(void)
{
    volatile AutomapFrame frame;
    ebx(viewingrange);
    ecx(from_eax());
    frame.scaled_cosine = from_eax();
    eax(from_ebp());
}

void automap_aspect_cosine_inputs(void)
{
    volatile AutomapFrame frame;
    ebx(viewingrange);
    frame.aspect_sine = from_eax();
    eax(from_ecx());
}

void automap_save_aspect_cosine(void)
{
    volatile AutomapFrame frame;
    frame.aspect_cosine = from_eax();
}

int automap_uses_planar_output(void)
{
    extern const volatile Dword vidoption;
    return (long)vidoption > 0;
}

void automap_start_sector_walk(void)
{
    volatile AutomapFrame frame;
    edx(0);
    ecx((Dword)sector);
    frame.sector_index = from_edx();
    frame.sprite_count = from_edx();
    frame.sector_record = (const volatile char *)from_ecx();
}

int automap_sector_is_visible(void)
{
    Dword n = eax(from_esi());
    n = eax((long)n >> 3);
    edx(0);
    dl(show_2d_sectors[n]);
    n = eax(from_esi());
    n = eax(n & 7);
    al(pow2char[n]);
    return (eax((unsigned char)from_al()) & from_edx()) != 0;
}

void automap_start_wall_walk(void)
{
    volatile AutomapFrame frame;
    const volatile short *record = (const volatile short *)eax((Dword)frame.sector_record);
    Dword first = eax(record[0]);
    frame.first_wall = first;
    record = (const volatile short *)eax((Dword)frame.sector_record);
    eax(record[1]);
    edx((Dword)wall);
    frame.wall_count = from_eax();
    first = eax(frame.first_wall);
    edi(0);
    first = eax(first << 5);
    frame.vertex_count = from_edi();
    first = edx(from_edx() + first);
    frame.clip_flags = from_edi();
    frame.wall_record = (const volatile char *)first;
}
