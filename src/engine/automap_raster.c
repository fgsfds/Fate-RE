/* Set automap floor texture dimensions, orientation and panning. */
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

extern const volatile short globalpicnum;
extern const volatile unsigned char picsiz[];
extern volatile unsigned char tile_x_shift, tile_y_shift;
extern const volatile Dword globalorientation, globalbufplc;
extern volatile Dword globalx1, globalx2, globaly1, globaly2, globalposx, globalposy, asm1, asm2;

extern unsigned char bl(unsigned char), cl(unsigned char), dh(unsigned char), ah(unsigned char);
extern unsigned char from_bl(void), from_cl(void), from_dl(void), from_dh(void), from_ah(void);
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_dh = "" value [dh] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
extern void sethlinesizes(Dword, Dword, Dword);
#pragma aux sethlinesizes parm [eax] [ebx] [ecx] modify exact [eax ebx ecx edx esi edi];
extern void fillpolygon(Dword);
#pragma aux fillpolygon parm [eax] modify exact [eax];

int automap_floor_needs_double_scale(void)
{
    Dword tile;
    globaly2 = from_eax();
    tile = eax(globalpicnum);
    dl(picsiz[tile]);
    dl(from_dl() & 15);
    dh(8);
    dh(from_dh() - from_dl());
    al(picsiz[tile]);
    tile_x_shift = from_dh();
    eax((unsigned char)from_al());
    edx(8);
    eax((long)from_eax() >> 4);
    edx(from_edx() - from_eax());
    ah((unsigned char)globalorientation);
    tile_y_shift = from_dl();
    return (from_ah() & 8) != 0;
}

void automap_double_floor_scale(void)
{
    ++tile_x_shift;
    ++tile_y_shift;
}

int automap_setup_opaque_floor_spans(void)
{
    Dword tile = eax(globalpicnum);
    ebx(0);
    ecx(globalbufplc);
    bl(picsiz[tile]);
    al(picsiz[tile]);
    ebx((long)from_ebx() >> 4);
    al(from_al() & 15);
    eax((unsigned char)from_al());
    sethlinesizes(from_eax(), from_ebx(), from_ecx());
    eax(globalorientation);
    eax(from_eax() & 4);
    return from_eax() != 0;
}

void automap_exchange_floor_origin(void)
{
    volatile AutomapFrame frame;
    frame.clip_flags = eax(globalposx);
    globalposx = eax(globalposy);
    edi(from_eax());
    globalposy = eax(frame.clip_flags);
}

#pragma aux automap_keep_original_x_origin value [ebp];
Dword automap_keep_original_x_origin(void)
{
    return from_eax();
}

void automap_exchange_floor_axes(void)
{
    volatile AutomapFrame frame;
    frame.clip_flags = eax(globalx2);
    globalx2 = eax(globaly1);
    globaly1 = eax(frame.clip_flags);
    frame.clip_flags = eax(globalx1);
    eax(globaly2);
    edi(0u - from_edi());
    globalx1 = from_eax();
    eax(0u - from_eax());
    globalposx = from_edi();
    globalx1 = from_eax();
    eax(frame.clip_flags);
}

#pragma aux automap_negate_origin_in_ebp value [ebp];
Dword automap_negate_origin_in_ebp(void)
{
    return 0u - from_ebp();
}

void automap_finish_floor_exchange(void)
{
    edx(from_eax());
    globaly2 = from_eax();
    edx(0u - from_edx());
    globalposy = from_ebp();
    globaly2 = from_edx();
}

int automap_floor_mirrors_x(void)
{
    eax(globalorientation);
    eax(from_eax() & 16);
    return from_eax() != 0;
}

void automap_mirror_floor_x(void)
{
    Dword x = ebx(globalx1);
    Dword y = ecx(globaly1);
    Dword origin = esi(globalposx);
    x = ebx(0u - x);
    y = ecx(0u - y);
    origin = esi(0u - origin);
    globalx1 = x;
    globaly1 = y;
    globalposx = origin;
}

int automap_floor_mirrors_y(void)
{
    eax(globalorientation);
    eax(from_eax() & 32);
    return from_eax() != 0;
}

void automap_mirror_floor_y_inputs(void)
{
    edi(globalx2);
}

#pragma aux automap_read_floor_y_axis value [ebp];
Dword automap_read_floor_y_axis(void)
{
    return globaly2;
}

void automap_mirror_floor_y_origin(void)
{
    eax(globalposy);
    edi(0u - from_edi());
}

void automap_store_mirrored_floor_y(void)
{
    eax(0u - from_eax());
    globalx2 = from_edi();
    globaly2 = from_ebp();
    globalposy = from_eax();
}

void automap_scale_floor_texture_steps(void)
{
    al(tile_x_shift);
    edx(globaly1);
    cl(from_al());
    asm1 = edx(from_edx() << (from_cl() & 31));
    dl(tile_y_shift);
    ebx(globalx2);
    cl(from_dl());
    asm2 = ebx(from_ebx() << (from_cl() & 31));
    cl(from_al());
    ebx(globalx1);
    ebx(from_ebx() << (from_cl() & 31));
    esi(globaly2);
    globalx1 = from_ebx();
}

void automap_apply_floor_panning_x(void)
{
    volatile AutomapFrame frame;
    const volatile unsigned char *sector;
    cl(from_dl());
    sector = (const volatile unsigned char *)ebx((Dword)frame.sector_record);
    edx(globalposx);
    esi(from_esi() << (from_cl() & 31));
    ecx(0);
    globaly2 = from_esi();
    cl(from_al());
    eax(0);
    ecx(from_ecx() + 20);
    al(sector[0x1e]);
    edx(from_edx() << (from_cl() & 31));
    eax(from_eax() << 24);
    ecx(0);
    edx(from_edx() + from_eax());
    cl(tile_y_shift);
    globalposx = from_edx();
}

void automap_apply_floor_panning_y(void)
{
    volatile AutomapFrame frame;
    const volatile unsigned char *sector = (const volatile unsigned char *)from_ebx();
    eax(0);
    ecx(from_ecx() + 20);
    al(sector[0x1f]);
    edx(globalposy);
    eax(from_eax() << 24);
    edx(from_edx() << (from_cl() & 31));
    edx(from_edx() - from_eax());
    eax(frame.vertex_count);
    globalposy = from_edx();
    fillpolygon(from_eax());
}
