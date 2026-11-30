/* Load parallax texture panning, animation, and dimensions.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_ceiling[0x16];
    unsigned char ceiling_x, ceiling_y;
    unsigned char before_floor[6];
    unsigned char floor_x, floor_y, visibility;
} PlaneSector;

typedef struct {
    unsigned char before_sector_number[0x1c];
    short sector_number;
    unsigned char before_sector[6];
    const volatile PlaneSector *sector;
} ParallaxFrame;

extern volatile Dword globalxpanning, globalypanning;
extern volatile short picture, y_shift;
extern volatile long wall_visibility;
extern const volatile Dword animation_flags[];
extern const volatile unsigned char tile_dimensions[];
extern const volatile short tile_heights[];
extern const volatile long powers_of_two[];

extern Dword eax(Dword), ebx(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern Dword from_eax(void), from_edx(void), from_ebx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
extern unsigned char in_al(unsigned char), in_bl(unsigned char), in_dl(unsigned char), in_dh(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_bl = "" parm [bl] value [bl] modify exact [];
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
#pragma aux in_dh = "" parm [dh] value [dh] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];
extern void parallax_frame(volatile ParallaxFrame *);
#pragma aux parallax_frame = "" parm [edi] modify exact [];

#define DEFINE_PANNING(name, plane) \
void name(void) \
{ \
    volatile ParallaxFrame frame; \
    const volatile PlaneSector *sector; \
    parallax_frame(&frame); \
    sector = (const volatile PlaneSector *)edx((Dword)frame.sector); \
    eax(0); \
    in_al(sector->plane##_x); \
    globalxpanning = from_eax(); \
    eax(0); \
    in_al(sector->plane##_y); \
    globalypanning = from_eax(); \
}

DEFINE_PANNING(load_ceiling_panning, ceiling)
DEFINE_PANNING(load_floor_panning, floor)

extern long animateoffs(long, long);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];
void apply_parallax_animation(void)
{
    volatile ParallaxFrame frame;
    long tile;
    parallax_frame(&frame);
    tile = eax(picture);
    if (((const volatile unsigned char *)&animation_flags[tile])[0] & 0xc0)
        picture += animateoffs(tile, frame.sector_number);
}

void load_parallax_height_shift(void)
{
    long tile = eax(picture);
    long height, shift;
    edx(0);
    in_dl(tile_dimensions[tile]);
    shift = edx((long)from_edx() >> 4);
    y_shift = in_dx(shift);
    height = edx(tile_heights[tile]);
    shift = eax(y_shift);
    if (height != powers_of_two[shift])
        ++y_shift;
}

extern long multiply_visibility(long, unsigned long);
#pragma aux multiply_visibility parm [eax] [ebx] value [eax] modify exact [eax edx];

#define DEFINE_VISIBILITY(name, pin_visibility) \
void name(void) \
{ \
    const volatile PlaneSector *sector; \
    volatile ParallaxFrame frame; \
    unsigned char visibility, biased; \
    unsigned long factor; \
    parallax_frame(&frame); \
    sector = (const volatile PlaneSector *)eax((Dword)frame.sector); \
    visibility = pin_visibility(sector->visibility); \
    if (visibility != 0) { \
        biased = in_al(visibility); \
        ebx(0); \
        biased = in_al(biased + 16u); \
        in_bl(biased); \
        factor = from_ebx(); \
        wall_visibility = multiply_visibility(wall_visibility, factor); \
    } \
}

DEFINE_VISIBILITY(scale_ceiling_visibility, in_dh)
DEFINE_VISIBILITY(scale_floor_visibility, in_dl)
