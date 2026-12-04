/* Initialize the sloped-plane palette and column rasterizer. */
typedef unsigned long Dword;
typedef long Coord;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void), from_ebp(void);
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

typedef struct {
    Dword last_column, first_column, scratch08, scratch0c, destination_step;
    Dword scratch[10];
    Dword shade_bias, first_top, bottom, column, shade_addresses, shade_step, shade_palette;
    Dword far_depth, near_depth, far_shade_address;
    unsigned char floor;
} SlopeSetupFrame;

extern const volatile Dword globalzd, base_visibility, slope_raster_depth, slope_raster_depth_step;
extern const volatile Dword projection, viewingrange_reciprocal_scaled, globalpal, palookup[];
extern const volatile Dword waloff[], slope_row_stride, view_height;
extern const volatile short globalpicnum, slope_clip_top[], slope_ceiling_clip[];
extern const volatile unsigned char picsiz[];
extern volatile Dword asm1, globvis, slope_shade_columns[];
extern unsigned char al(unsigned char), bl(unsigned char), dh(unsigned char), dl(unsigned char);
extern unsigned char from_al(void), from_bl(void), from_dh(void), from_dl(void);
extern short dx(short), si(short), from_ax(void), from_dx(void), from_si(void);
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_dh = "" value [dh] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];

extern void setupslopevlin(Dword, Dword, Dword);
#pragma aux setupslopevlin parm [eax] [ebx] [ecx] modify exact [eax ebx ecx edx esi edi];

int slope_load_sector_visibility(void)
{
    const volatile unsigned char *sector = (const volatile unsigned char *)from_ebp();
    eax(globalzd);
    eax((Coord)from_eax() >> 13);
    edi(from_eax());
    asm1 = from_eax();
    edi(0UL - from_edi());
    eax(base_visibility);
    asm1 = from_edi();
    globvis = from_eax();
    dh(sector[32]);
    return from_dh() != 0;
}

void slope_prepare_sector_visibility_scale(void)
{
    al(from_dh());
    ebx(0);
    al(from_al() + 16);
    bl(from_al());
    eax(globvis);
}
void slope_apply_sector_visibility_scale(void) { globvis = from_eax(); }

void slope_prepare_depth_visibility_scale(void)
{
    volatile SlopeSetupFrame frame;
    ebx(frame.scratch[5]);
    eax(globvis);
}
void slope_prepare_projection_visibility_scale(void)
{
    ebx(viewingrange_reciprocal_scaled);
    globvis = from_eax();
}

void slope_select_palette_and_raster_setup(void)
{
    volatile SlopeSetupFrame frame;
    globvis = from_eax();
    eax(globalpal);
    eax(palookup[from_eax()]);
    frame.shade_palette = from_eax();
    eax(globalpicnum);
    edx(from_eax());
    ecx(slope_row_stride);
    edx(from_edx() ^ from_eax());
    ecx(0UL - from_ecx());
    dl(picsiz[from_eax()]);
    ebx(waloff[from_eax()]);
    esi(from_edx());
    al(from_dl());
    esi((Coord)from_esi() >> 4);
    al(from_al() & 15);
    esi(from_esi() << 8);
    eax(from_eax() & 255);
    eax(from_eax() + from_esi());
    setupslopevlin(from_eax(), from_ebx(), from_ecx());
    eax(globalzd);
    eax((Coord)from_eax() >> 16);
    ebx(projection);
    frame.shade_step = from_eax();
    eax(slope_raster_depth_step);
}

int slope_depth_step_is_positive(void)
{
    volatile SlopeSetupFrame frame;
    frame.destination_step = from_eax();
    return (Coord)from_eax() > 0;
}
void slope_set_increasing_shade_bias(void)
{
    volatile SlopeSetupFrame frame;
    frame.shade_bias = 0x20000;
}
void slope_set_decreasing_shade_bias(void)
{
    volatile SlopeSetupFrame frame;
    eax(0x7fc);
    eax(from_eax() - view_height);
    eax(from_eax() << 15);
    frame.shade_bias = from_eax();
}
int slope_first_column_uses_floor_mask(void)
{
    volatile SlopeSetupFrame frame;
    eax(frame.first_column);
    bl(frame.floor);
    eax(from_eax() + from_eax());
    return from_bl() != 0;
}
void slope_read_first_ceiling_clip(void)
{
    eax(*(const volatile short *)((const volatile unsigned char *)slope_clip_top + from_eax()));
}
int slope_first_column_uses_sprite_clip(void)
{
    dx(*(const volatile short *)((const volatile unsigned char *)slope_clip_top + from_eax()));
    si(*(const volatile short *)((const volatile unsigned char *)slope_ceiling_clip + from_eax()));
    return from_dx() <= from_si();
}
void slope_read_first_default_top(void) { eax(from_edx()); }
void slope_read_first_sprite_top(void) { eax(from_esi()); }
void slope_extend_first_top(void) { eax(from_ax()); }
void slope_prepare_first_column_depth(void)
{
    volatile SlopeSetupFrame frame;
    frame.first_top = from_eax();
    eax(frame.first_top);
    ebx(globalzd);
}
int slope_first_depth_is_increasing(void)
{
    volatile SlopeSetupFrame frame;
    edx(slope_raster_depth);
    edx((Coord)from_edx() >> 6);
    eax(from_eax() + from_edx());
    frame.near_depth = from_eax();
    eax(globalzd);
    edx(globalzd);
    eax((Coord)from_eax() >> 16);
    return (Coord)from_edx() > 0;
}
void slope_offset_near_depth_for_increase(void)
{
    volatile SlopeSetupFrame frame;
    frame.near_depth += from_eax();
}
void slope_offset_near_depth_for_decrease(void)
{
    volatile SlopeSetupFrame frame;
    frame.near_depth -= from_eax();
}
void slope_initialize_shade_depths(void)
{
    volatile SlopeSetupFrame frame;
    eax(frame.near_depth);
    esi(frame.shade_step);
    eax(from_eax() + from_esi());
    frame.far_depth = from_eax();
    eax(frame.shade_bias);
    edi(frame.first_top);
    eax((Coord)from_eax() >> 15);
    eax(from_eax() + from_edi());
}
#pragma aux slope_initial_shade_base value [ebp];
Dword slope_initial_shade_base(void) { return (Dword)slope_shade_columns; }
void slope_scale_initial_shade_offset(void) { eax(from_eax() << 2); }
#pragma aux slope_initial_shade_pointer value [ebp];
Dword slope_initial_shade_pointer(void) { return from_ebp() + from_eax(); }
void slope_initialize_column_pointer(void)
{
    volatile SlopeSetupFrame frame;
    eax(from_ebp() + 4);
    frame.far_shade_address = from_eax();
    eax(frame.first_column);
}
