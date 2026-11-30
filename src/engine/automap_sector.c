/* Clip automap sectors, queue floor sprites and select the floor material. */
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

typedef struct {
    unsigned char position[12];
    short status;
    unsigned char before_owner[16];
    short owner;
    unsigned char actor_fields[12];
} AutomapSprite;
extern const volatile short headspritesect[], nextspritesect[], automap_sprite_flags[];
extern const volatile AutomapSprite automap_sprites[];
extern volatile AutomapSprite automap_sorted_sprites[];
extern volatile Dword globalorientation, current_palookup;
extern const volatile Dword palookup[];
extern unsigned short dx(unsigned short);
extern unsigned char dh(unsigned char), ah(unsigned char), from_dl(void);
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
extern Dword clip_automap_polygon(Dword, Dword);
#pragma aux clip_automap_polygon parm [eax] [edx] value [eax] modify exact [eax edx];

int automap_wall_polygon_outside(void)
{
    volatile AutomapFrame frame;
    eax(frame.clip_flags);
    eax(from_eax() & 0xf0);
    return from_eax() != 0xf0;
}

int automap_polygon_needs_clip(void)
{
    volatile AutomapFrame frame;
    return (*(const volatile unsigned char *)&frame.clip_flags & 15) != 0;
}

int automap_clip_sector_polygon(void)
{
    volatile AutomapFrame frame;
    Dword flags = edx(frame.clip_flags);
    Dword count = eax(frame.vertex_count);
    count = clip_automap_polygon(count, flags);
    frame.vertex_count = count;
    return (long)from_eax() < 3;
}

void automap_first_sector_sprite(void)
{
    volatile AutomapFrame frame;
    eax(frame.sector_index);
    eax(headspritesect[from_eax()]);
}

int automap_sprite_is_floor_aligned(void)
{
    dx(automap_sprites[from_ebp()].status);
    dh(0);
    dl(from_dl() & 0x30);
    edx(from_dx());
    return (long)from_edx() == 32;
}

int automap_floor_sprite_excluded(void)
{
    Dword offset = from_eax();
    const volatile char *flag_bytes = (const volatile char *)automap_sprite_flags;
    ax(*(const volatile short *)(flag_bytes + offset));
    ah(0);
    al(from_al() & 0x48);
    eax(from_ax());
    return from_eax() == 0x48;
}

#pragma aux automap_read_sprite_count value [ebp];
Dword automap_read_sprite_count(void)
{
    volatile AutomapFrame frame;
    return frame.sprite_count;
}

void automap_queue_floor_sprite(void)
{
    volatile AutomapFrame frame;
    Dword index = from_ebp();
    edx(frame.clip_flags);
    automap_sorted_sprites[index].owner = from_dx();
    frame.sprite_count = eax(index + 1);
}

void automap_next_sector_sprite(void)
{
    volatile AutomapFrame frame;
    eax(frame.clip_flags);
    eax(nextspritesect[from_eax()]);
}

void automap_save_sector_sprite(void)
{
    volatile AutomapFrame frame;
    frame.clip_flags = from_eax();
}

#pragma aux automap_read_sector_sprite value [ebp];
Dword automap_read_sector_sprite(void)
{
    volatile AutomapFrame frame;
    return frame.clip_flags;
}

int automap_sector_sprite_exists(void)
{
    return (long)from_ebp() >= 0;
}

void automap_mark_sector_drawn(void)
{
    volatile AutomapFrame frame;
    Dword bit = edx(frame.sector_index);
    Dword index = eax(frame.sector_index);
    bit = edx(bit & 7);
    index = eax((long)index >> 3);
    dl(pow2char[bit]);
    automap_drawn_sectors[index] |= from_dl();
}

int automap_floor_is_parallax(void)
{
    volatile AutomapFrame frame;
    const volatile short *record = (const volatile short *)eax((Dword)frame.sector_record);
    globalorientation = eax(record[7]);
    return (*(const volatile unsigned char *)&globalorientation & 1) != 0;
}

int automap_floor_palette_changed(void)
{
    volatile AutomapFrame frame;
    const volatile unsigned char *record = (const volatile unsigned char *)edx((Dword)frame.sector_record);
    Dword index = eax(0);
    al(record[0x1d]);
    index = eax(from_eax() << 2);
    ebx(current_palookup);
    edx(*(const volatile Dword *)((const volatile char *)palookup + index));
    return from_edx() != from_ebx();
}

extern volatile short globalpicnum;
extern const volatile unsigned char walock[];
extern const volatile short tilesizx[], tilesizy[];
extern const volatile unsigned char picanm[];
extern const volatile Dword waloff[];
extern void setpalookupaddress(unsigned char *);
#pragma aux setpalookupaddress parm [eax] modify exact [eax];
extern long animateoffs(long, long);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax ecx edx];
extern void loadtile(long);
#pragma aux loadtile parm [eax] modify exact [eax ebx ecx edx esi edi];

void automap_change_floor_palette(void)
{
    Dword palette = eax(from_edx());
    current_palookup = from_edx();
    setpalookupaddress((unsigned char *)palette);
}

int automap_floor_tile_out_of_range(void)
{
    volatile AutomapFrame frame;
    const volatile short *record = (const volatile short *)eax((Dword)frame.sector_record);
    ax(record[12]);
    globalpicnum = from_ax();
    eax(from_ax());
    return (from_eax() & ~4095ul) != 0;
}

void automap_use_empty_tile(void)
{
    edx(0);
    globalpicnum = from_dx();
}

int automap_tile_is_locked(void)
{
    ax(globalpicnum);
    eax(from_ax());
    ebx(from_eax());
    return walock[from_eax()] >= 200;
}

int automap_tile_has_width(void)
{
    Dword tile = eax(globalpicnum);
    Dword offset = edx(tile + tile);
    return *(const volatile short *)((const volatile char *)tilesizx + offset) > 0;
}

int automap_tile_has_height(void)
{
    return *(const volatile short *)((const volatile char *)tilesizy + from_edx()) > 0;
}

int automap_tile_is_animated(void)
{
    return (picanm[4 * from_eax()] & 0xc0) != 0;
}

void automap_animate_floor_tile(void)
{
    volatile AutomapFrame frame;
    const volatile short *sector = (const volatile short *)&frame.sector_index;
    Dword index = edx(*sector);
    animateoffs((long)from_eax(), (long)index);
    globalpicnum += from_ax();
}

int automap_floor_tile_cached(void)
{
    eax(globalpicnum);
    return waloff[from_eax()] != 0;
}

void automap_load_floor_tile(void)
{
    loadtile((long)from_eax());
}
