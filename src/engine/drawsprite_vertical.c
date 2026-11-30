/* Project the vertical bounds and clamp visible columns in the sprite frame.
 * The linker selects arithmetic and frame updates from these private contexts.
 * Empty auxiliaries describe the original register handoffs. */
#pragma pack(1)
typedef struct {
    unsigned char before_z[8];
    long z;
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
    unsigned char before_viewport[0x48];
    long right_column, left_column;
    unsigned long bottom, right, top;
    unsigned long left;
    long tile_width;

    FrameWord flags;
    long depth;
    const volatile ProjectedSprite *sprite;
    unsigned char before_screen_width[0x18];
    unsigned long screen_width;
    unsigned char before_projected_height[8];
    unsigned long projected_height;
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

extern volatile long view_z, screen_horizon, viewport_width;
extern void frame_address(volatile SpriteFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = "" parm [ah] value [ah] modify exact [];
extern void z_product_ready(unsigned long, unsigned long);
#pragma aux z_product_ready = "" parm [eax] [ebx] modify exact [];
extern void frame_address_edx(volatile SpriteFrame *);
#pragma aux frame_address_edx = "" parm [edx] modify exact [];

#pragma aux vertical_z_product parm [eax] [esi];
void vertical_z_product(const volatile ProjectedSprite *sprite, unsigned long quotient)
{
    volatile SpriteFrame frame;
    unsigned long z, camera_z;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile ProjectedSprite *)in_eax((unsigned long)frame.sprite);
    camera_z = in_edi(view_z);
    z = in_eax(sprite->z);
    quotient = in_ebx(quotient);
    z_product_ready(z - camera_z, quotient);
}

#pragma aux vertical_offset_factor parm [eax] [edx] [ebx] [esi] value [ebx];
unsigned long vertical_offset_factor(const volatile ProjectedSprite *sprite, long signed_offset,
                                     unsigned long scale, unsigned long quotient)
{
    volatile SpriteFrame frame;
    union { unsigned long raw; unsigned char low; } repeat;
    long offset;
    frame_address(&frame);
    frame.sprite = sprite;
    frame.y_offset = signed_offset;
    sprite = (const volatile ProjectedSprite *)in_eax((unsigned long)frame.sprite);
    repeat.raw = in_ebx(scale ^ quotient);
    offset = frame.y_offset;
    repeat.low = sprite->y_repeat;
    return repeat.raw * (unsigned long)offset;
}

#pragma aux choose_top parm [ecx] [eax] [edx] [ebx] value [eax];
int choose_top(unsigned long z_distance, unsigned long y_offset, unsigned long projected_height,
               unsigned long flags)
{
    volatile SpriteFrame frame;
    unsigned long screen_top, horizon;
    unsigned char mode;
    frame_address(&frame);
    frame.projected_height = projected_height;
    frame.flags.raw = flags;
    screen_top = in_ecx(z_distance - y_offset);
    horizon = in_eax(screen_horizon);
    projected_height = in_edx(frame.projected_height);
    horizon = in_eax(horizon << 8);
    horizon = in_eax(horizon - projected_height);
    frame.top = screen_top;
    screen_top = in_ebx(screen_top + horizon);
    mode = in_al(frame.flags.bytes[0]);
    frame.top = screen_top;
    return (mode & 128) != 0;
}

#pragma aux center_top parm [edx] [ebx] [eax] value [eax];
int center_top(long projected_height, unsigned long top, long tile_height)
{
    volatile SpriteFrame frame;
    unsigned char height;
    frame_address(&frame);
    frame.tile_height = tile_height;
    projected_height = (long)in_eax(projected_height);
    projected_height = (long)in_eax(projected_height >> 1);
    top = in_ecx(top + (unsigned long)projected_height);
    height = in_ah(*(volatile unsigned char *)&frame.tile_height);
    frame.top = top;
    return (height & 1) != 0;
}

#pragma aux finish_center_top parm [ecx] [eax];
void finish_center_top(unsigned long prior, unsigned long adjustment)
{
    volatile SpriteFrame frame;
    unsigned long top;
    frame_address(&frame);
    top = in_edi(prior + adjustment);
    frame.top = top;
}

#pragma aux clamp_columns parm [eax] [edx] value [eax];
int clamp_columns(long left, long right)
{
    volatile SpriteFrame frame;
    long first, last, width;
    frame_address(&frame);
    frame.left = left;
    frame.right = right;
    first = (long)in_eax(frame.left);
    first = (long)in_eax((first >> 8) + 1);
    frame.left_column = first;
    if (first < 0)
        frame.left_column = in_ecx(0);
    last = (long)in_eax(frame.right);
    last = (long)in_eax(last >> 8);
    width = in_edi(viewport_width);
    frame.right_column = last;
    if (last >= width)
        frame.right_column = width - 1;
    first = (long)in_eax(frame.left_column);
    return first <= frame.right_column;
}

#pragma aux y_offset_in_ebp parm [eax] value [ebp];
long y_offset_in_ebp(long offset)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.y_offset = offset;
    return frame.y_offset;
}

extern long vertical_offset_in_ebp(void);
#pragma aux vertical_offset_in_ebp = "" value [ebp] modify exact [];
#pragma aux multiply_vertical_repeat parm [ebx] value [ebx];
unsigned long multiply_vertical_repeat(unsigned long repeat)
{
    return repeat * (unsigned long)vertical_offset_in_ebp();
}

#pragma aux z_in_ecx parm [eax] value [ecx];
long z_in_ecx(long z)
{
    return z;
}

#pragma aux vertical_quotient parm [esi] value [eax];
long vertical_quotient(long quotient)
{
    return quotient;
}

#pragma aux odd_height_repeat parm [eax] value [ebx];
unsigned long odd_height_repeat(const volatile ProjectedSprite *sprite)
{
    volatile SpriteFrame frame;
    union { unsigned long raw; unsigned char low; } repeat;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile ProjectedSprite *)in_eax((unsigned long)frame.sprite);
    repeat.raw = in_ebx(0);
    repeat.low = in_al(sprite->y_repeat);
    return repeat.raw;
}

#pragma aux last_visible_column parm [edi];
void last_visible_column(long width)
{
    volatile SpriteFrame frame;
    frame_address_edx(&frame);
    frame.right_column = in_eax(width - 1UL);
}

#pragma aux projected_endpoints parm [eax] [edx] [ebx] [esi] value [eax];
int projected_endpoints(unsigned long left, unsigned long projected_height, unsigned long width,
                        unsigned long top)
{
    volatile SpriteFrame frame;
    unsigned long bottom, last;
    frame_address(&frame);
    frame.left = left;
    frame.unclipped_screen_width = width;
    frame.projected_height = projected_height;
    frame.top = top;
    last = in_eax(frame.left);
    last = in_eax(last + frame.unclipped_screen_width - 1UL);
    projected_height = in_edx(frame.projected_height);
    frame.right = last;
    bottom = in_eax(frame.top);
    bottom = in_eax(bottom + projected_height - 1UL);
    top = in_edx(frame.top);
    frame.bottom = bottom;
    top = in_edx(top | 255UL);
    bottom = in_eax(bottom | 255UL);
    return (long)top < (long)bottom;
}

extern void y_dimension_inputs(long, long, unsigned long);
#pragma aux y_dimension_inputs = "" parm [ebx] [edx] [eax] modify exact [];
#pragma aux prepare_height_divide parm [eax] [edx];
void prepare_height_divide(long projected_height, long tile_height)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.projected_height = projected_height;
    frame.tile_height = tile_height;
    projected_height = in_ebx(frame.projected_height);
    tile_height = in_edx(frame.tile_height);
    y_dimension_inputs(projected_height, tile_height, 0);
}
