/* Set up and close the one-sided wall path in the wall bunch loop.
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
    unsigned char before_left[4];
    long left;
    unsigned char before_wall[8];
    const volatile WallMaterial *wall;
    long scan;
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
#pragma aux material_frame = "" parm [edi] modify exact [];

int solid_wall_has_neighbor(void)
{
    volatile WallMaterialFrame frame;
    material_frame(&frame);
    return frame.neighbor >= 0;
}

void load_solid_wall_tile(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    short tile;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    globalorientation = eax(wall->flags);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    tile = ax(wall->tile);
    picture = tile;
    if ((eax((long)tile) & 0xfffff000UL) != 0)
        picture = cx(0);
}

void load_solid_wall_panning(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
    eax(0);
    al(wall->x_pan);
    globalxpanning = from_eax();
    eax(0);
    al(wall->y_pan);
    globalypanning = from_eax();
}

extern long animateoffs(long, long);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];
void animate_solid_wall_tile(void)
{
    volatile WallMaterialFrame frame;
    long tile, index;
    material_frame(&frame);
    tile = eax(picture);
    if (((const volatile unsigned char *)&animation_flags[tile])[0] & 0xc0) {
        index = edx(frame.wall_id.number);
        index = edx(index + 16384L);
        picture += animateoffs(tile, index);
    }
}

extern long scale_solid_wall_visibility(long, unsigned long);
#pragma aux scale_solid_wall_visibility parm [eax] [ebx] value [eax] modify exact [eax edx];
void load_solid_wall_lighting(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    const volatile WallSector *sector;
    unsigned char multiplier;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    shade = eax(wall->shade);
    wall_visibility = eax(base_wall_visibility);
    sector = (const volatile WallSector *)eax((Dword)frame.sector);
    multiplier = bh(sector->visibility);
    if (multiplier != 0) {
        multiplier = al(multiplier);
        multiplier = al(multiplier + 16u);
        ebx(0);
        bl(multiplier);
        wall_visibility = scale_solid_wall_visibility(wall_visibility, from_ebx());
    }
}

void load_solid_wall_palette(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
    eax(0);
    al(wall->palette);
    globalpal = from_eax();
}

int set_solid_wall_vertical_scale(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword bits = eax(32), scale;
    unsigned char anchor;
    material_frame(&frame);
    dx(y_shift);
    bits = eax(bits - from_edx());
    y_shift = ax(bits);
    wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
    bits = ecx(y_shift);
    eax(0);
    bits = ecx(bits - 19);
    al(wall->y_repeat);
    scale = eax(from_eax() << (bits & 31));
    anchor = cl(orientation_low);
    globalyscale = scale;
    return (anchor & 4) != 0;
}

#define SOLID_WALL_ORIGIN(name, field, pin_z, pin_scale) \
Dword name(void) \
{ \
    volatile WallMaterialFrame frame; \
    const volatile WallSector *sector; \
    Dword origin, sector_z, scale; \
    material_frame(&frame); \
    sector = (const volatile WallSector *)edx((Dword)frame.sector); \
    origin = eax(camera_z); \
    sector_z = pin_z(sector->field); \
    scale = pin_scale(globalyscale); \
    origin = eax(origin - sector_z); \
    return eax(origin * scale); \
}
SOLID_WALL_ORIGIN(solid_wall_ceiling_origin, ceiling, ebx, ecx)
SOLID_WALL_ORIGIN(solid_wall_floor_origin, floor, edi, edx)

int apply_solid_wall_vertical_pan(void)
{
    Dword origin = eax(from_eax() << 8);
    Dword pan;
    unsigned char flip;
    globalzd = origin;
    pan = eax(globalypanning);
    origin = esi(globalzd);
    pan = eax(pan << 24);
    origin = esi(origin + pan);
    flip = ch(orientation_high);
    globalzd = origin;
    return (flip & 1) != 0;
}

void flip_solid_wall_vertical_pan(void)
{
    Dword scale = edi(globalyscale), origin = eax(from_esi());
    scale = edi(0UL - scale);
    origin = eax(0UL - origin);
    globalyscale = scale;
    globalzd = origin;
}

extern short upper_clip_edge[], lower_plane_edge[];
extern long depth_columns[], texture_columns[];
extern void wallscan(long, long, short *, short *, long *, long *);
extern void prepwall(long, const volatile WallMaterial *);
void prepare_solid_wall_columns(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    material_frame(&frame);
    if (frame.clipped_count == 0) {
        wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
        prepwall(frame.scan, wall);
    }
}

void draw_solid_wall_span(void)
{
    volatile WallMaterialFrame frame;
    material_frame(&frame);
    wallscan(frame.left, (long)from_ebp(), upper_clip_edge, lower_plane_edge, depth_columns, texture_columns);
    esi(frame.left);
}

int solid_wall_column_open(void)
{
    Dword offset = edi(from_esi() * 2);
    short top = ax(*(const volatile short *)((const volatile unsigned char *)upper_plane_edge + offset));
    return top <= *(const volatile short *)((const volatile unsigned char *)lower_clip_edge + offset);
}

void close_solid_wall_column(void)
{
    Dword offset = from_edi();
    ecx(0);
    *(volatile short *)((volatile unsigned char *)upper_plane_edge + offset) = read_bx();
    *(volatile short *)((volatile unsigned char *)lower_clip_edge + offset) = read_cx();
    visible_columns -= read_bx();
}

void record_solid_wall_occluder(void)
{
    volatile WallMaterialFrame frame;
    Dword next, scan;
    unsigned char type;
    material_frame(&frame);
    next = eax(occluder_count);
    next = eax(next + 1);
    scan = edx(frame.scan);
    type = cl(0);
    occluded_scans[next - 1] = scan;
    occlusion_type[next - 1] = type;
    occluder_count = next;
}

typedef struct {
    long texture_argument;
    WallMaterialFrame frame;
} TextureArgumentFrame;
typedef struct {
    long depth_argument, texture_argument;
    WallMaterialFrame frame;
} RendererArgumentFrame;

extern void address_texture_argument(volatile TextureArgumentFrame *);
#pragma aux address_texture_argument = "" parm [edi] modify exact [];
extern void address_renderer_arguments(volatile RendererArgumentFrame *);
#pragma aux address_renderer_arguments = "" parm [edi] modify exact [];

long solid_wall_draw_left(void)
{
    volatile TextureArgumentFrame stack;
    address_texture_argument(&stack);
    return stack.frame.left;
}

void solid_wall_clip_first(void)
{
    volatile RendererArgumentFrame stack;
    address_renderer_arguments(&stack);
    esi(stack.frame.left);
}

void solid_wall_closed_top(void)
{
    ebx(1);
}
