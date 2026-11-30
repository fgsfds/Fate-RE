/* Build the floor-sprite tile basis and camera-relative position. */
typedef unsigned long Word;
typedef struct {
    long x, y, z;
} SpritePosition;

typedef struct {
    unsigned char pad0[0x1c];
    Word relative_x;
    unsigned char pad1[0x40];
    long tile_width;
    unsigned char pad2[8];
    const volatile SpritePosition *sprite;
    unsigned char pad3[0x2c];
    long tile_height;
    unsigned char pad4[0x1c];
    short tile;
} FloorBasisFrame;

extern const volatile long globalposx, globalposy, globalposz;
extern const volatile Word view_ray_x, view_ray_y;
extern const volatile short tile_widths[], tile_heights[];
extern void use_frame_edi(volatile FloorBasisFrame *);
#pragma aux use_frame_edi = "" parm [edi] modify exact [];
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edi(Word), in_edx(Word), in_esi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned char orientation_high(void);
#pragma aux orientation_high = "" value [ch] modify exact [];

#pragma aux is_floor_sprite parm [eax];
int is_floor_sprite(Word orientation)
{
    return orientation == 32;
}

int floor_sprite_has_side_clip(void)
{
    return (orientation_high() & 0x40) != 0;
}

#pragma aux camera_above_floor_sprite parm [eax];
int camera_above_floor_sprite(const volatile SpritePosition *position)
{
    volatile FloorBasisFrame frame;
    long z;
    use_frame_edi(&frame);
    frame.sprite = position;
    position = (const volatile SpritePosition *)in_edx((Word)frame.sprite);
    z = in_eax(globalposz);
    return z > position->z;
}

int floor_sprite_cull_above(void)
{
    return (orientation_high() & 8) == 0;
}

extern void have_tile_widths(Word, Word, Word);
#pragma aux have_tile_widths = "" parm [edx] [eax] [ecx] modify exact [];

#pragma aux load_floor_tile_size parm [eax] [edx];
void load_floor_tile_size(long tile, const volatile SpritePosition *sprite)
{
    volatile FloorBasisFrame frame;
    long width, height;
    use_frame_edi(&frame);
    frame.tile = tile;
    frame.sprite = sprite;
    tile = in_eax(frame.tile);
    sprite = (const volatile SpritePosition *)in_ecx((Word)frame.sprite);
    width = in_edx(tile_widths[tile]);
    height = in_eax(tile_heights[tile]);
    have_tile_widths(width, height, (Word)sprite);
}

#pragma aux read_camera_x value [esi];
Word read_camera_x(void)
{
    return globalposx;
}

#pragma aux floor_tile_height parm [eax];
void floor_tile_height(long height)
{
    volatile FloorBasisFrame frame;
    use_frame_edi(&frame);
    frame.tile_height = height;
}

#pragma aux load_basis_origin parm [eax] [ecx];
void load_basis_origin(const volatile SpritePosition *sprite, const volatile SpritePosition *position)
{
    volatile FloorBasisFrame frame;
    Word camera_x, camera_y, x, y;
    use_frame_edi(&frame);
    frame.sprite = sprite;
    sprite = (const volatile SpritePosition *)in_eax((Word)frame.sprite);
    camera_y = in_edi(globalposy);
    y = in_ecx(position->y);
    x = in_eax(sprite->x);
    y = in_ecx(y - camera_y);
    x = in_eax(x - in_esi(globalposx));
    in_edi(y);
    frame.relative_x = x;
}

extern void have_view_rotation(Word, Word, Word);
#pragma aux have_view_rotation = "" parm [eax] [ebx] [esi] modify exact [];

#pragma aux props_for_depth_rotation parm [eax] [edx];
void props_for_depth_rotation(Word x, long width)
{
    volatile FloorBasisFrame frame;
    Word sine, cosine;
    use_frame_edi(&frame);
    frame.relative_x = x;
    sine = in_esi(view_ray_y);
    x = in_ebx(frame.relative_x);
    cosine = in_eax(view_ray_x);
    frame.tile_width = width;
    have_view_rotation(cosine, x, sine);
}


#pragma aux camera_side_bit parm [eax] value [edx];
Word camera_side_bit(Word result)
{
    return in_edx(result) & 255UL;
}

#pragma aux cull_floor_from_this_side parm [edx] [eax];
int cull_floor_from_this_side(Word camera_side, Word blocked_side)
{
    return camera_side == blocked_side;
}

extern volatile Word floor_depth[], floor_side[];
extern Word view_y_in_ecx(void);
#pragma aux view_y_in_ecx = "" value [ecx] modify exact [];
extern void rotation_inputs_ready(Word, Word, Word, Word);
#pragma aux rotation_inputs_ready = "" parm [edi] [eax] [ebx] [esi] modify exact [];

#pragma aux begin_floor_side_rotation parm [eax] [edx];
void begin_floor_side_rotation(Word depth, Word relative_x)
{
    volatile FloorBasisFrame frame;
    Word x, y, cosine, sine;
    use_frame_edi(&frame);
    frame.relative_x = relative_x;
    x = in_edi(frame.relative_x);
    sine = in_esi(view_ray_y);
    floor_depth[0] = depth;
    y = in_ebx(view_y_in_ecx());
    cosine = in_eax(view_ray_x);
    rotation_inputs_ready(x, cosine, y, 0UL - sine);
}

#pragma aux save_floor_side parm [eax] [edx];
void save_floor_side(Word side, const volatile SpritePosition *sprite)
{
    volatile FloorBasisFrame frame;
    use_frame_edi(&frame);
    frame.sprite = sprite;
    in_edx((Word)frame.sprite);
    floor_side[0] = side;
}
