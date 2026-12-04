/* Clip automap floor sprites and set their texture, shading and visibility. */
typedef unsigned long Dword;
typedef struct {
    Dword origin_y, origin_x, y_repeat, sprite_cosine;
    Dword tile_width, x0, sort_gap, intermediate;
    Dword x3, y3, y2, x2, x1, y1, sprite_sine, reference_y, y0, reference_x;
    Dword inverse_sine, inverse_cosine, first_wall, scaled_cosine, scaled_sine;
    Dword aspect_sine, aspect_cosine, bottom, left, top, right;
    const volatile char *sector_record;
    Dword sector_index, sprite_record, wall_count, vertex_count, sprite_count;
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

typedef struct {
    Dword x, y, z;
    short status, tile;
    unsigned char before_scale[4];
    unsigned char x_repeat, y_repeat;
    signed char x_offset, y_offset;
    short sector, list;
    short angle, owner;
    unsigned char motion[12];
} AutomapSprite;

extern const volatile Dword presentation_height, waloff[], palookup[], globalvis;
extern const volatile short numpalookups, tilesizx[];
extern volatile short globalpicnum;
extern volatile Dword globalbufplc, globalshade, globvis, asm3;
extern volatile unsigned char automap_texture_flags;
extern unsigned char ah(unsigned char), bl(unsigned char), ch(unsigned char);
extern unsigned char from_bl(void), from_ch(void);
extern unsigned short dx(unsigned short);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_ch = "" value [ch] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];

extern Dword clip_automap_polygon(Dword, Dword);
#pragma aux clip_automap_polygon parm [eax] [edx] value [eax] modify exact [eax edx];

int automap_sprite_polygon_needs_clip(void)
{
    volatile AutomapFrame frame;
    Dword center = edx(presentation_height);
    const volatile unsigned char *flags = (const volatile unsigned char *)&frame.clip_flags;
    center = edx(center << 15);
    eax(from_eax() + center);
    bl(*flags);
    frame.reference_y = from_eax();
    return (from_bl() & 15) != 0;
}

int automap_clip_sprite_polygon(void)
{
    volatile AutomapFrame frame;
    Dword count = eax(4);
    Dword flags = edx(from_ebp());
    count = clip_automap_polygon(count, flags);
    frame.vertex_count = count;
    return (long)from_eax() < 3;
}

int automap_sprite_tile_out_of_range(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)eax(frame.sprite_record);
    ax(sprite->tile);
    globalpicnum = from_ax();
    eax(from_ax());
    return (from_eax() & ~4095ul) != 0;
}

void automap_replace_invalid_sprite_tile(void)
{
    globalpicnum = (short)edi(0);
}

int automap_has_sprite_tile_width(void)
{
    Dword tile = ebx(globalpicnum);
    Dword offset = eax(tile + tile);
    return *(const volatile short *)((const volatile char *)tilesizx + offset) > 0;
}

int automap_has_sprite_tile_height(void)
{
    extern const volatile short tilesizy[];
    return *(const volatile short *)((const volatile char *)tilesizy + from_eax()) > 0;
}

int automap_sprite_tile_has_animation(void)
{
    extern const volatile unsigned char picanm[];
    return (picanm[4 * from_ebx()] & 0xc0) != 0;
}

void automap_sprite_animation_inputs(void)
{
    volatile AutomapFrame frame;
    edx(*(const volatile short *)&frame.sector_index);
    eax(from_ebx());
}

void automap_sprite_texture_sector(void)
{
    volatile AutomapFrame frame;
    Dword tile = eax(globalpicnum);
    Dword texture = eax(waloff[tile]);
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)edx(frame.sprite_record);
    Dword index, offset;
    globalbufplc = texture;
    index = edx(sprite->sector);
    offset = eax(index);
    offset = eax(offset << 2);
    offset = eax(offset + index);
    offset = eax(offset << 3);
    dx(*(const volatile short *)(sector + offset + 12));
}

void automap_sprite_ceiling_shade(void)
{
    eax(*(const volatile signed char *)(sector + from_eax() + 20));
}

void automap_sprite_floor_shade(void)
{
    eax(*(const volatile signed char *)(sector + from_eax() + 28));
}

int automap_sprite_shade_under_palette_limit(void)
{
    volatile AutomapFrame frame;
    const volatile signed char *sprite = (const volatile signed char *)eax(frame.sprite_record);
    Dword base, value, limit;
    globalshade = from_eax();
    base = ecx(globalshade);
    value = eax(sprite[16]);
    limit = edx(numpalookups);
    value = eax(value + base);
    limit = edx(limit - 1);
    value = eax(value + 6);
    return (long)value < (long)limit;
}

int automap_sprite_shade_is_positive(void)
{
    return (long)from_eax() > 0;
}

int automap_sprite_shade_under_final_limit(void)
{
    volatile AutomapFrame frame;
    const volatile signed char *sprite = (const volatile signed char *)eax(frame.sprite_record);
    Dword base = esi(globalshade);
    Dword value = eax(sprite[16]);
    Dword limit = edx(numpalookups);
    value = eax(value + base);
    limit = edx(limit - 1);
    value = eax(value + 6);
    return (long)value < (long)limit;
}

void automap_use_max_sprite_shade(void)
{
    eax(from_edx());
}

void automap_use_zero_sprite_shade(void)
{
    eax(0);
}

int automap_sprite_palette_and_visibility(void)
{
    volatile AutomapFrame frame;
    const volatile unsigned char *sprite = (const volatile unsigned char *)ebx(frame.sprite_record);
    const volatile unsigned char *viewer_sector;
    Dword shade = from_eax(), palette;
    globalshade = shade;
    edx(0);
    dl(sprite[0x11]);
    shade = eax(shade << 8);
    palette = edx(palookup[from_edx()]);
    palette = edx(palette + shade);
    globvis = eax(globalvis);
    viewer_sector = (const volatile unsigned char *)eax((Dword)frame.sector_record);
    asm3 = palette;
    ch(viewer_sector[0x20]);
    return from_ch() != 0;
}

void automap_sprite_final_visibility(void)
{
    globvis = from_eax();
}
