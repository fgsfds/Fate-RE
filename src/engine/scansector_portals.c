/* Queue nearby portal sectors and prepare wall projection. */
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
    Dword sector, camera_x, portal_length, last_x, last_y, end_x, start_x, wall_pointer;
    Dword scan_begin, bunch_begin, wall_end, wall_begin, scan_cursor, sprite_or_wall;
} PortalFrame;

typedef struct {
    Dword x, y;
    short next_point, next_wall, next_sector, flags;
} PortalWall;

extern const volatile Dword globalposx, globalposy, view_ray_x, view_ray_y;
extern const volatile unsigned char wall[], scan_previous_point[], room_sectors_seen[], pow2char[];
extern volatile short scan_sector_stack[], scan_sector_depth;
extern short ax(short), dx(short), si(short), from_ax(void), from_si(void), from_dx(void);
extern unsigned char ah(unsigned char), dl(unsigned char), from_al(void), from_dl(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];

void scan_load_wall_pointers(void)
{
    volatile PortalFrame frame;
    esi(frame.wall_pointer);
    eax(frame.wall_pointer);
    ecx(frame.wall_pointer);
}

#pragma aux scan_load_y_wall_pointer value [ebp];
Dword scan_load_y_wall_pointer(void)
{
    volatile PortalFrame frame;
    return frame.wall_pointer;
}

void scan_find_wall_successor(void)
{
    volatile PortalFrame frame;
    edx(globalposx);
    eax(((const volatile PortalWall *)from_eax())->next_point);
    ecx(((const volatile PortalWall *)from_ecx())->x);
    eax(from_eax() << 5);
    ecx(from_ecx() - from_edx());
    eax(from_eax() + (Dword)wall);
    ebx(globalposy);
    frame.start_x = from_ecx();
    ecx(((const volatile PortalWall *)from_eax())->x);
    si(((const volatile PortalWall *)from_esi())->next_sector);
    ecx(from_ecx() - from_edx());
}

#pragma aux scan_read_wall_start_y value [ebp];
Dword scan_read_wall_start_y(void)
{
    return ((const volatile PortalWall *)from_ebp())->y;
}

#pragma aux scan_subtract_camera_y value [ebp];
Dword scan_subtract_camera_y(void)
{
    return from_ebp() - from_ebx();
}

void scan_prepare_wall_y(void)
{
    volatile PortalFrame frame;
    frame.end_x = from_ecx();
    ecx(((const volatile PortalWall *)from_eax())->y);
}

int scan_has_portal_neighbor(void)
{
    ecx(from_ecx() - from_ebx());
    return from_si() >= 0;
}

int scan_portal_is_blocked(void)
{
    volatile PortalFrame frame;
    eax(frame.wall_pointer);
    ax(((const volatile PortalWall *)from_eax())->flags);
    ah(0);
    al(from_al() & 0x20);
    eax(from_ax());
    return from_eax() != 0;
}

int scan_portal_neighbor_seen(void)
{
    eax(from_si());
    eax((Coord)from_eax() >> 3);
    edx(0);
    dl(room_sectors_seen[from_eax()]);
    eax(from_esi());
    ah(0);
    al(from_al() & 7);
    eax(from_ax());
    al(pow2char[from_eax()]);
    eax(from_eax() & 255);
    return (from_edx() & from_eax()) != 0;
}

int scan_portal_side_is_close(void)
{
    volatile PortalFrame frame;
    edx(frame.start_x);
    edx(from_edx() * from_ecx());
    eax(frame.end_x);
    eax(from_eax() * from_ebp());
    edx(from_edx() - from_eax());
    eax(from_edx());
    edx(from_edx() + 0x40000UL);
    return from_edx() < 0x80000UL;
}

void scan_portal_length_squared(void)
{
    volatile PortalFrame frame;
    edx(frame.end_x);
    ebx(frame.start_x);
    edx(from_edx() - from_ebx());
    ebx(from_edx());
    ebx(from_ebx() * from_edx());
    edx(from_ecx());
    edx(from_edx() - from_ebp());
    edx(from_edx() * from_edx());
    ebx(from_ebx() + from_edx());
    frame.portal_length = from_ebx();
    ebx(from_eax());
    edi(frame.portal_length);
}

int scan_portal_is_within_distance(void)
{
    return (Coord)from_eax() <= (Coord)from_edi();
}

void scan_queue_portal_neighbor(void)
{
    dx(scan_sector_depth);
    eax(from_dx());
    edx(from_edx() + 1);
    scan_sector_stack[from_eax()] = from_si();
    scan_sector_depth = from_dx();
}

int scan_is_first_wall(void)
{
    volatile PortalFrame frame;
    eax(frame.sprite_or_wall);
    return from_ax() == (short)frame.wall_begin;
}

int scan_can_reuse_wall_projection(void)
{
    volatile PortalFrame frame;
    eax(from_ax());
    eax(from_eax() << 5);
    esi(frame.sprite_or_wall);
    return from_si() == *(const volatile short *)(scan_previous_point + from_eax());
}

void scan_start_wall_projection(void)
{
    volatile PortalFrame frame;
    esi(frame.start_x);
    edi(view_ray_y);
    ebx(view_ray_x);
    eax(from_ebp());
    esi(0UL - from_esi());
}

void scan_wall_projection_second_axis(void)
{
    volatile PortalFrame frame;
    edi(view_ray_y);
    ebx(view_ray_x);
    frame.camera_x = from_eax();
    esi(from_ebp());
    eax(frame.start_x);
}

void scan_restore_wall_projection_x(void)
{
    volatile PortalFrame frame;
    eax(frame.last_x);
}

#pragma aux scan_restore_wall_projection_y value [ebp];
Dword scan_restore_wall_projection_y(void)
{
    volatile PortalFrame frame;
    return frame.last_y;
}

void scan_store_wall_projection_x(void)
{
    volatile PortalFrame frame;
    frame.camera_x = from_eax();
}

void scan_start_successor_projection(void)
{
    volatile PortalFrame frame;
    esi(frame.end_x);
    edi(view_ray_y);
    ebx(view_ray_x);
    eax(from_ecx());
    esi(0UL - from_esi());
}
