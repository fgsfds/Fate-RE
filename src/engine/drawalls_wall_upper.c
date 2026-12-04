/* Prepare and clip an upper wall between adjacent sectors.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_flags[14];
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

void clear_upper_wall_tile(void)
{
    picture = si(0);
}

int set_upper_wall_scale(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword bits, scale;
    unsigned char anchor;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
    eax(0);
    al(wall->palette);
    bits = ecx(y_shift);
    globalpal = from_eax();
    eax(0);
    bits = ecx(bits - 19);
    al(wall->y_repeat);
    scale = eax(from_eax() << (bits & 31));
    anchor = cl(orientation_low);
    globalyscale = scale;
    return (anchor & 4) != 0;
}

#define UPPER_WALL_ORIGIN(name, field, pin_z, pin_scale) \
Dword name(void) \
{ \
    volatile WallMaterialFrame frame; \
    const volatile WallSector *sector; \
    Dword origin, sector_z, scale; \
    material_frame(&frame); \
    sector = (const volatile WallSector *)edx((Dword)frame.field); \
    origin = eax(camera_z); \
    sector_z = pin_z(sector->ceiling); \
    scale = pin_scale(globalyscale); \
    origin = eax(origin - sector_z); \
    return eax(origin * scale); \
}
UPPER_WALL_ORIGIN(upper_wall_neighbor_origin, neighbor_sector, edi, edx)
UPPER_WALL_ORIGIN(upper_wall_own_origin, sector, ecx, esi)

int apply_upper_wall_vertical_pan(void)
{
    Dword origin = eax(from_eax() << 8);
    Dword pan;
    unsigned char flip;
    globalzd = origin;
    pan = eax(globalypanning);
    origin = ebx(globalzd);
    pan = eax(pan << 24);
    origin = ebx(origin + pan);
    flip = ch(orientation_high);
    globalzd = origin;
    return (flip & 1) != 0;
}

void flip_upper_wall_vertical_pan(void)
{
    Dword scale = ecx(globalyscale), origin = esi(from_ebx());
    scale = ecx(0UL - scale);
    origin = esi(0UL - origin);
    globalyscale = scale;
    globalzd = origin;
}

void prepare_upper_wall_columns(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword ready;
    material_frame(&frame);
    if (frame.clipped_count == 0) {
        ready = eax(1);
        wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
        frame.clipped_count = ready;
        prepwall(frame.scan, wall);
    }
}

void draw_upper_wall_span(void)
{
    volatile WallMaterialFrame frame;
    material_frame(&frame);
    wallscan(frame.left, (long)from_ebp(), upper_clip_edge, projected_top, depth_columns, texture_columns);
    esi(frame.left);
}

void read_upper_wall_clip_edge(void)
{
    volatile WallMaterialFrame frame;
    Dword offset = from_edi();
    short top, projected;
    material_frame(&frame);
    top = ax(*(const volatile short *)((const volatile unsigned char *)upper_clip_edge + offset));
    projected = bx(*(const volatile short *)((const volatile unsigned char *)projected_top + offset));
    if (top <= projected)
        eax(from_ebx());
    frame.edge = eax(read_ax());
}

int upper_wall_raises_clip(void)
{
    volatile WallMaterialFrame frame;
    Dword offset, edge, old;
    material_frame(&frame);
    offset = edi(from_esi() * 2UL);
    edge = edx(frame.edge);
    old = eax(*(const volatile short *)((const volatile unsigned char *)upper_plane_edge + offset));
    return (long)old < (long)edge;
}

void update_upper_wall_clip(void)
{
    volatile WallMaterialFrame frame;
    Dword offset = from_edi(), edge;
    short bottom;
    material_frame(&frame);
    edge = eax(frame.edge);
    bottom = cx(*(const volatile short *)((const volatile unsigned char *)lower_clip_edge + offset));
    *(volatile short *)((volatile unsigned char *)upper_plane_edge + offset) = ax(edge);
    if ((short)edge > bottom)
        --visible_columns;
}

int camera_below_neighbor_ceiling(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallSector *sector;
    long camera;
    material_frame(&frame);
    sector = (const volatile WallSector *)edx((Dword)frame.neighbor_sector);
    camera = eax(camera_z);
    return camera >= sector->ceiling;
}

void stage_upper_wall_profile(void)
{
    volatile WallMaterialFrame frame;
    Dword left, count, scan, offset;
    short used;
    material_frame(&frame);
    count = ecx(frame.edge);
    edi((Dword)profile_samples);
    left = esi(frame.left);
    scan = eax(occluder_count);
    used = bx(initial_mask_count);
    offset = edx(from_edx() * 2UL);
    profile_offsets[scan] = used;
    edx(offset);
    esi(left);
    ecx(count);
}

void record_upper_wall_profile(void)
{
    volatile WallMaterialFrame frame;
    Dword count, scan, left;
    unsigned char type;
    material_frame(&frame);
    count = eax(from_eax() + 1);
    ecx(from_ecx() * 2UL);
    edi(from_edi() + from_edx());
    left = esi(from_esi() * 2UL);
    scan = ebx(frame.scan);
    occluder_count = count;
    occluded_scans[count - 1] = scan;
    type = bl(1);
    esi(left + (Dword)upper_plane_edge);
    occlusion_type[count - 1] = type;
}

void consume_upper_wall_profile(void)
{
    volatile WallMaterialFrame frame;
    Dword count;
    material_frame(&frame);
    count = eax(frame.edge);
    initial_mask_count += (short)count;
}
