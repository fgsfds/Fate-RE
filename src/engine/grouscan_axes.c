/* Set up the slope depth plane and rotate wall-aligned texture axes. */
typedef unsigned long Dword;
typedef long Coord;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void), from_ebp(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

typedef struct {
    Dword last_column, first_column, wall_delta_y, rotation_x, scratch10, row_depth, negative_wall_y, tilt;
    Dword rotation_y, wall_y, scratch28, wall_x, wall_pointer, column_factor, scratch38, scratch3c;
    Dword scratch40, scratch44, rotation_scratch;
} SlopeAxisFrame;

typedef struct {
    Dword x, y;
    short next_point;
} SlopeAxisWall;

extern volatile Dword globalx1, globaly1, globalx2, globaly2, globalzd;
extern volatile Dword slope_raster_depth, slope_raster_depth_step, slope_reciprocal_scratch;
extern volatile Dword slope_view_axis_x, slope_view_axis_y;
extern const volatile Dword globalposx, globalposy, half_view_width, view_width_reciprocal;
extern const volatile Dword view_ray_x, view_ray_y, viewingrange_reciprocal_scaled, globalhoriz;
extern const volatile unsigned char wall[], wall_y[], slope_float_exponent_byte, slope_orientation;
extern const volatile unsigned short sqrtable[];
extern unsigned char bh(unsigned char), bl(unsigned char), cl(unsigned char), from_bh(void), from_bl(void);
extern unsigned short bx(unsigned short);
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_bh = "" value [bh] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];

void slope_setup_column_origin(void)
{
    volatile SlopeAxisFrame frame;
    eax(globalposx);
    eax(from_eax() << 8);
    globalx1 = from_eax();
    eax(globalposy);
    eax(from_eax() << 8);
    edx(half_view_width);
    globaly1 = from_eax();
    edi(from_eax());
    eax(frame.first_column);
    eax(from_eax() - from_edx());
    edx(view_width_reciprocal);
    edx(from_edx() * from_eax());
    esi(view_ray_x);
    edi(0UL - from_edi());
    esi(from_esi() << 4);
    globaly1 = from_edi();
    eax(view_ray_y);
    ebx(from_edx());
    frame.column_factor = from_edx();
}

void slope_record_x_projection(void)
{
    esi(from_esi() - from_eax());
    globalx2 = from_esi();
    esi(view_ray_y);
    eax(view_ray_x);
    esi(from_esi() << 4);
}

void slope_record_y_projection(void)
{
    esi(from_esi() + from_eax());
    eax(viewingrange_reciprocal_scaled);
    globaly2 = from_esi();
    eax(from_eax() << 9);
    esi(globalhoriz);
    globalzd = from_eax();
    ebx(from_eax());
    eax(1);
    eax(from_eax() - from_esi());
}

void slope_prepare_depth_inputs(void)
{
    volatile SlopeAxisFrame frame;
    frame.row_depth = from_eax();
    eax(frame.wall_y);
    edi(globalx2);
    frame.negative_wall_y = from_eax();
    eax(0UL - from_eax());
    ebx(globaly2);
    frame.negative_wall_y = from_eax();
    esi(from_eax());
    eax(frame.wall_x);
}

void slope_record_depth_and_prepare_step(void)
{
    volatile SlopeAxisFrame frame;
    edx(frame.row_depth);
    edx(from_edx() - from_eax());
    slope_raster_depth = from_edx();
    esi(frame.negative_wall_y);
    eax(frame.wall_x);
    edi(slope_view_axis_x);
    ebx(slope_view_axis_y);
}

int slope_aligned_to_wall(void)
{
    edx(from_eax());
    slope_raster_depth_step = from_eax();
    edx(0UL - from_edx());
    bh(slope_orientation);
    slope_raster_depth_step = from_edx();
    return (from_bh() & 64) != 0;
}

void slope_read_wall_x_rotation(void)
{
    volatile SlopeAxisFrame frame;
    eax(frame.wall_pointer);
    eax(((const volatile SlopeAxisWall *)from_eax())->next_point);
    edx(frame.wall_pointer);
    eax(from_eax() << 5);
    ebx(((const volatile SlopeAxisWall *)from_edx())->x);
    eax(*(const volatile Dword *)(wall + from_eax()));
    eax(from_eax() - from_ebx());
    ebx(from_ecx());
}

void slope_read_wall_y_rotation(void)
{
    volatile SlopeAxisFrame frame;
    frame.rotation_x = from_eax();
    eax(frame.wall_pointer);
    eax(((const volatile SlopeAxisWall *)from_eax())->next_point);
    edx(frame.wall_pointer);
    eax(from_eax() << 5);
    esi(((const volatile SlopeAxisWall *)from_edx())->y);
    eax(*(const volatile Dword *)(wall_y + from_eax()));
    eax(from_eax() - from_esi());
}

void slope_prepare_rotation_normalization(void)
{
    volatile SlopeAxisFrame frame;
    frame.rotation_y = from_eax();
    eax(frame.tilt);
    eax(from_eax() * from_eax());
    eax(from_eax() + 0x1000000);
    edi(frame.rotation_y);
    slope_reciprocal_scratch = from_eax();
}

int slope_normalization_needs_shift(void)
{
    bl(slope_float_exponent_byte);
    bl(from_bl() - 0x44);
    return (signed char)from_bl() >= 0;
}

void slope_sqrt_unshifted(void)
{
    ebx(0);
    bx(sqrtable[from_eax()]);
}

void slope_prepare_axis_rotation(void)
{
    volatile SlopeAxisFrame frame;
    ebx(from_ebx() >> 10);
    eax(slope_view_axis_x);
    ecx(from_ebx());
    frame.rotation_scratch = from_eax();
    eax(slope_view_axis_y);
    ebx(frame.rotation_x);
    frame.wall_delta_y = from_eax();
    esi(from_eax());
    eax(frame.rotation_scratch);
}

void slope_store_rotated_axis_x(void)
{
    volatile SlopeAxisFrame frame;
    esi(frame.rotation_scratch);
    slope_view_axis_x = from_eax();
    eax(frame.wall_delta_y);
    ebx(frame.rotation_x);
    eax(0UL - from_eax());
}

void slope_prepare_rotated_origin(void)
{
    volatile SlopeAxisFrame frame;
    slope_view_axis_y = from_eax();
    eax(frame.wall_pointer);
    edx(globalposx);
    eax(((const volatile SlopeAxisWall *)from_eax())->x);
    eax(from_eax() - from_edx());
    eax(from_eax() << 8);
    frame.rotation_scratch = from_eax();
    eax(frame.wall_pointer);
    ebx(globalposy);
    eax(((const volatile SlopeAxisWall *)from_eax())->y);
    eax(from_eax() - from_ebx());
    eax(from_eax() << 8);
    ebx(frame.rotation_x);
    frame.wall_delta_y = from_eax();
    frame.row_depth = from_eax();
    esi(from_eax());
    eax(frame.rotation_scratch);
    esi(0UL - from_esi());
    eax(0UL - from_eax());
    frame.row_depth = from_esi();
}

void slope_store_rotated_origin_x(void)
{
    volatile SlopeAxisFrame frame;
    esi(frame.rotation_scratch);
    ebx(frame.rotation_x);
    globalx1 = from_eax();
    eax(frame.row_depth);
}

void slope_prepare_rotated_view(void)
{
    volatile SlopeAxisFrame frame;
    globaly1 = from_eax();
    eax(globalx2);
    frame.rotation_scratch = from_eax();
    eax(globaly2);
    ebx(frame.rotation_x);
    frame.wall_delta_y = from_eax();
    esi(from_eax());
    eax(frame.rotation_scratch);
}

void slope_store_rotated_view_x(void)
{
    volatile SlopeAxisFrame frame;
    esi(frame.rotation_scratch);
    globalx2 = from_eax();
    eax(frame.wall_delta_y);
    ebx(frame.rotation_x);
    eax(0UL - from_eax());
}
void slope_store_rotated_view_y(void) { globaly2 = from_eax(); }
void slope_read_rotation_factor(void) { ebx(from_ecx()); }

void slope_sqrt_with_exponent(void)
{
    ecx(from_ebx() * 2);
    eax(from_eax() >> (from_ecx() & 31));
    cl(from_bl());
    ebx(0);
    bx(sqrtable[from_eax()]);
    ebx(from_ebx() << (from_ecx() & 31));
}
