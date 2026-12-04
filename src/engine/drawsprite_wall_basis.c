/* Set up the wall-sprite tile dimensions and basis before wide projection. */
typedef struct {
    long x, y, z;
    unsigned char before_repeat[8];
    unsigned char x_repeat, y_repeat;
    unsigned char before_angle[6];
    short angle;
} WallSprite;

typedef union {
    unsigned long raw;
    unsigned char bytes[4];
} Word;

typedef struct {
    unsigned char before_projection[0x24];
    unsigned long right_depth, right_side, left_depth, left_side;
    unsigned char before_center[8];
    unsigned long center;
    unsigned char before_endpoints[0x10];
    unsigned long last_y, last_x, first_y, first_x;
    long tile_width;
    unsigned long flags;
    long depth;
    const volatile WallSprite *sprite;
    unsigned char before_tile_height[0x2c];
    long tile_height;
    unsigned char before_y_offset[0x10];
    unsigned long y_offset;
    unsigned char before_tile[8];
    short tile;
} WallSpriteFrame;

extern volatile long view_x;
extern const volatile short tile_widths[], tile_heights[], sine_table[];
extern void frame_address(volatile WallSpriteFrame *);
#pragma aux frame_address = "" parm [esi] modify exact [];
extern void frame_address_edi(volatile WallSpriteFrame *);
#pragma aux frame_address_edi = "" parm [edi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long origin_in_ebp(void);
#pragma aux origin_in_ebp = "" value [ebp] modify exact [];
extern void width_ready(long, const volatile WallSprite *, long);
#pragma aux width_ready = "" parm [eax] [ebx] [edx] modify exact [];
extern void height_ready(long, long);
#pragma aux height_ready = "" parm [eax] [edx] modify exact [];

#pragma aux is_wall_sprite parm [eax] value [eax];
int is_wall_sprite(unsigned long orientation)
{
    return orientation == 16;
}

#pragma aux wall_x_flip parm [eax] value [eax];
int wall_x_flip(unsigned long flags)
{
    volatile WallSpriteFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    flags = in_eax(frame.flags & 4UL);
    return flags > 0;
}

#pragma aux wall_y_flip parm [eax] value [eax];
int wall_y_flip(unsigned long flags)
{
    volatile WallSpriteFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    flags = in_eax(frame.flags & 8UL);
    return flags > 0;
}

#pragma aux invert_wall_x value [ebp];
unsigned long invert_wall_x(void)
{
    return 0UL - origin_in_ebp();
}

#pragma aux invert_wall_y parm [eax];
void invert_wall_y(unsigned long offset)
{
    volatile WallSpriteFrame frame;
    frame_address(&frame);
    frame.y_offset = offset;
    frame.y_offset = 0UL - frame.y_offset;
}

#pragma aux wall_width_inputs parm [eax] [edx];
void wall_width_inputs(long tile, const volatile WallSprite *sprite)
{
    volatile WallSpriteFrame frame;
    long width;
    frame_address(&frame);
    frame.tile = tile;
    frame.sprite = sprite;
    tile = in_eax(frame.tile);
    sprite = (const volatile WallSprite *)in_ebx((unsigned long)frame.sprite);
    width = in_edx(tile_widths[tile]);
    width_ready(tile, sprite, width);
}

#pragma aux clear_wall_repeat value [ecx];
unsigned long clear_wall_repeat(void)
{
    return 0;
}

#pragma aux store_wall_width parm [edx];
void store_wall_width(long width)
{
    volatile WallSpriteFrame frame;
    frame_address(&frame);
    frame.tile_width = width;
}

#pragma aux wall_height_inputs parm [eax] [edx];
void wall_height_inputs(long tile, const volatile WallSprite *sprite)
{
    volatile WallSpriteFrame frame;
    long height, angle;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile WallSprite *)in_edx((unsigned long)frame.sprite);
    height = in_eax(tile_heights[tile]);
    angle = in_edx(sprite->angle);
    frame.tile_height = height;
    height_ready(height, angle);
}

extern unsigned long wall_repeat_in_ecx(void);
#pragma aux wall_repeat_in_ecx = "" value [ecx] modify exact [];
extern void x_basis_ready(unsigned long, unsigned long, unsigned long);
#pragma aux x_basis_ready = "" parm [edi] [ecx] [eax] modify exact [];

#pragma aux wall_x_basis parm [edx] [ebx];
void wall_x_basis(unsigned long angle, const volatile WallSprite *sprite)
{
    Word repeat;
    unsigned long index, scale, sine;
    index = in_eax(angle + 4096UL);
    repeat.raw = wall_repeat_in_ecx();
    repeat.bytes[0] = sprite->x_repeat;
    index = in_eax(index & 2047UL);
    scale = in_edi(repeat.raw);
    sine = in_eax(sine_table[index]);
    x_basis_ready(scale * sine, repeat.raw, sine);
}

#pragma aux wall_y_basis parm [edx] [ecx] value [ecx];
unsigned long wall_y_basis(unsigned long angle, unsigned long repeat)
{
    unsigned long index = in_eax(angle + 3584UL);
    index = in_eax(index & 2047UL);
    return repeat * in_eax(sine_table[index]);
}

#pragma aux wall_half_width parm [eax] value [eax];
long wall_half_width(long width)
{
    volatile WallSpriteFrame frame;
    frame_address_edi(&frame);
    frame.tile_width = width;
    return frame.tile_width >> 1;
}

#pragma aux wall_center_offset parm [eax] value [ebp];
unsigned long wall_center_offset(unsigned long half_width)
{
    return origin_in_ebp() + half_width;
}

extern void x_position_inputs(unsigned long, unsigned long);
#pragma aux x_position_inputs = "" parm [eax] [esi] modify exact [];

#pragma aux wall_view_x parm [ebx];
void wall_view_x(const volatile WallSprite *sprite)
{
    unsigned long camera = in_esi(view_x);
    unsigned long x = in_eax(sprite->x);
    x_position_inputs(x - camera, camera);
}

#pragma aux wall_x_offset_in_ebx value [ebx];
unsigned long wall_x_offset_in_ebx(void)
{
    return origin_in_ebp();
}

#pragma aux wall_x_delta_in_esi parm [eax] value [esi];
unsigned long wall_x_delta_in_esi(unsigned long x)
{
    return x;
}

#pragma aux wall_x_basis_in_eax parm [edi] value [eax];
unsigned long wall_x_basis_in_eax(unsigned long x)
{
    return x;
}


extern volatile long view_y, view_ray_x, view_ray_y;
extern void frame_address_ecx(volatile WallSpriteFrame *);
#pragma aux frame_address_ecx = "" parm [ecx] modify exact [];
extern unsigned long wall_x_basis_in_edi(void);
#pragma aux wall_x_basis_in_edi = "" value [edi] modify exact [];
extern unsigned long wall_y_basis_in_ecx(void);
#pragma aux wall_y_basis_in_ecx = "" value [ecx] modify exact [];
extern void wall_endpoint_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux wall_endpoint_inputs = "" parm [eax] [ebx] [esi] modify exact [];
extern void wall_ray_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux wall_ray_inputs = "" parm [edi] [ebx] [eax] modify exact [];

#pragma aux wall_first_x parm [eax] [esi] [edx];
void wall_first_x(unsigned long adjustment, unsigned long x, long width)
{
    volatile WallSpriteFrame frame;
    unsigned long basis;
    frame_address_ecx(&frame);
    frame.tile_width = width;
    width = in_ebx(frame.tile_width);
    x = in_esi(x - adjustment);
    basis = in_eax(wall_x_basis_in_edi());
    frame.first_x = x;
    wall_endpoint_inputs(basis, width, x);
}

#pragma aux wall_last_x parm [eax] [esi] [edx];
void wall_last_x(unsigned long adjustment, unsigned long first, const volatile WallSprite *sprite)
{
    volatile WallSpriteFrame frame;
    unsigned long x, center, y, basis;
    frame_address_edi(&frame);
    frame.sprite = sprite;
    y = in_edi(view_y);
    x = in_edx(first + adjustment);
    center = in_ebx(origin_in_ebp());
    sprite = (const volatile WallSprite *)in_esi((unsigned long)frame.sprite);
    frame.last_x = x;
    basis = in_eax(wall_y_basis_in_ecx());
    wall_endpoint_inputs(basis, center, sprite->y);
    in_edi(y);
}

#pragma aux wall_first_y parm [eax] [esi] [edi] [edx];
void wall_first_y(unsigned long adjustment, unsigned long y, unsigned long camera, long width)
{
    volatile WallSpriteFrame frame;
    unsigned long basis;
    frame_address_ecx(&frame);
    frame.tile_width = width;
    y = in_esi(y - camera);
    width = in_ebx(frame.tile_width);
    y = in_esi(y - adjustment);
    basis = in_eax(wall_y_basis_in_ecx());
    frame.first_y = y;
    wall_endpoint_inputs(basis, width, y);
}

#pragma aux wall_last_y parm [eax] [esi] [edx];
void wall_last_y(unsigned long adjustment, unsigned long first, unsigned long first_x)
{
    volatile WallSpriteFrame frame;
    unsigned long y, ray_x, ray_y;
    frame_address_ecx(&frame);
    frame.first_x = first_x;
    ray_y = in_edi(view_ray_y);
    ray_x = in_ebx(view_ray_x);
    y = in_edx(first + adjustment);
    first_x = in_eax(frame.first_x);
    frame.last_y = y;
    wall_ray_inputs(ray_y, ray_x, first_x);
}

extern void rotation_inputs(unsigned long, unsigned long, unsigned long, unsigned long);
#pragma aux rotation_inputs = "" parm [eax] [esi] [edi] [ebx] modify exact [];

#pragma aux wall_right_depth parm [eax] [edx] [ecx];
void wall_right_depth(unsigned long left, unsigned long right_x, unsigned long right_y)
{
    volatile WallSpriteFrame frame;
    unsigned long x, y, cosine, sine;
    frame_address(&frame);
    frame.last_x = right_x;
    frame.last_y = right_y;
    y = in_esi(frame.last_y);
    sine = in_edi(view_ray_y);
    cosine = in_ebx(view_ray_x);
    left = in_ecx(left);
    frame.left_depth = left;
    x = in_eax(frame.last_x);
    frame.center = origin_in_ebp();
    rotation_inputs(x, y, sine, cosine);
}

#pragma aux wall_depth_gate parm [eax] [ecx] value [eax];
int wall_depth_gate(long right, long left)
{
    volatile WallSpriteFrame frame;
    frame_address(&frame);
    frame.right_depth = right;
    return left > 0 || right > 0;
}

#pragma aux wall_left_side parm [eax] [edx];
void wall_left_side(unsigned long first_x, unsigned long first_y)
{
    volatile WallSpriteFrame frame;
    unsigned long x, y, cosine, sine;
    frame_address(&frame);
    frame.first_x = first_x;
    frame.first_y = first_y;
    x = in_esi(frame.first_x);
    y = in_eax(frame.first_y);
    sine = in_edi(view_ray_y);
    cosine = in_ebx(view_ray_x);
    x = in_esi(0UL - x);
    rotation_inputs(y, x, sine, cosine);
}

#pragma aux wall_right_side parm [eax] [edx] [ecx];
void wall_right_side(unsigned long left, unsigned long right_x, unsigned long right_y)
{
    volatile WallSpriteFrame frame;
    unsigned long x, y, cosine, sine;
    frame_address(&frame);
    frame.last_x = right_x;
    frame.last_y = right_y;
    x = in_esi(frame.last_x);
    sine = in_edi(view_ray_y);
    cosine = in_ebx(view_ray_x);
    left = in_ecx(left);
    frame.left_side = left;
    y = in_eax(frame.last_y);
    x = in_esi(0UL - x);
    rotation_inputs(y, x, sine, cosine);
}
