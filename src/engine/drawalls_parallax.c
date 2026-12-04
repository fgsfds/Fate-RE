/* Parallax plane setup in the private drawalls frame.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_ceiling[0x10];
    short ceiling_tile;
    unsigned char before_ceiling_shade[2];
    signed char ceiling_shade;
    unsigned char ceiling_palette;
    unsigned char before_floor[2];
    short floor_tile;
    unsigned char before_floor_shade[2];
    signed char floor_shade;
    unsigned char floor_palette;
} PlaneSector;

typedef struct {
    unsigned char before_horizon[0xc];
    long horizon;
    unsigned char before_sector[0x14];
    const volatile PlaneSector *sector;
} ParallaxFrame;

extern volatile long globalhoriz;
extern const volatile long parallaxyscale, viewport_height;
extern volatile Dword pal, orientation;
extern volatile short picture;
extern volatile long shade, wall_visibility;
extern const volatile long parallax_visibility;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern short in_ax(short), in_dx(short), in_di(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];
#pragma aux in_di = "" parm [di] value [di] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern Dword from_eax(void);
#pragma aux from_eax = "" value [eax] modify exact [];

extern void parallax_frame(volatile ParallaxFrame *);
#pragma aux parallax_frame = "" parm [edi] modify exact [];

/* The original signed 32x32 multiply and shift remain in the linked ASM. */
extern long multiply_horizon_delta(long, long);
#pragma aux multiply_horizon_delta parm [eax] [ebx] value [eax] modify exact [eax edx];
#pragma aux adjust_parallax_horizon parm [ebx] modify exact [eax edx edi];
void adjust_parallax_horizon(long scale)
{
    volatile ParallaxFrame frame;
    unsigned long center, delta;
    unsigned long scaled;
    parallax_frame(&frame);
    center = eax(viewport_height);
    delta = edx(frame.horizon);
    center = eax((long)center >> 1);
    delta = edx(delta - center);
    scaled = multiply_horizon_delta(delta, scale);
    center = edx(viewport_height);
    globalhoriz = eax(scaled + edx((long)center >> 1));
}

/* The private call stands in for the original conditional fall-through. */
extern void scale_horizon(long);
#pragma aux scale_horizon parm [ebx] modify exact [eax edx];

#pragma aux save_parallax_horizon modify exact [eax ebx edx edi];
void save_parallax_horizon(void)
{
    volatile ParallaxFrame frame;
    long horizon, scale;
    parallax_frame(&frame);
    horizon = eax(globalhoriz);
    scale = ebx(parallaxyscale);
    frame.horizon = horizon;
    if (scale != 65536L)
        scale_horizon(scale);
}

#define DEFINE_PLANE_SETUP(name, plane, clear_tile) \
void name(void) \
{ \
    volatile ParallaxFrame frame; \
    const volatile PlaneSector *sector; \
    short tile; \
    parallax_frame(&frame); \
    sector = (const volatile PlaneSector *)edx((Dword)frame.sector); \
    eax(0); \
    in_al(sector->plane##_palette); \
    { \
        Dword clear_orientation = ecx(0); \
        pal = from_eax(); \
        orientation = clear_orientation; \
    } \
    tile = in_ax(sector->plane##_tile); \
    picture = tile; \
    if ((eax((long)tile) & 0xfffff000UL) != 0) \
        picture = clear_tile(0); \
    sector = (const volatile PlaneSector *)eax((Dword)frame.sector); \
    shade = eax(sector->plane##_shade); \
    wall_visibility = eax(parallax_visibility); \
}

#pragma aux setup_parallax_ceiling modify exact [eax ecx edx edi];
DEFINE_PLANE_SETUP(setup_parallax_ceiling, ceiling, in_dx)
#pragma aux setup_parallax_floor modify exact [eax ecx edx edi];
DEFINE_PLANE_SETUP(setup_parallax_floor, floor, in_di)
