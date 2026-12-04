/* Initialize face-sprite drawing state and derive its vertical tile exponent. */
typedef struct {
    unsigned char before_z[8];
    long z;
    unsigned char before_repeat[9];
    unsigned char y_repeat;
} Sprite;

typedef struct {
    unsigned char before_visibility[0x20];
    unsigned char visibility;
} Sector;

typedef struct {
    unsigned char before_bottom[0x34];
    unsigned long bottom_z;
    unsigned char before_sprite[0x34];
    const volatile Sprite *sprite;
    unsigned char before_height[0x2c];
    unsigned long tile_height;
    const volatile Sector *sector;
    unsigned char before_tile[0x18];
    long tile;
} RasterFrame;

typedef union {
    unsigned long word;
    long signed_word;
    unsigned char bytes[4];
} SplitWord;

extern volatile long global_orientation, global_visibility, base_visibility, global_x_pan, global_y_pan;
extern volatile short picture, height_bits;
extern const volatile unsigned char packed_tile_size[];
extern const volatile short tile_heights[];
extern const volatile long power_of_two[];

extern void frame_address(volatile RasterFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long origin_in_ebp(void);
#pragma aux origin_in_ebp = "" value [ebp] modify exact [];
extern unsigned char byte_in_al(unsigned char);
#pragma aux byte_in_al = "" parm [al] value [al] modify exact [];
extern unsigned char byte_in_cl(unsigned char);
#pragma aux byte_in_cl = "" parm [cl] value [cl] modify exact [];
extern unsigned char visibility_in_cl(void);
#pragma aux visibility_in_cl = "" value [cl] modify exact [];
extern void visibility_inputs(unsigned long, unsigned long);
#pragma aux visibility_inputs = "" parm [eax] [ebx] modify exact [];

#pragma aux raster_tile parm [edx] [eax] [ecx] value [eax];
int raster_tile(const volatile Sprite *sprite, long tile, unsigned long height)
{
    volatile RasterFrame frame;
    SplitWord repeat;
    unsigned long bottom, zero;
    frame_address(&frame);
    frame.sprite = sprite;
    frame.tile = tile;
    frame.tile_height = height;
    sprite = (const volatile Sprite *)in_edx((unsigned long)frame.sprite);
    repeat.word = in_eax(0);
    repeat.bytes[0] = sprite->y_repeat;
    repeat.word = in_eax(repeat.word * frame.tile_height);
    repeat.word = in_eax(repeat.word << 2);
    /* These independent register copies link in the original order. */
    bottom = in_edx(origin_in_ebp());
    zero = in_ebx(0);
    bottom = in_edx(bottom - repeat.word);
    tile = in_eax(frame.tile);
    global_orientation = zero;
    picture = (short)tile;
    tile = in_eax((short)tile);
    frame.bottom_z = bottom;
    return ((unsigned long)tile & 0xfffff000UL) == 0;
}

void reset_raster_picture(void)
{
    picture = (short)in_eax(0);
}

#pragma aux raster_visibility_base parm [eax] value [eax];
int raster_visibility_base(const volatile Sector *sector)
{
    volatile RasterFrame frame;
    unsigned long base, zero;
    unsigned char visibility;
    frame_address(&frame);
    frame.sector = sector;
    base = in_eax(base_visibility);
    zero = in_ecx(0);
    global_visibility = base;
    sector = (const volatile Sector *)in_eax((unsigned long)frame.sector);
    global_x_pan = zero;
    global_y_pan = zero;
    visibility = byte_in_cl(sector->visibility);
    return visibility != 0;
}

void visibility_factor(void)
{
    SplitWord factor;
    unsigned char visibility = byte_in_al(visibility_in_cl());
    factor.word = in_ebx(0);
    visibility = byte_in_al(visibility + 16);
    factor.bytes[0] = visibility;
    visibility_inputs(global_visibility, factor.word);
}

#pragma aux save_visibility parm [eax];
void save_visibility(long value)
{
    global_visibility = value;
}

int tile_exponent(void)
{
    long tile, height, exponent;
    SplitWord shift;
    tile = in_eax(picture);
    shift.word = in_edx(0);
    shift.bytes[0] = packed_tile_size[tile];
    exponent = in_edx(shift.signed_word >> 4);
    height_bits = (short)exponent;
    height = in_edx(tile_heights[tile]);
    exponent = in_eax(height_bits);
    return height == power_of_two[exponent];
}

void increase_exponent(void)
{
    height_bits = (unsigned short)height_bits + 1U;
}
