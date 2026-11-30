/* Prepare the selected floor-sprite tile and update its picking result. */
typedef unsigned long Word;
typedef struct {
    unsigned char pad0[4];
    long shift;
    unsigned char before_mapping[0x14];
    Word saved_origin;
    unsigned char before_bounds[0x28];
    long last, first;
    unsigned char pad1[0x10];
    Word tile_width;
    Word flags;
    unsigned char pad2[0x30];
    Word sector;
    unsigned char pad3[4];
    const volatile unsigned char *sprite_sector;
    unsigned char pad4[0x18];
    Word tile, owner;
} FloorMaterialFrame;

extern const volatile long picking_x;
extern volatile short selected_sector, selected_wall, selected_kind, picking_state, globalpicnum;
extern volatile Word globalorientation, globalbufplc, globalvis, globalhisvis;
extern const volatile Word waloff[];
extern volatile unsigned char walock[], gotpic[];
extern const volatile unsigned char pow2char[];

extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned char in_bl(unsigned char), in_dl(unsigned char);
#pragma aux in_bl = "" parm [bl] value [bl] modify exact [];
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
extern void use_frame(volatile FloorMaterialFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];

#pragma aux floor_pick_after_first parm [eax];
int floor_pick_after_first(long first)
{
    volatile FloorMaterialFrame frame;
    long x;
    use_frame(&frame);
    frame.first = first;
    first = in_esi(frame.first);
    x = in_eax(picking_x);
    return x >= first;
}

#pragma aux floor_pick_before_last parm [eax] [edx];
int floor_pick_before_last(long x, long last)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.last = last;
    return x <= frame.last;
}

#pragma aux record_floor_material_pick parm [eax] [edx];
void record_floor_material_pick(Word sector, Word owner)
{
    volatile FloorMaterialFrame frame;
    Word kind, active;
    use_frame(&frame);
    frame.sector = sector;
    frame.owner = owner;
    sector = in_eax(frame.sector);
    kind = in_ecx(3);
    active = in_esi(1);
    selected_sector = (short)sector;
    selected_kind = (short)kind;
    owner = in_eax(frame.owner);
    picking_state = (short)active;
    selected_wall = (short)owner;
}

#pragma aux set_floor_orientation parm [eax];
void set_floor_orientation(Word flags)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.flags = flags;
    globalorientation = frame.flags;
}

#pragma aux bounded_floor_picture parm [eax];
int bounded_floor_picture(Word tile)
{
    volatile FloorMaterialFrame frame;
    short number;
    use_frame(&frame);
    frame.tile = tile;
    tile = in_eax(frame.tile);
    globalpicnum = (short)tile;
    number = in_ax((short)tile);
    return ((Word)(long)number & 0xfffff000UL) == 0;
}

void use_floor_picture_zero(void)
{
    globalpicnum = (short)in_edi(0);
}

int floor_picture_cached(void)
{
    long picture = in_edx(globalpicnum);
    return waloff[picture] != 0;
}

extern void loadtile(long);
#pragma aux loadtile parm [eax] modify exact [eax ebx ecx edx esi edi];

#pragma aux load_floor_picture parm [edx];
void load_floor_picture(long picture)
{
    loadtile(picture);
}

#pragma aux touch_floor_picture value [eax];
long touch_floor_picture(void)
{
    long picture = in_ax(globalpicnum);
    in_ebx(picture);
    if (walock[picture] < 200)
        walock[picture] = 199;
    return picture;
}

#pragma aux mark_floor_picture parm [eax] [ebx];
void mark_floor_picture(Word picture, Word bit)
{
    unsigned char flags, mask;
    picture = in_eax(picture >> 3);
    bit = in_ebx(bit & 7UL);
    flags = in_dl(gotpic[picture]);
    mask = in_bl(pow2char[bit]);
    gotpic[picture] = in_dl(flags | mask);
}

void publish_floor_texture(void)
{
    Word picture = in_eax(globalpicnum);
    globalbufplc = in_eax(waloff[picture]);
    globalhisvis = in_eax(globalvis);
}


extern unsigned char in_ch(unsigned char);
#pragma aux in_ch = "" parm [ch] value [ch] modify exact [];
extern unsigned char sector_visibility_in_ch(void);
#pragma aux sector_visibility_in_ch = "" value [ch] modify exact [];

#pragma aux floor_sector_has_visibility parm [eax];
int floor_sector_has_visibility(const volatile unsigned char *sector)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.sprite_sector = sector;
    sector = (const volatile unsigned char *)in_eax((Word)frame.sprite_sector);
    return in_ch(sector[32]) != 0;
}

extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];

#pragma aux floor_visibility_factor value [eax];
Word floor_visibility_factor(void)
{
    unsigned char visibility = in_al(sector_visibility_in_ch());
    in_ebx(0);
    visibility = in_al(visibility + 16);
    in_bl(visibility);
    return globalhisvis;
}

#pragma aux publish_floor_visibility parm [eax];
void publish_floor_visibility(Word visibility)
{
    globalhisvis = visibility;
}

extern Word width_shift_in_ebp(void);
#pragma aux width_shift_in_ebp = "" value [ebp] modify exact [];
extern void msethlineshift(Word, Word), tsethlineshift(Word, Word);
#pragma aux msethlineshift parm [eax] [ebx] modify exact [eax ebx ecx edx];
#pragma aux tsethlineshift parm [eax] [ebx] modify exact [eax ebx ecx edx];
extern void ceilspritescan(long, long);
#pragma aux ceilspritescan parm [eax] [edx] modify exact [eax ebx ecx edx esi edi];

#define LINE_SHIFT(name, callee)  \
    void name(Word shift)         \
    {                            \
        volatile FloorMaterialFrame frame; \
        Word y; \
        use_frame(&frame); \
        frame.shift = shift; \
        y = in_ebx(frame.shift); \
        callee(width_shift_in_ebp(), y); \
    }

#pragma aux setup_opaque_floor_line parm [eax];
LINE_SHIFT(setup_opaque_floor_line, msethlineshift)
#pragma aux setup_translucent_floor_line parm [eax];
LINE_SHIFT(setup_translucent_floor_line, tsethlineshift)

#pragma aux scan_floor_sprite parm [eax] [edx];
void scan_floor_sprite(long first, long last)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.first = first;
    frame.last = last;
    last = in_edx(frame.last);
    first = in_eax(frame.first);
    ceilspritescan(first, last - 1);
}

extern const volatile unsigned char picsiz[];
extern const volatile Word pow2long[], half_view_width;
extern volatile Word mapped_floor_side, mapped_floor_depth;
extern volatile Word floor_map_column_x, floor_map_column_y, floor_map_row_x, floor_map_row_y;
extern Word from_ebp(void), from_ecx(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];

#pragma aux read_floor_picture_in_ebp value [ebp];
long read_floor_picture_in_ebp(void)
{
    return globalpicnum;
}

#pragma aux read_floor_tile_bits value [ebp];
Word read_floor_tile_bits(void)
{
    return picsiz[from_ebp()];
}

#pragma aux floor_tile_height_bits value [eax];
Word floor_tile_height_bits(void)
{
    return ((long)from_ebp() >> 4) & 15UL;
}

#pragma aux floor_tile_width_bits value [ebp];
Word floor_tile_width_bits(void)
{
    return from_ebp() & 15UL;
}

#pragma aux save_floor_shift parm [eax];
void save_floor_shift(Word shift)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.shift = shift;
}

#pragma aux floor_nominal_width parm [ecx] value [eax];
int floor_nominal_width(Word width)
{
    return width == pow2long[from_ebp()];
}

#pragma aux read_floor_tile_width parm [eax] value [ebx];
Word read_floor_tile_width(Word width)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.tile_width = width;
    return frame.tile_width;
}

#pragma aux floor_next_width_shift value [ebp];
Word floor_next_width_shift(void)
{
    return from_ebp() + 1UL;
}

extern Word width_in_ebx(void);
#pragma aux width_in_ebx = "" value [ebx] modify exact [];
extern void width_scale_inputs(Word, Word, Word);
#pragma aux width_scale_inputs = "" parm [eax] [ecx] [ebx] modify exact [];

void scale_floor_column_x(void)
{
    Word value = in_eax(floor_map_column_x);
    width_scale_inputs(value, from_ebp(), width_in_ebx());
}

#pragma aux publish_floor_column_x parm [eax];
void publish_floor_column_x(Word value)
{
    floor_map_column_x = value;
}

#pragma aux read_floor_column_y value [eax];
Word read_floor_column_y(void)
{
    return floor_map_column_y;
}

#pragma aux publish_floor_column_y parm [eax];
void publish_floor_column_y(Word value)
{
    floor_map_column_y = value;
}

void floor_column_origin_inputs(void)
{
    volatile FloorMaterialFrame frame;
    Word x, y;
    use_frame(&frame);
    x = in_eax(mapped_floor_side);
    y = in_ecx(mapped_floor_depth);
    in_esi(floor_map_column_y);
    frame.saved_origin = x;
    in_ebx(y);
    in_edi(frame.saved_origin);
    in_eax(floor_map_column_x);
}

#pragma aux floor_row_origin_inputs parm [eax];
void floor_row_origin_inputs(Word column_origin)
{
    mapped_floor_side = column_origin;
    column_origin = in_esi(column_origin);
    in_ebx(from_ecx());
    column_origin = in_esi(0UL - column_origin);
    in_eax(floor_map_row_x);
    mapped_floor_side = column_origin;
    in_esi(floor_map_row_y);
}

#pragma aux finalize_floor_mapping parm [eax] [ecx];
int finalize_floor_mapping(Word row_origin, Word flags)
{
    volatile FloorMaterialFrame frame;
    Word a, b, viewport;
    use_frame(&frame);
    frame.flags = flags;
    b = in_edx(floor_map_column_y);
    mapped_floor_depth = row_origin;
    row_origin = in_edi(row_origin);
    a = in_eax(floor_map_column_x);
    a = in_edx(a - b);
    viewport = in_eax(half_view_width);
    a = in_edx(a * viewport);
    b = in_ebx(floor_map_row_y);
    viewport = in_eax(floor_map_row_x);
    floor_map_column_x = a;
    a = in_edx(half_view_width);
    viewport = in_eax(viewport - b);
    viewport = in_eax(viewport * a);
    row_origin = in_edi(0UL - row_origin);
    floor_map_row_x = viewport;
    flags = in_al(*(const volatile unsigned char *)&frame.flags);
    mapped_floor_depth = row_origin;
    return (flags & 2) != 0;
}

#pragma aux compare_original_floor_width parm [eax] value [ecx];
Word compare_original_floor_width(Word width)
{
    volatile FloorMaterialFrame frame;
    use_frame(&frame);
    frame.tile_width = width;
    return frame.tile_width;
}

extern void keep_drawsprite_frame(volatile unsigned char *);
#pragma aux keep_drawsprite_frame = "" parm [edi] modify exact [];

void release_drawsprite_frame(void)
{
    volatile unsigned char frame[0xc8];
    keep_drawsprite_frame(frame);
}
