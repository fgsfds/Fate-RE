/* Prepare the lower wall texture, projected span, and floor clip profile.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_opposite[10];
    short opposite_wall, neighbor;
    short flags, tile;
    unsigned char before_shade[2];
    signed char shade;
    unsigned char palette, x_repeat, y_repeat, x_pan, y_pan;
} WallMaterial;
typedef struct {
    long wall_list, ceiling, floor;
    unsigned char before_visibility[20];
    unsigned char visibility;
} WallSector;
typedef struct {
    unsigned char before_clip_count[0x18];
    long clipped_count, sector_id, neighbor;
    const volatile WallSector *sector;
    union { long index; short number; } wall_id;
    const volatile WallSector *neighbor_sector;
    long left;
    unsigned char before_wall[8];
    const volatile WallMaterial *wall;
    long scan, edge;
    unsigned char before_closed[8];
    unsigned char closed;
} WallMaterialFrame;

extern volatile short picture, y_shift, visible_columns;
extern volatile Dword globalorientation, globalxpanning, globalypanning, globalpal, globalyscale, globalzd;
extern volatile Dword shade, wall_visibility;
extern const volatile Dword animation_flags[], base_wall_visibility, camera_z;
extern const volatile unsigned char orientation_low, orientation_high;
extern volatile short upper_plane_edge[], lower_clip_edge[];
extern volatile long occluder_count, occluded_scans[];
extern volatile unsigned char occlusion_type[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_ebx(void), from_edi(void);
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern Dword from_eax(void), from_edx(void), from_esi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char al(unsigned char), bh(unsigned char), bl(unsigned char), cl(unsigned char), ch(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
extern unsigned char read_cl(void);
#pragma aux read_cl = "" value [cl] modify exact [];
extern short ax(short), cx(short), dx(short), read_ax(void), read_bx(void), read_cx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
#pragma aux read_bx = "" value [bx] modify exact [];
#pragma aux read_cx = "" value [cx] modify exact [];
extern void material_frame(volatile WallMaterialFrame *);
#pragma aux material_frame = "" parm [ebx] modify exact [];

extern short upper_clip_edge[], projected_top[], profile_samples[];
extern long depth_columns[], texture_columns[];
extern volatile short initial_mask_count, profile_offsets[];
extern void wallscan(long, long, short *, short *, long *, long *);
extern void prepwall(long, const volatile WallMaterial *);
extern short si(short), bx(short);
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
extern Dword from_ecx(void);
#pragma aux from_ecx = "" value [ecx] modify exact [];

extern const volatile WallMaterial walls[];
extern short lower_plane_edge[], projected_bottom[];

void load_opposite_wall_tile(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword index, wall_offset;
    short tile;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    index = eax(wall->opposite_wall);
    wall = (const volatile WallMaterial *)edx((Dword)walls);
    frame.wall_id.index = index;
    wall_offset = eax(index * 32UL);
    wall = (const volatile WallMaterial *)edx((Dword)wall + wall_offset);
    globalorientation = eax(wall->flags);
    tile = ax(wall->tile);
    picture = tile;
    index = eax((long)tile);
    frame.wall = wall;
    if ((index & 0xfffff000UL) != 0)
        picture = bx(0);
}

void load_lower_wall_shade_and_palette(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword value;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    value = eax(wall->shade);
    wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
    shade = value;
    eax(0);
    al(wall->palette);
    globalpal = from_eax();
}

extern short di(short);
#pragma aux di = "" parm [di] value [di] modify exact [];
void complement_lower_wall_shift(void)
{
    Dword bits = eax(32);
    di(y_shift);
    bits = eax(bits - from_edi());
    y_shift = ax(bits);
}

#define LOWER_WALL_ORIGIN(name, side, anchor, pin_z, pin_scale) \
Dword name(void) \
{ \
    volatile WallMaterialFrame frame; \
    const volatile WallSector *sector; \
    Dword origin, z, scale; \
    material_frame(&frame); \
    sector = (const volatile WallSector *)edx((Dword)frame.side); \
    origin = eax(camera_z); \
    z = pin_z(sector->anchor); \
    scale = pin_scale(globalyscale); \
    origin = eax(origin - z); \
    return eax(origin * scale); \
}
LOWER_WALL_ORIGIN(lower_wall_neighbor_origin, neighbor_sector, floor, ebx, ecx)
LOWER_WALL_ORIGIN(lower_wall_own_origin, sector, ceiling, edi, edx)

#pragma aux prepwall parm [eax] [edx] modify exact [eax ecx edx];
void prepare_lower_wall_columns(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword scan, ready;
    material_frame(&frame);
    if (frame.clipped_count == 0) {
        wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
        scan = eax(frame.scan);
        ready = ebx(1);
        prepwall(scan, wall);
        frame.clipped_count = ready;
    }
}

void draw_lower_wall_span(void)
{
    volatile WallMaterialFrame frame;
    material_frame(&frame);
    wallscan(frame.left, (long)from_ebp(), projected_bottom, lower_plane_edge, depth_columns, texture_columns);
    esi(frame.left);
}

void read_lower_wall_clip_edge(void)
{
    volatile WallMaterialFrame frame;
    Dword offset = from_edi();
    short bottom, projected;
    material_frame(&frame);
    bottom = ax(*(const volatile short *)((const volatile unsigned char *)lower_plane_edge + offset));
    projected = dx(*(const volatile short *)((const volatile unsigned char *)projected_bottom + offset));
    if (bottom >= projected)
        eax(from_edx());
    frame.edge = eax(read_ax());
}

int lower_wall_lowers_clip(void)
{
    volatile WallMaterialFrame frame;
    Dword offset, edge, old;
    material_frame(&frame);
    offset = edi(from_esi() * 2UL);
    edge = edx(frame.edge);
    old = eax(*(const volatile short *)((const volatile unsigned char *)lower_clip_edge + offset));
    return (long)old > (long)edge;
}

void read_lower_edge_for_update(void)
{
    volatile WallMaterialFrame frame;
    material_frame(&frame);
    eax(frame.edge);
}

int camera_above_neighbor_floor(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallSector *sector;
    long camera;
    material_frame(&frame);
    sector = (const volatile WallSector *)edx((Dword)frame.neighbor_sector);
    camera = eax(camera_z);
    return camera <= sector->floor;
}

int lower_wall_profile_fits(void)
{
    volatile WallMaterialFrame frame;
    Dword left, count, used;
    material_frame(&frame);
    left = edi(frame.left);
    count = eax(from_ebp());
    count = eax(count - left);
    count = eax(count + 1);
    used = edx(initial_mask_count);
    frame.edge = count;
    count = eax(count + used);
    return (long)count < 51200L;
}

void set_lower_wall_profile_type(void)
{
    bl(2);
}
