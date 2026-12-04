typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[6], wall_index, scratch2c[11], wall_end, scratch5c[9];
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, scratch98, first_x, first_y, paired_wall, delta_y;
    unsigned char color;
} OverlayProjectionFrame;

typedef struct {
    Dword x, y;
    short point2;
} WallPoint;

extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void),
    from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern void al(unsigned char);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
#pragma aux edi = parm [edi] modify exact [];
#pragma aux al = parm [al] modify exact [];

extern const volatile unsigned char world_walls[];

/* Load the paired outer-wall endpoint and cache its index for the next wall. */
void overlay_outer_wall_endpoint(volatile OverlayProjectionFrame);
#pragma aux overlay_outer_wall_endpoint modify exact [eax ebx ecx edx esi edi];
void overlay_outer_wall_endpoint(volatile OverlayProjectionFrame frame)
{
    const volatile WallPoint *wall = (const volatile WallPoint *)from_ebp();
    const volatile WallPoint *endpoint;
    eax((long)wall->point2);
    frame.paired_wall = from_eax();
    eax(from_eax() << 5);
    edx(frame.camera_x);
    eax((Dword)world_walls + from_eax());
    ebx(frame.camera_y);
    edi(frame.x_basis0);
    endpoint = (const volatile WallPoint *)from_eax();
    ecx(endpoint->x);
    eax(endpoint->y);
    ecx(from_ecx() - from_edx());
    eax(from_eax() - from_ebx());
    ebx(frame.x_basis1);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

extern const volatile Dword presentation_height;
typedef struct {
    short first_wall, wall_count;
    Dword padding;
} SectorWallRange;

extern const volatile SectorWallRange sector[];
extern void push_outer_wall_color(Dword);
#pragma aux push_outer_wall_color = "" parm routine [] modify exact [];

void overlay_outer_wall_line_color(void);
#pragma aux overlay_outer_wall_line_color modify exact [edx];
void overlay_outer_wall_line_color(void)
{
    edx(presentation_height);
    push_outer_wall_color(0x18);
}

typedef struct {
    Dword outgoing_color;
    OverlayProjectionFrame frame;
} OverlayOuterWallCallFrame;

void overlay_outer_wall_line_coordinates(volatile OverlayOuterWallCallFrame);
#pragma aux overlay_outer_wall_line_coordinates modify exact [eax ebx ecx edx];
void overlay_outer_wall_line_coordinates(volatile OverlayOuterWallCallFrame call)
{
    edx(from_edx() << 11);
    ebx(call.frame.second_x);
    eax(from_eax() + from_edx());
    edx(call.frame.first_y);
    call.frame.second_y = from_eax();
    ecx(from_eax());
    eax(call.frame.first_x);
}

void overlay_outer_sector_wall_range(void);
#pragma aux overlay_outer_sector_wall_range modify exact [eax edx];
void overlay_outer_sector_wall_range(void)
{
    eax(from_ebp());
    eax(from_eax() << 2);
    eax(from_eax() + from_ebp());
    edx(sector[from_eax()].first_wall);
    eax(sector[from_eax()].wall_count);
}

void overlay_outer_wall_range_frame(volatile OverlayProjectionFrame);
#pragma aux overlay_outer_wall_range_frame modify exact [eax ebx edx];
void overlay_outer_wall_range_frame(volatile OverlayProjectionFrame frame)
{
    ebx(from_edx() + from_eax());
    eax(-1UL);
    frame.wall_end = from_ebx();
    frame.wall_index = from_edx();
    edx(from_edx() << 5);
    frame.paired_wall = from_eax();
}
