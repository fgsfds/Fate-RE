/* Derive the parallax vertical texture origin and horizontal sky index shift.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long bunch;
    unsigned char before_horizontal_shift[4];
    long horizontal_shift;
} ParallaxFrame;

extern volatile short y_shift;
extern const volatile short picture, pskybits_fate, tile_heights[], bunchfirst[];
extern const volatile long parallaxyoffs;
extern const volatile Dword globalypanning;
extern volatile Dword globalzd, globalyscale;
extern const volatile unsigned char orientation_high, tile_dimensions[];

extern Dword eax(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ecx(void), from_edx(void), from_esi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
extern short in_ax(short), in_cx(short), in_si(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
#pragma aux in_cx = "" parm [cx] value [cx] modify exact [];
#pragma aux in_si = "" parm [si] value [si] modify exact [];
extern unsigned char in_al(unsigned char), in_bh(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_bh = "" parm [bh] value [bh] modify exact [];
extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern void parallax_frame(volatile ParallaxFrame *);
#pragma aux parallax_frame = "" parm [edi] modify exact [];

#define DEFINE_VERTICAL(name, load_shift, machine_shift) \
void name(void) \
{ \
    Dword bits = eax(32); \
    Dword tile, y_offset, height, origin, scale, shift; \
    unsigned char flip; \
    load_shift(y_shift); \
    tile = edx(picture); \
    y_offset = edi(parallaxyoffs); \
    bits = eax(bits - machine_shift()); \
    height = edx(tile_heights[tile]); \
    y_shift = in_ax(bits); \
    height = edx((long)height >> 1); \
    shift = ecx((short)bits); \
    origin = eax(globalypanning); \
    height = edx(height + y_offset); \
    origin = eax(origin << 24); \
    height = edx(height << (shift & 31)); \
    shift = ecx(y_shift); \
    origin = edx(height + origin); \
    scale = eax(8); \
    shift = ecx(shift - 19); \
    flip = in_bh(orientation_high); \
    scale = eax(scale << (shift & 31)); \
    globalzd = origin; \
    globalyscale = scale; \
    if (flip & 1) { \
        origin = eax(origin); \
        scale = 0UL - scale; \
        origin = eax(0UL - origin); \
        globalyscale = scale; \
        globalzd = origin; \
    } \
}

DEFINE_VERTICAL(set_ceiling_parallax_vertical, in_si, from_esi)
DEFINE_VERTICAL(set_floor_parallax_vertical, in_cx, from_ecx)

void set_parallax_sky_index(void)
{
    volatile ParallaxFrame frame;
    unsigned char tile_x;
    Dword shift, tile, bunch;
    parallax_frame(&frame);
    tile = eax(picture);
    tile_x = in_al(tile_dimensions[tile]);
    tile_x = in_al(tile_x & 15);
    shift = edx(11);
    shift = edx(shift - eax(tile_x));
    shift = edx(shift - eax(pskybits_fate));
    bunch = eax(frame.bunch);
    esi(-1UL);
    eax(bunchfirst[bunch]);
    frame.horizontal_shift = shift;
}

#pragma aux negate_parallax_scale parm [eax] value [ebp];
Dword negate_parallax_scale(Dword scale)
{
    return 0UL - scale;
}

void store_parallax_scale(void)
{
    globalyscale = from_ebp();
}

extern unsigned char from_bh(void);
#pragma aux from_bh = "" value [bh] modify exact [];
int parallax_vertical_flip(void)
{
    return (from_bh() & 1) != 0;
}
