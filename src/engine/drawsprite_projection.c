/* Decode sprite offsets and project the initial screen bounds in the original frame.
 * The signed divide and wide products remain in assembly. */
#pragma pack(1)
typedef struct {
    unsigned char before_flags[12];
    short flags, tile;
    signed char shade;
    unsigned char palette, clip_distance, padding, x_repeat, y_repeat;
    signed char x_offset, y_offset;
    short sector, status, angle, owner;
    unsigned char tail[12];
} ProjectedSprite;
#pragma pack()
typedef struct { unsigned char bytes[40]; } MapSector;
typedef union {
    unsigned long raw;
    short signed_low;
    unsigned char bytes[4];
} FrameWord;
typedef struct {
    unsigned char before_left[0x5c];
    unsigned long left;
    long tile_width;

    FrameWord flags;
    long depth;
    const volatile ProjectedSprite *sprite;
    unsigned char before_screen_width[0x18];
    unsigned long screen_width;
    unsigned char before_half_height[8];
    unsigned long half_height;
    long sector_index;
    long tile_height;
    MapSector *sector;
    long screen_x;
    unsigned long unclipped_screen_width;
    unsigned char before_y_offset[4];
    long y_offset;
    unsigned char before_tile[8];
    FrameWord tile;
    FrameWord owner;
    unsigned char tail[4];
} SpriteFrame;


extern volatile long packed_animation[], projection;
extern void frame_address(volatile SpriteFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern long in_eax(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long u_in_eax(unsigned long);
#pragma aux u_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned char in_ch(unsigned char);
#pragma aux in_ch = "" parm [ch] value [ch] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];

extern void packed_offsets_ready(long, long);
#pragma aux packed_offsets_ready = "" parm [eax] [edx] modify exact [];

#pragma aux sample_sprite_offsets parm [eax];
void sample_sprite_offsets(unsigned long tile)
{
    volatile SpriteFrame frame;
    long i, x, y;
    frame_address(&frame);
    frame.tile.raw = tile;
    i = in_eax(frame.tile.signed_low);
    x = in_edx(packed_animation[i]);
    x = in_edx(x >> 8);
    x = in_edx(x & 255);
    y = in_eax(packed_animation[i]);
    packed_offsets_ready(y, x);
}

extern signed char x_in_dl(void);
#pragma aux x_in_dl = "" value [dl] modify exact [];
#pragma aux signed_animation_x value [ebx];
long signed_animation_x(void)
{
    return x_in_dl();
}

extern signed char y_in_al(void);
#pragma aux y_in_al = "" value [al] modify exact [];
#pragma aux signed_animation_y value [edx];
long signed_animation_y(void)
{
    return y_in_al();
}

#pragma aux sprite_x_offset parm [ebx] [edx] value [ebp];
long sprite_x_offset(long tile_x, long sprite_x)
{
    return tile_x + sprite_x;
}

#pragma aux sprite_x_extra parm [edx] value [edx];
long sprite_x_extra(const volatile ProjectedSprite *sprite)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile ProjectedSprite *)in_edx((unsigned long)frame.sprite);
    return sprite->x_offset;
}

#pragma aux finish_sprite_y parm [edx] [eax] [ebx] value [eax];
int finish_sprite_y(long tile_y, const volatile ProjectedSprite *sprite, unsigned long flags)
{
    volatile SpriteFrame frame;
    long sprite_y, y;
    unsigned char kind;
    frame_address(&frame);
    frame.flags.raw = flags;
    frame.sprite = sprite;
    sprite_y = in_eax(frame.sprite->y_offset);
    y = in_edx(tile_y + sprite_y);
    kind = in_ch(frame.flags.bytes[0]);
    frame.y_offset = y;
    return (kind & 0x30) == 0;
}

#pragma aux extract_animation_y parm [eax] value [eax];
long extract_animation_y(long packed)
{
    return (in_eax(packed >> 16)) & 255;
}

#pragma aux sprite_type_not_floor parm [eax] value [eax];
int sprite_type_not_floor(unsigned long flags)
{
    volatile SpriteFrame frame;
    unsigned long type;
    frame_address(&frame);
    frame.flags.raw = flags;
    type = u_in_eax(frame.flags.raw);
    type = u_in_eax(type & 0x30);
    return type != 0x30;
}

extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
#pragma aux sprite_visible_depth parm [eax] value [eax];
int sprite_visible_depth(long depth)
{
    volatile SpriteFrame frame;
    long sampled;
    frame_address(&frame);
    frame.depth = depth;
    sampled = in_edi(frame.depth);
    return sampled > 1024;
}

extern void projection_inputs(long, long, unsigned long);
#pragma aux projection_inputs = "" parm [ebx] [edx] [eax] modify exact [];
#pragma aux projection_numerator parm [edi];
void projection_numerator(long depth)
{
    long base = in_eax(projection);
    long divisor = in_ebx(depth);
    long high = in_edx(base);
    high = in_edx(high >> 13);
    projection_inputs(divisor, high, (unsigned long)base << 19);
}

extern volatile long projection_aspect;
extern volatile short sprite_tile_width[], sprite_tile_height[];
extern long in_esi(long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern void x_factor_inputs(long,long,unsigned long,long);
#pragma aux x_factor_inputs = "" parm [esi] [ebx] [eax] [ecx] modify exact [];

#pragma aux first_x_factor parm [eax] [edx] [ecx];
void first_x_factor(long quotient, const volatile ProjectedSprite *sprite, unsigned long tile)
{
    volatile SpriteFrame frame;
    long aspect, index;
    unsigned long x;
    frame_address(&frame);
    frame.sprite = sprite;
    frame.tile.raw = tile;
    sprite = (const volatile ProjectedSprite *)in_edx((unsigned long)frame.sprite);
    quotient = in_esi(quotient);
    x = u_in_eax(sprite->x_repeat);
    aspect = in_ebx(projection_aspect);
    x = u_in_eax(x << 16);
    index = in_ecx(frame.tile.signed_low);
    x_factor_inputs(quotient, aspect, x, index);
}

#pragma aux frame_tile_dimensions parm [eax] [ecx];
void frame_tile_dimensions(long x_scale, long tile)
{
    volatile SpriteFrame frame;
    long height, width;
    frame_address(&frame);
    x_scale = in_edi(x_scale);
    width = in_eax(sprite_tile_width[tile]);
    frame.tile_width = width;
    height = in_eax(sprite_tile_height[tile]);
    x_scale = in_ebx(x_scale);
    frame.tile_height = height;
}

#pragma aux save_sprite_width parm [eax];
void save_sprite_width(unsigned long width)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.screen_width = width;
    frame.unclipped_screen_width = width;
}

#pragma aux projection_scale_in_ebx parm [edi] value [ebx];
long projection_scale_in_ebx(long scale)
{
    return scale;
}

#pragma aux multiply_width parm [ebx] [eax] value [ebx];
unsigned long multiply_width(unsigned long scale, long width)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.tile_width = width;
    return scale * (unsigned long)frame.tile_width;
}

#pragma aux quotient_in_eax parm [esi] value [eax];
long quotient_in_eax(long quotient)
{
    return quotient;
}

extern unsigned long u_in_ebx(unsigned long);
#pragma aux u_in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux repeat_height parm [eax] [edx] value [ebx];
unsigned long repeat_height(const volatile ProjectedSprite *sprite, long height)
{
    volatile SpriteFrame frame;
    union { unsigned long full; unsigned char byte; } repeat;
    frame_address(&frame);
    frame.sprite = sprite;
    frame.tile_height = height;
    sprite = (const volatile ProjectedSprite *)u_in_eax((unsigned long)frame.sprite);
    repeat.full = u_in_ebx(0);
    height = in_edx(frame.tile_height);
    repeat.byte = sprite->y_repeat;
    return repeat.full * (unsigned long)height;
}

extern void half_height_ready(unsigned long);
#pragma aux half_height_ready = "" parm [edx] modify exact [];
#pragma aux save_half_height parm [eax];
void save_half_height(unsigned long half_height)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    half_height_ready(half_height);
    frame.half_height = half_height;
}

#pragma aux width_drawable parm [ecx] [edx] value [eax];
int width_drawable(long tile, long projected_width)
{
    volatile SpriteFrame frame;
    long width, screen_width;
    frame_address(&frame);
    frame.screen_width = projected_width;
    width = in_eax(sprite_tile_width[tile]);
    screen_width = in_ebx((long)frame.screen_width);
    width = in_eax(width >> 11);
    return width < screen_width;
}

#pragma aux height_drawable parm [edx] [eax] value [eax];
int height_drawable(long half_height, long tile_height)
{
    volatile SpriteFrame frame;
    long height;
    frame_address(&frame);
    frame.tile_height = tile_height;
    half_height = in_eax(half_height);
    height = in_ecx(frame.tile_height);
    half_height = in_eax(half_height >> 1);
    return half_height > height;
}

extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux sprite_center parm [ebx] [eax] [edx] value [eax];
int sprite_center(long projected_width, long screen_x, long tile_width)
{
    volatile SpriteFrame frame;
    long half;
    unsigned long x;
    unsigned char width;
    frame_address(&frame);
    frame.screen_x = screen_x;
    frame.tile_width = tile_width;
    half = in_eax(projected_width);
    x = in_edx(frame.screen_x);
    half = in_eax(half >> 1);
    x = in_edx(x - (unsigned long)half);
    width = in_cl(*(volatile unsigned char *)&frame.tile_width);
    frame.left = x;
    return (width & 1) != 0;
}

#pragma aux sprite_add_offset parm [eax] [edx];
void sprite_add_offset(unsigned long delta, unsigned long left)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.left = left;
    frame.left += delta;
}

#pragma aux sprite_sub_offset parm [eax] [edx];
void sprite_sub_offset(unsigned long delta, unsigned long left)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.left = left;
    frame.left -= delta;
}

extern long x_offset_in_ebp(void);
#pragma aux x_offset_in_ebp = "" value [ebp] modify exact [];
#pragma aux project_x_offset parm [ebx] value [ebx];
unsigned long project_x_offset(unsigned long scale)
{
    return scale * (unsigned long)x_offset_in_ebp();
}

extern unsigned char sprite_flags_in_ch(void);
#pragma aux sprite_flags_in_ch = "" value [ch] modify exact [];
int reverse_x_offset(void)
{
    return (sprite_flags_in_ch() & 4) != 0;
}
