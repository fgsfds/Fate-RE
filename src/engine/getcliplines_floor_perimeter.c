/* Test the facing floor-sprite edges and emit their offset collision lines.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    Dword y_repeat, sine, cosine, tile_height, tile_width;
    Dword y_basis, x_basis, sprite_z;
    Dword max_x;
    Dword wall_hit_tag;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword sprite_flags;
    Dword end_y, end_x;
    SectorWord wall_index;
    Dword start_y, start_x, pending_sector;
    unsigned char blocks;
    unsigned char before_arguments[0x13];
    Dword goal_y;
    SectorWord first_sector;
    Dword wall_distance;
    Dword ceiling_clearance, floor_clearance;
    unsigned char mode;
} ClipLinesFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];







typedef struct {
    Dword x, y, z;
    short flags, tile;
    unsigned char shade, palette, clip_distance, filler, x_repeat;
    unsigned char y_repeat;
    signed char x_offset, y_offset;
    unsigned char before_angle[4];
    short angle;
    unsigned char unused[14];
} ClipSprite;





extern const volatile Dword clip_quad_x[4], clip_quad_y[4];
extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];

typedef struct {
    Dword arguments[1];
    ClipLinesFrame frame;
} FloorClipAfterOneArgument;
typedef struct {
    Dword arguments[2];
    ClipLinesFrame frame;
} FloorClipAfterTwoArguments;
typedef struct {
    Dword arguments[3];
    ClipLinesFrame frame;
} FloorClipAfterThreeArguments;

void floor_clip_edge_23_first_coordinates(void)
{
    volatile ClipLinesFrame frame;
    edi(frame.x);
    ebx(clip_quad_x[2]);
    eax(clip_quad_y[3]);
}

void floor_clip_edge_23_first_product(void)
{
    ebx(from_ebx() - from_edi());
    eax(from_eax() - from_ebp());
    ebx(from_ebx() * from_eax());
}

int floor_clip_edge_23_faces_origin(void)
{
    Dword x = edx(clip_quad_x[3]);
    Dword y = eax(clip_quad_y[2]);
    x = edx(x - from_edi());
    y = eax(y - from_ebp());
    y = eax(y * x);
    return (long)from_ebx() < (long)y;
}

int floor_clip_edge_12_faces_origin(void)
{
    volatile ClipLinesFrame frame;
    Dword origin_x = eax(frame.x);
    Dword first = edx(clip_quad_x[1]);
    Dword origin_y = ebx(frame.y);
    Dword y, x;
    first = edx(first - origin_x);
    y = eax(clip_quad_y[2]);
    y = eax(y - origin_y);
    first = edx(first * y);
    origin_x = ecx(frame.x);
    origin_y = esi(frame.y);
    x = ebx(clip_quad_x[2]);
    y = eax(clip_quad_y[1]);
    x = ebx(x - origin_x);
    y = eax(y - origin_y);
    y = eax(y * x);
    return (long)first < (long)y;
}

void floor_clip_edge_30_first_coordinates(void)
{
    ebx(clip_quad_x[3]);
    eax(clip_quad_y[0]);
}

void floor_clip_edge_30_first_product(void)
{
    ebx(from_ebx() - from_ecx());
    eax(from_eax() - from_esi());
    ebx(from_ebx() * from_eax());
}

int floor_clip_edge_30_faces_origin(void)
{
    Dword x = edx(clip_quad_x[0]);
    Dword y = eax(clip_quad_y[3]);
    x = edx(x - from_ecx());
    y = eax(y - from_esi());
    y = eax(y * x);
    return (long)from_ebx() < (long)y;
}

#pragma aux floor_clip_test_radius_ebp value [ebp];
Dword floor_clip_test_radius_ebp(void)
{
    volatile ClipLinesFrame frame;
    return frame.radius;
}

void floor_clip_test_radius_esi(void)
{
    volatile ClipLinesFrame frame;
    esi(frame.radius);
}

void floor_clip_test_end_0(void)
{
    eax(clip_quad_y[0]);
    edx(clip_quad_x[0]);
}

void floor_clip_test_start_1(void)
{
    ecx(clip_quad_y[1]);
    ebx(clip_quad_x[1]);
}

void floor_clip_test_end_1(void)
{
    eax(clip_quad_y[1]);
    edx(clip_quad_x[1]);
}

void floor_clip_test_start_2(void)
{
    ecx(clip_quad_y[2]);
    ebx(clip_quad_x[2]);
}

void floor_clip_test_end_2_y(void)
{
    volatile FloorClipAfterOneArgument args;
    edi(clip_quad_y[2]);
    edx(args.frame.mid_y);
}

#pragma aux floor_clip_test_end_2_x value [ebp];
Dword floor_clip_test_end_2_x(void)
{
    return clip_quad_x[2];
}

void floor_clip_test_start_3(void)
{
    ecx(clip_quad_y[3]);
    ebx(clip_quad_x[3]);
}

void floor_clip_test_end_3_y(void)
{
    volatile FloorClipAfterOneArgument args;
    edi(clip_quad_y[3]);
    edx(args.frame.mid_y);
}

#pragma aux floor_clip_test_end_3_x value [ebp];
Dword floor_clip_test_end_3_x(void)
{
    return clip_quad_x[3];
}

void floor_clip_test_start_0(void)
{
    ecx(clip_quad_y[0]);
    ebx(clip_quad_x[0]);
}

void floor_clip_test_mid_x(void)
{
    volatile FloorClipAfterTwoArguments args;
    eax(args.frame.mid_x);
}

void floor_clip_test_center(void)
{
    volatile FloorClipAfterThreeArguments args;
    eax(args.frame.mid_x);
    edx(args.frame.mid_y);
}

extern int clipinsideboxline(Dword x, Dword y, Dword x0, Dword y0, Dword x1, Dword y1, Dword radius);
#pragma aux clipinsideboxline parm [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];

int test_floor_clip_edge_with_ebp_radius(void)
{
    return clipinsideboxline(from_eax(), from_edx(), from_ebx(), from_ecx(),
                             from_edx(), from_eax(), from_ebp()) != 0;
}

int test_floor_clip_edge_with_esi_radius(void)
{
    return clipinsideboxline(from_eax(), from_edx(), from_ebx(), from_ecx(),
                             from_ebp(), from_edi(), from_esi()) != 0;
}

void prepare_floor_clip_edge_01_tag(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    ebx(frame.y_basis);
    esi(frame.x_basis);
}

#pragma aux load_floor_clip_y_basis_into_ebp value [ebp];
Dword load_floor_clip_y_basis_into_ebp(void)
{
    volatile ClipLinesFrame frame;
    return frame.y_basis;
}

void prepare_floor_clip_edge_01_line(void)
{
    ecx(clip_quad_y[0]);
    edx(clip_quad_y[1]);
    eax(from_eax() + 0xc000);
    ecx(from_ecx() + from_ebx());
    edx(from_edx() + from_esi());
    ebx(clip_quad_x[0]);
}

void finish_floor_clip_edge_01_line(void)
{
    eax(clip_quad_x[1]);
    ebx(from_ebx() + from_esi());
    eax(from_eax() - from_ebp());
}

void prepare_floor_clip_edge_23_line(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    edx(frame.x_basis);
    esi(frame.x_basis);
    edi(frame.y_basis);
    ecx(clip_quad_y[2]);
    ebx(clip_quad_x[2]);
    eax(from_eax() + 0xc000);
    ebx(from_ebx() - from_edx());
}

void finish_floor_clip_edge_23_line(void)
{
    volatile FloorClipAfterOneArgument args;
    eax(args.frame.y_basis);
    edx(clip_quad_y[3]);
    ecx(from_ecx() - from_eax());
    eax(clip_quad_x[3]);
    edx(from_edx() - from_esi());
    eax(from_eax() + from_edi());
}

void prepare_floor_clip_edge_12_tag(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    ebx(frame.x_basis);
    esi(frame.y_basis);
}

#pragma aux load_floor_clip_x_basis_into_ebp value [ebp];
Dword load_floor_clip_x_basis_into_ebp(void)
{
    volatile ClipLinesFrame frame;
    return frame.x_basis;
}

void prepare_floor_clip_edge_12_line(void)
{
    ecx(clip_quad_y[1]);
    edx(clip_quad_y[2]);
    eax(from_eax() + 0xc000);
    ecx(from_ecx() + from_ebx());
    edx(from_edx() - from_esi());
    ebx(clip_quad_x[1]);
}

void finish_floor_clip_edge_12_line(void)
{
    eax(clip_quad_x[2]);
    ebx(from_ebx() - from_esi());
    eax(from_eax() - from_ebp());
}

void prepare_floor_clip_edge_30_line(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    edx(frame.y_basis);
    esi(frame.y_basis);
    edi(frame.x_basis);
    ecx(clip_quad_y[3]);
    ebx(clip_quad_x[3]);
    eax(from_eax() + 0xc000);
    ebx(from_ebx() + from_edx());
}

void finish_floor_clip_edge_30_line(void)
{
    volatile FloorClipAfterOneArgument args;
    eax(args.frame.x_basis);
    edx(clip_quad_y[0]);
    ecx(from_ecx() - from_eax());
    eax(clip_quad_x[0]);
    edx(from_edx() + from_esi());
    eax(from_eax() + from_edi());
}
