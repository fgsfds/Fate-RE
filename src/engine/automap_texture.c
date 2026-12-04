/* Set automap floor shade, visibility and unaligned texture vectors. */
typedef unsigned long Dword;
typedef struct {
    Dword origin_y, origin_x;
    unsigned char before_reference_y[0x34];
    Dword reference_y, unused_40, reference_x;
    Dword inverse_sine, inverse_cosine, first_wall, scaled_cosine, scaled_sine;
    Dword aspect_sine, aspect_cosine, bottom, left, top, right;
    const volatile char *sector_record;
    Dword sector_index, previous_index, wall_count, vertex_count, sprite_count;
    const volatile char *wall_record;
    Dword corner_x, delta_y, clip_flags;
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

extern const volatile short globalpicnum, numpalookups;
extern const volatile Dword waloff[], globalvis;
extern volatile Dword globalbufplc, globalshade, globvis;
extern volatile Dword globalposx, globalposy;
extern volatile Dword automap_texture_x_vector, automap_texture_y_vector;
extern volatile Dword automap_texture_cross_vector;
extern const volatile Dword globalorientation;
extern volatile unsigned char automap_texture_flags;

extern unsigned char cl(unsigned char), ch(unsigned char), from_cl(void), from_ch(void);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
#pragma aux from_ch = "" value [ch] modify exact [];

int automap_floor_shade_below_palette_max(void)
{
    volatile AutomapFrame frame;
    Dword tile = eax(globalpicnum);
    Dword texture = eax(waloff[tile]);
    Dword max_shade = edx(numpalookups);
    const volatile signed char *record;
    globalbufplc = texture;
    record = (const volatile signed char *)eax((Dword)frame.sector_record);
    max_shade = edx(max_shade - 1);
    return (long)eax(record[0x1c]) < (long)max_shade;
}

void automap_use_palette_max_shade(void)
{
    eax(from_edx());
}

int automap_floor_shade_is_positive(void)
{
    return (long)from_eax() > 0;
}

int automap_palette_limit_below_sector_shade(void)
{
    volatile AutomapFrame frame;
    Dword max_shade = eax(numpalookups);
    const volatile signed char *record = (const volatile signed char *)edx((Dword)frame.sector_record);
    max_shade = eax(max_shade - 1);
    return (long)edx(record[0x1c]) >= (long)max_shade;
}

void automap_use_sector_shade(void)
{
    eax(from_edx());
}

void automap_clear_floor_shade(void)
{
    eax(0);
}

int automap_floor_changes_visibility(void)
{
    volatile AutomapFrame frame;
    const volatile unsigned char *record = (const volatile unsigned char *)eax((Dword)frame.sector_record);
    globalshade = from_eax();
    globvis = eax(globalvis);
    eax((Dword)record);
    cl(record[0x20]);
    return from_cl() != 0;
}

void automap_save_scaled_visibility(void)
{
    globvis = from_eax();
}

int automap_uses_wall_aligned_texture(void)
{
    ch(0);
    al((unsigned char)globalorientation);
    automap_texture_flags = from_ch();
    return (from_al() & 0x40) != 0;
}

void automap_build_unaligned_axes(void)
{
    volatile AutomapFrame frame;
    globalposx = eax(frame.origin_x);
    automap_texture_x_vector = eax(frame.inverse_cosine);
    automap_texture_cross_vector = eax(frame.inverse_sine);
    globalposy = eax(frame.origin_y);
    automap_texture_y_vector = eax(frame.inverse_cosine);
    eax(frame.inverse_sine);
}
