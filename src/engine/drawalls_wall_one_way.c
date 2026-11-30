/* Prepare the overtexture of a one-way portal wall and publish its pick.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_opposite[10];
    short opposite_wall, neighbor;
    short flags, tile, overtile;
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

extern volatile short picking_state, selected_sector, selected_wall, selected_kind;
extern const volatile long picking_x;
extern unsigned char ah(unsigned char), read_al(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux read_al = "" value [al] modify exact [];
extern unsigned char dh(unsigned char), dl(unsigned char);
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
extern short si(short), read_si(void), read_di(void);
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux read_si = "" value [si] modify exact [];
#pragma aux read_di = "" value [di] modify exact [];

int one_way_wall_active(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    ax(wall->flags);
    ah(0);
    al(read_al() & 32);
    return (long)eax(read_ax()) > 0;
}

void load_one_way_wall_overtile(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    short tile;
    material_frame(&frame);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    globalorientation = eax(wall->flags);
    wall = (const volatile WallMaterial *)eax((Dword)frame.wall);
    tile = ax(wall->overtile);
    picture = tile;
    if ((eax((long)tile) & 0xfffff000UL) != 0)
        picture = ax(0);
}

extern long scale_one_way_visibility(long, unsigned long);
#pragma aux scale_one_way_visibility parm [eax] [ebx] value [eax] modify exact [eax edx];
void load_one_way_wall_lighting(void)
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
    multiplier = dl(sector->visibility);
    if (multiplier != 0) {
        multiplier = al(multiplier);
        ebx(0);
        multiplier = al(multiplier + 16u);
        bl(multiplier);
        wall_visibility = scale_one_way_visibility(wall_visibility, from_ebx());
    }
}

int set_one_way_wall_scale(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallMaterial *wall;
    Dword bits = eax(32), scale;
    unsigned char anchor;
    material_frame(&frame);
    cx(y_shift);
    bits = eax(bits - from_ecx());
    y_shift = ax(bits);
    wall = (const volatile WallMaterial *)edx((Dword)frame.wall);
    bits = ecx(y_shift);
    eax(0);
    bits = ecx(bits - 19);
    al(wall->y_repeat);
    scale = eax(from_eax() << (bits & 31));
    anchor = dh(orientation_low);
    globalyscale = scale;
    return (anchor & 4) != 0;
}

Dword one_way_neighbor_ceiling(void)
{
    volatile WallMaterialFrame frame;
    const volatile WallSector *sector;
    Dword height, ceiling, scale;
    material_frame(&frame);
    sector = (const volatile WallSector *)edx((Dword)frame.neighbor_sector);
    height = eax(camera_z);
    ceiling = ebx(sector->ceiling);
    scale = ecx(globalyscale);
    height = eax(height - ceiling);
    return eax(height * scale);
}

int apply_one_way_wall_vertical_pan(void)
{
    Dword origin = eax(from_eax() << 8);
    Dword pan;
    unsigned char flip;
    globalzd = origin;
    pan = eax(globalypanning);
    origin = esi(globalzd);
    pan = eax(pan << 24);
    origin = esi(origin + pan);
    flip = bl(orientation_high);
    globalzd = origin;
    return (flip & 1) != 0;
}

int record_one_way_occluder(void)
{
    volatile WallMaterialFrame frame;
    Dword count, scan, state;
    unsigned char type;
    material_frame(&frame);
    count = eax(occluder_count);
    count = eax(count + 1);
    scan = edx(frame.scan);
    type = bh(0);
    occluded_scans[count - 1] = scan;
    occlusion_type[count - 1] = type;
    state = edx(picking_state);
    occluder_count = count;
    return state == 2;
}

int cursor_inside_one_way_left(void)
{
    volatile WallMaterialFrame frame;
    Dword left, x;
    material_frame(&frame);
    left = ebx(frame.left);
    x = eax(picking_x);
    return (long)x >= (long)left;
}

void publish_one_way_wall_pick(void)
{
    volatile WallMaterialFrame frame;
    Dword sector, wall;
    material_frame(&frame);
    sector = eax(frame.sector_id);
    esi(4);
    edi(1);
    selected_sector = ax(sector);
    selected_kind = read_si();
    wall = eax(frame.wall_id.index);
    picking_state = read_di();
    selected_wall = ax(wall);
}
