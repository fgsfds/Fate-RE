typedef unsigned long Dword;
typedef long Coordinate;

typedef struct {
    Dword scratch00[9];
    Coordinate first_wall;
    Dword scratch2c[3];
    Coordinate ceiling_z, floor_z;
    Dword scratch40[6];
    Coordinate wall_end;
    Dword scratch5c[6];
    Coordinate sector_index;
    Dword scratch78[11];
    Coordinate paired_wall;
    Dword scratcha8;
    unsigned char line_color;
} OverlayFrame;

typedef struct {
    Coordinate x, y;
    short point2, next_wall, next_sector, flags;
} WallLink;

/* These stack arguments describe fields in the caller's established frame.
   The original branches and continuations consume the selected instructions. */
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void al(unsigned char);
#pragma aux al = parm [al] modify exact [];
extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), dl(unsigned char);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux dl = parm [dl] modify exact [];
extern const volatile Coordinate overlay_ceil_z[], overlay_floor_z[];
extern const volatile unsigned char shown_walls[];
extern const volatile short listener_index, paired_wall_flags[];
extern const volatile unsigned char player_mode[];

extern void overlay_continuation_32b33(void);
#pragma aux overlay_continuation_32b33 parm [] aborts modify exact [];
extern void overlay_continuation_329f1(void);
#pragma aux overlay_continuation_329f1 parm [] aborts modify exact [];

void overlay_save_wall_end(volatile OverlayFrame frame)
{
    frame.wall_end = from_ecx();
}

void overlay_save_first_wall_and_ceiling(volatile OverlayFrame frame)
{
    frame.first_wall = from_edx();
    frame.ceiling_z = from_ebx();
}

void overlay_save_floor(volatile OverlayFrame frame)
{
    frame.floor_z = from_eax();
}

#pragma code_seg("CG3287e")
void overlay_find_paired_wall(volatile OverlayFrame frame)
{
    const volatile WallLink *wall = (const volatile WallLink *)from_ebp();
    eax(wall->next_wall);
    frame.paired_wall = from_eax();
    if ((Coordinate)from_eax() < 0)
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG328a3")
void overlay_current_wall_is_visible(volatile OverlayFrame frame);
#pragma aux overlay_current_wall_is_visible modify exact [eax ecx edx];
void overlay_current_wall_is_visible(volatile OverlayFrame frame)
{
    Dword bit;
    eax(frame.first_wall);
    bit = frame.first_wall;
    ecx(bit);
    edx(0);
    eax((Coordinate)from_eax() >> 3);
    bit &= 7;
    ecx(bit);
    dl(shown_walls[from_eax()]);
    eax(1);
    eax(from_eax() << bit);
    if (!((from_edx() & from_eax()) != 0))
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")

int overlay_compare_portal_ceiling(volatile OverlayFrame);
#pragma aux overlay_compare_portal_ceiling modify exact [eax ebx ecx];
int overlay_compare_portal_ceiling(volatile OverlayFrame frame)
{
    const volatile WallLink *wall = (const volatile WallLink *)from_ebp();
    eax(wall->next_sector);
    ecx(from_eax());
    ecx(from_ecx() << 2);
    ecx(from_ecx() + from_eax());
    ecx(from_ecx() << 3);
    ebx(frame.ceiling_z);
    return (Coordinate)from_ebx() ==
        *(const volatile Coordinate *)((const volatile unsigned char *)overlay_ceil_z + from_ecx());
}

int overlay_compare_portal_floor(volatile OverlayFrame frame)
{
    Coordinate floor = *(const volatile Coordinate *)((const volatile unsigned char *)overlay_floor_z + from_ecx());
    eax(floor);
    return (Coordinate)from_eax() == frame.floor_z;
}

#pragma code_seg("CG3293e")
void overlay_default_line_color(volatile OverlayFrame frame)
{
    frame.line_color = 0x98;
    eax(listener_index);
    al(player_mode[from_eax()]);
    eax(from_eax() & 0xff);
    if (!(from_eax() == 2))
        overlay_continuation_329f1();
}
#pragma code_seg("_TEXT")

void overlay_special_line_color(volatile OverlayFrame frame)
{
    frame.line_color = 0xc;
}


int overlay_pair_is_later(volatile OverlayFrame frame)
{
    eax(frame.paired_wall);
    return (Coordinate)from_eax() > frame.first_wall;
}

#pragma code_seg("CG328d9")
void overlay_paired_wall_is_visible(volatile OverlayFrame frame);
#pragma aux overlay_paired_wall_is_visible modify exact [eax ecx edx];
void overlay_paired_wall_is_visible(volatile OverlayFrame frame)
{
    Dword bit;
    eax((Coordinate)from_eax() >> 3);
    al(shown_walls[from_eax()]);
    bit = frame.paired_wall;
    ecx(bit);
    edx(1);
    bit &= 7;
    ecx(bit);
    eax(from_eax() & 0xff);
    edx(from_edx() << bit);
    eax(from_eax() & from_edx());
    if ((Coordinate)from_eax() > 0)
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG3291b")
void overlay_portal_has_special_flags(void);
#pragma aux overlay_portal_has_special_flags modify exact [eax edx];
void overlay_portal_has_special_flags(void)
{
    const volatile WallLink *wall = (const volatile WallLink *)from_ebp();
    eax(wall->next_wall);
    eax(from_eax() << 5);
    edx(wall->flags);
    eax(*(const volatile short *)((const volatile unsigned char *)paired_wall_flags + from_eax()));
    eax(from_eax() | from_edx());
    if (!((from_eax() & 0x30) != 0))
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")
