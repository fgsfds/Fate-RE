typedef unsigned long Dword;
typedef long Coordinate;

typedef struct {
    Dword scratch04[28];
    Coordinate sector_index;
} OverlaySectorFrame;

typedef struct {
    Coordinate x, y;
    short point2, next_wall, next_sector, flags;
} WallLink;

extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_ebp(void);
extern unsigned char from_al(void), from_dl(void);
extern unsigned short from_cx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];

extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword);
extern void al(unsigned char), cx(unsigned short);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux al = parm [al] modify exact [];
#pragma aux cx = parm [cx] modify exact [];

extern const volatile Coordinate overlay_ceil_z[], overlay_floor_z[];
extern const volatile short paired_wall_flags[];
extern const volatile unsigned short map_floor_tile[];
extern const volatile unsigned char map_floor_shade[];

#define field_at(type, field, offset) \
    (*(const volatile type *)((const volatile unsigned char *)(field) + (offset)))

/* Sector indices become byte offsets for the 40-byte Build sector layout. */
extern void overlay_continuation_32b33(void);
#pragma aux overlay_continuation_32b33 parm [] aborts modify exact [];

int overlay_current_sector_is_flat(volatile OverlaySectorFrame);
#pragma aux overlay_current_sector_is_flat modify exact [eax ecx edx];
int overlay_current_sector_is_flat(volatile OverlaySectorFrame frame)
{
    edx(frame.sector_index);
    ecx(from_edx());
    ecx(from_ecx() << 2);
    ecx(from_ecx() + from_edx());
    ecx(from_ecx() << 3);
    eax(field_at(Coordinate, overlay_floor_z, from_ecx()));
    return (Coordinate)from_eax() == field_at(Coordinate, overlay_ceil_z, from_ecx());
}

int overlay_paired_sector_is_flat(void);
#pragma aux overlay_paired_sector_is_flat modify exact [eax edx];
int overlay_paired_sector_is_flat(void)
{
    const volatile WallLink *wall = (const volatile WallLink *)from_ebp();
    edx(wall->next_sector);
    eax(from_edx());
    eax(from_eax() << 2);
    eax(from_eax() + from_edx());
    eax(from_eax() << 3);
    edx(field_at(Coordinate, overlay_floor_z, from_eax()));
    return (Coordinate)from_edx() == field_at(Coordinate, overlay_ceil_z, from_eax());
}

int overlay_flat_portal_flags(void);
#pragma aux overlay_flat_portal_flags modify exact [eax ebx edx];
int overlay_flat_portal_flags(void)
{
    const volatile WallLink *wall = (const volatile WallLink *)from_ebp();
    edx(wall->next_wall);
    edx(from_edx() << 5);
    ebx(wall->flags);
    edx(field_at(short, paired_wall_flags, from_edx()));
    edx(from_edx() | from_ebx());
    return (from_dl() & 0x30) != 0;
}

#pragma code_seg("CG329a1")
void overlay_portal_floor_levels_equal(void);
#pragma aux overlay_portal_floor_levels_equal modify exact [eax edx];
void overlay_portal_floor_levels_equal(void)
{
    edx(field_at(Coordinate, overlay_floor_z, from_ecx()));
    if ((Coordinate)from_edx() == field_at(Coordinate, overlay_floor_z, from_eax()))
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG329d1")
void overlay_portal_floor_tiles_equal(volatile OverlaySectorFrame frame);
#pragma aux overlay_portal_floor_tiles_equal modify exact [eax ebx ecx edx];
void overlay_portal_floor_tiles_equal(volatile OverlaySectorFrame frame)
{
    const volatile WallLink *wall = (const volatile WallLink *)from_ebp();
    edx(wall->next_sector);
    ebx(from_edx());
    ebx(from_ebx() << 2);
    ebx(from_ebx() + from_edx());
    edx(frame.sector_index);
    eax(from_edx());
    eax(from_eax() << 2);
    eax(from_eax() + from_edx());
    ebx(from_ebx() << 3);
    eax(from_eax() << 3);
    cx(field_at(unsigned short, map_floor_tile, from_ebx()));
    if (!(from_cx() == field_at(unsigned short, map_floor_tile, from_eax())))
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG329e3")
void overlay_portal_floor_shades_equal(void)
{
    al(map_floor_shade[from_eax()]);
    if (!(from_al() == map_floor_shade[from_ebx()]))
        overlay_continuation_32b33();
}
#pragma code_seg("_TEXT")
