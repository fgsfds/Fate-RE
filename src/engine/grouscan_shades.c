/* Clip sloped-plane columns and maintain their palette addresses. */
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
    Dword padding[15], palette_bias, top, bottom, column, shade_addresses;
    Dword shade_step, shade_palette, far_depth, near_depth, far_shade_address;
    unsigned char use_ceiling_clip;
} SlopeShadeFrame;

extern const volatile short slope_clip_top[], slope_clip_bottom[], slope_ceiling_clip[], slope_floor_clip[];
extern volatile Dword slope_shade_columns[], slope_reciprocal_scratch;
extern const volatile Dword globalshade, globvis;
extern short ax(short), bx(short), dx(short), di(short), from_ax(void), from_bx(void), from_dx(void), from_di(void);
extern unsigned char bh(unsigned char), from_bh(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux di = "" parm [di] value [di] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux from_bh = "" value [bh] modify exact [];

extern Dword getpalookup(Dword, Dword);
#pragma aux getpalookup parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];

int slope_column_uses_ceiling_clip(void)
{
    volatile SlopeShadeFrame frame;
    bh(frame.use_ceiling_clip);
    eax(from_eax() + from_eax());
    return from_bh() != 0;
}

int slope_floor_upper_bound_from_sprite(void)
{
    volatile SlopeShadeFrame frame;
    edx(*(const volatile short *)((const volatile unsigned char *)slope_clip_top + from_eax()));
    bx(*(const volatile short *)((const volatile unsigned char *)slope_floor_clip + from_eax()));
    frame.top = from_edx();
    dx(*(const volatile short *)((const volatile unsigned char *)slope_clip_bottom + from_eax()));
    return from_dx() >= from_bx();
}

void slope_use_unclipped_floor_end(void) { eax(from_edx()); }
void slope_use_sprite_floor_end(void) { eax(from_ebx()); }
void slope_sign_extend_clip_bound(void) { eax(from_ax()); }

int slope_ceiling_top_from_sprite(void)
{
    dx(*(const volatile short *)((const volatile unsigned char *)slope_clip_top + from_eax()));
    di(*(const volatile short *)((const volatile unsigned char *)slope_ceiling_clip + from_eax()));
    return from_dx() <= from_di();
}

void slope_use_unclipped_ceiling_begin(void) { eax(from_edx()); }
void slope_use_sprite_ceiling_begin(void) { eax(from_edi()); }
void slope_record_ceiling_clip(void)
{
    volatile SlopeShadeFrame frame;
    frame.top = from_eax();
    eax(frame.column);
    eax(slope_clip_bottom[from_eax()]);
}

int slope_column_is_empty(void)
{
    volatile SlopeShadeFrame frame;
    eax(from_eax() - 1);
    frame.bottom = from_eax();
    eax(frame.top);
    ebx(frame.bottom);
    return (Coord)from_eax() > (Coord)from_ebx();
}
void slope_select_shade_range(void)
{
    volatile SlopeShadeFrame frame;
    eax(frame.palette_bias);
    edx(frame.top);
    eax((Coord)from_eax() >> 15);
    edi((Dword)slope_shade_columns);
    edx(from_edx() + from_eax());
    eax(from_eax() + from_ebx());
    edx(from_edx() << 2);
    eax(from_eax() << 2);
    edi(from_edi() + from_edx());
    edx((Dword)slope_shade_columns);
    edx(from_edx() + from_eax());
    frame.shade_addresses = from_edx();
}
int slope_need_nearer_shade(void) { return from_edi() <= from_ebp(); }
int slope_need_farther_shade(void)
{
    volatile SlopeShadeFrame frame;
    eax(frame.shade_addresses);
    return from_eax() >= frame.far_shade_address;
}
void slope_prepare_near_shade(void)
{
    volatile SlopeShadeFrame frame;
    eax(frame.near_depth);
    esi(globalshade);
    edx(globvis);
    slope_reciprocal_scratch = from_eax();
}
void slope_prepare_far_shade(void)
{
    volatile SlopeShadeFrame frame;
    eax(frame.far_depth);
    esi(globalshade);
    edx(globvis);
    slope_reciprocal_scratch = from_eax();
}
void slope_shade_visibility_multiplier(void) { ebx(from_edx()); }
void slope_choose_shade(void)
{
    edx(from_esi());
    eax(getpalookup(from_eax(), from_edx()));
}
void slope_write_near_shade(void)
{
    volatile SlopeShadeFrame frame;
    esi(frame.shade_palette);
    eax(from_eax() << 8);
    eax(from_eax() + from_esi());
    edx(frame.near_depth);
    *(volatile Dword *)from_ebp() = from_eax();
    edx(from_edx() - frame.shade_step);
}
#pragma aux slope_move_near_shade_pointer value [ebp];
Dword slope_move_near_shade_pointer(void) { return from_ebp() - 4; }
void slope_commit_near_shade_depth(void)
{
    volatile SlopeShadeFrame frame;
    frame.near_depth = from_edx();
}
void slope_write_far_shade(void)
{
    volatile SlopeShadeFrame frame;
    esi(frame.shade_palette);
    eax(from_eax() << 8);
    edx(frame.far_shade_address);
    eax(from_eax() + from_esi());
    edi(from_edx() + 4);
    *(volatile Dword *)from_edx() = from_eax();
    eax(frame.shade_step);
    edx(frame.far_depth);
    edx(from_edx() + from_eax());
    frame.far_shade_address = from_edi();
    frame.far_depth = from_edx();
}
