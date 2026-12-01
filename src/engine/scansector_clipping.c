/* Clip projected wall endpoints to the viewport. */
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
    Dword sector, left_x, portal_length, right_x, right_z, end_x, start_x;
} ScanClipFrame;

extern const volatile short room_scan_count;
extern const volatile Dword xdimen, half_view_width, view_ray_x, view_ray_y;
extern volatile Dword scan_left_column[], scan_right_column[], scan_left_depth[], scan_right_depth[];

void scan_save_successor_x(void)
{
    volatile ScanClipFrame frame;
    edi(view_ray_y);
    ebx(view_ray_x);
    frame.right_x = from_eax();
    esi(from_ecx());
    eax(frame.end_x);
}
int scan_store_right_z_and_test_left_z(void)
{
    volatile ScanClipFrame frame;
    frame.right_z = from_eax();
    return (Coord)from_ebp() >= 256;
}
int scan_right_z_is_visible(void) { return (Coord)from_eax() >= 256; }

void scan_wall_facing_inputs(void)
{
    volatile ScanClipFrame frame;
    esi(frame.right_x);
    ebx(frame.right_z);
    eax(frame.left_x);
    edi(from_ebp());
    esi(0UL - from_esi());
}
int scan_wall_faces_camera(void) { return (Coord)from_edx() < 0; }

int scan_left_endpoint_inside_left_plane(void)
{
    volatile ScanClipFrame frame;
    eax(from_ebp());
    edx(frame.left_x);
    eax(0UL - from_eax());
    return (Coord)from_eax() <= (Coord)from_edx();
}
int scan_left_endpoint_inside_right_plane(void) { return (Coord)from_ebp() >= (Coord)from_edx(); }
int scan_left_depth_nonzero(void) { return from_ebp() != 0; }

void scan_prepare_left_screen_projection(void)
{
    ebx(half_view_width);
    ecx(from_ebp());
    eax(from_edx());
}
int scan_store_projected_left_column(void)
{
    volatile ScanClipFrame frame;
    edx(half_view_width);
    edx(from_edx() + from_eax());
    eax(room_scan_count);
    eax(from_eax() << 2);
    ecx(frame.left_x);
    *(volatile Dword *)((volatile unsigned char *)scan_left_column + from_eax()) = from_edx();
    return (Coord)from_ecx() >= 0;
}
void scan_round_left_column(void)
{
    esi(from_edx() + 1);
    *(volatile Dword *)((volatile unsigned char *)scan_left_column + from_eax()) = from_esi();
}
int scan_left_column_in_viewport(void)
{
    eax(room_scan_count);
    eax(from_eax() << 2);
    edi(xdimen);
    return (Coord)from_edi() > *(const volatile Coord *)((const volatile unsigned char *)scan_left_column + from_eax());
}
void scan_clamp_left_column(void)
{
    edx(from_edi() - 1);
    *(volatile Dword *)((volatile unsigned char *)scan_left_column + from_eax()) = from_edx();
}
void scan_record_left_endpoint_depth(void)
{
    eax(room_scan_count);
    scan_left_depth[from_eax()] = from_ebp();
}
int scan_right_endpoint_crosses_left_plane(void)
{
    volatile ScanClipFrame frame;
    eax(frame.right_z);
    ebx(frame.right_x);
    eax(0UL - from_eax());
    return (Coord)from_eax() <= (Coord)from_ebx();
}
int scan_clip_left_screen_plane(void)
{
    volatile ScanClipFrame frame;
    eax(room_scan_count);
    ecx(0);
    esi(frame.right_z);
    scan_left_column[from_eax()] = from_ecx();
    eax(from_ebp());
    eax(from_eax() - from_esi());
    eax(from_eax() + from_edx());
    eax(from_eax() - from_ebx());
    return from_eax() != 0;
}
void scan_prepare_left_edge_intersection(void)
{
    ebx(from_edx() + from_ebp());
    edx(from_esi());
    edx(from_edx() - from_ebp());
    ecx(from_eax());
    eax(from_edx());
}
void scan_record_left_intersection_depth(void)
{
    edx(from_eax() + from_ebp());
    eax(room_scan_count);
    scan_left_depth[from_eax()] = from_edx();
}
int scan_left_intersection_is_visible(void)
{
    eax(room_scan_count);
    eax(from_eax() << 2);
    return *(const volatile Coord *)((const volatile unsigned char *)scan_left_depth + from_eax()) >= 256;
}

int scan_right_endpoint_inside_right_plane(void)
{
    volatile ScanClipFrame frame;
    edx(frame.right_x);
    ebx(frame.right_z);
    return (Coord)from_edx() <= (Coord)from_ebx();
}
int scan_right_endpoint_inside_left_plane(void)
{
    eax(from_ebx());
    eax(0UL - from_eax());
    return (Coord)from_eax() <= (Coord)from_edx();
}
int scan_right_depth_nonzero(void) { return from_ebx() != 0; }
void scan_prepare_right_screen_projection(void)
{
    volatile ScanClipFrame frame;
    ecx(frame.right_z);
    ebx(half_view_width);
    eax(from_edx());
}
int scan_store_projected_right_column(void)
{
    volatile ScanClipFrame frame;
    edx(half_view_width);
    edx(from_edx() + from_eax());
    eax(room_scan_count);
    edx(from_edx() - 1);
    eax(from_eax() << 2);
    esi(frame.right_x);
    *(volatile Dword *)((volatile unsigned char *)scan_right_column + from_eax()) = from_edx();
    return (Coord)from_esi() >= 0;
}
void scan_round_right_column(void)
{
    edi(from_edx() + 1);
    *(volatile Dword *)((volatile unsigned char *)scan_right_column + from_eax()) = from_edi();
}
int scan_right_column_in_viewport(void)
{
    eax(room_scan_count);
    eax(from_eax() << 2);
    ebx(xdimen);
    return (Coord)from_ebx() > *(const volatile Coord *)((const volatile unsigned char *)scan_right_column + from_eax());
}
void scan_clamp_right_column(void)
{
    edx(from_ebx() - 1);
    *(volatile Dword *)((volatile unsigned char *)scan_right_column + from_eax()) = from_edx();
}
void scan_get_right_endpoint_depth(void)
{
    volatile ScanClipFrame frame;
    eax(room_scan_count);
    edx(frame.right_z);
}
int scan_left_endpoint_crosses_right_plane(void)
{
    volatile ScanClipFrame frame;
    ecx(frame.left_x);
    return (Coord)from_ebp() >= (Coord)from_ecx();
}
int scan_clip_right_screen_plane(void)
{
    volatile ScanClipFrame frame;
    edx(xdimen);
    edx(from_edx() - 1);
    *(volatile Dword *)((volatile unsigned char *)scan_right_column + from_eax()) = from_edx();
    eax(frame.right_x);
    eax(from_eax() - from_ecx());
    eax(from_eax() + from_ebp());
    eax(from_eax() - from_ebx());
    return from_eax() != 0;
}
void scan_prepare_right_edge_intersection(void)
{
    volatile ScanClipFrame frame;
    ebx(from_ebp());
    edx(frame.right_z);
    ebx(from_ebx() - from_ecx());
    edx(from_edx() - from_ebp());
    ecx(from_eax());
    eax(from_edx());
}
void scan_get_right_intersection_depth(void)
{
    edx(from_eax() + from_ebp());
    eax(room_scan_count);
}
int scan_record_right_depth(void)
{
    scan_right_depth[from_eax()] = from_edx();
    esi(room_scan_count);
    eax(from_esi());
    eax(from_eax() << 2);
    return *(const volatile Coord *)((const volatile unsigned char *)scan_right_depth + from_eax()) >= 256;
}
int scan_columns_have_nonnegative_width(void)
{
    edx(*(const volatile Dword *)((const volatile unsigned char *)scan_left_column + from_eax()));
    return (Coord)from_edx() <= *(const volatile Coord *)((const volatile unsigned char *)scan_right_column + from_eax());
}
