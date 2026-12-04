/* Initialize room clipping and select visible wall bunches. */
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

extern const volatile short numsectors, scan_column_width;
extern const volatile Dword xdimen, windowx1, globalposx, globalposy, vidoption;
extern volatile Dword room_check_needed, spritesortcnt;
extern volatile short room_view_sector, room_columns_left, room_scan_count, room_bunch_count;
extern volatile short room_mask_count, room_wall_cursor;
extern volatile unsigned char room_sectors_seen[], room_bunch_checked[], show_2d_walls[];
extern const volatile unsigned char pow2char[], room_automap_active;
extern const volatile short startumost[], startdmost[], room_scan_wall[], room_scan_next[];
extern volatile short room_upper_clip[], room_lower_clip[], bunchfirst[], bunchlast[];
extern const volatile short windowy1;
extern short ax(short), bx(short), cx(short), dx(short), di(short), si(short);
extern short from_ax(void), from_si(void), from_dx(void), from_bx(void), from_cx(void);
extern unsigned char ah(unsigned char), dl(unsigned char), from_ah(void), from_dl(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux di = "" parm [di] value [di] modify exact [];
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];

extern int outp(unsigned port, int value);
#pragma intrinsic(outp);
extern void updatesector(Dword, Dword, volatile short *);
extern void scansector(Dword), drawalls(Dword);
extern int bunchfront(Dword, Dword);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];
#pragma aux scansector parm [eax] modify exact [eax ebx ecx edx esi edi];
#pragma aux drawalls parm [eax] modify exact [eax ebx edx esi edi];
#pragma aux bunchfront parm [eax] [edx] value [eax] modify exact [eax edx];

int rooms_use_vga_planes(void)
{
    return (Coord)vidoption > 0;
}
void rooms_select_vga_map_mask(void)
{
    eax(2);
    edx(0x3c4);
    outp(from_edx(), from_eax());
}
void rooms_prepare_sector_bitmap(void)
{
    ecx(numsectors);
    edi((Dword)room_sectors_seen);
    ecx(from_ecx() + 31);
    eax(0);
    ecx((Coord)from_ecx() >> 5);
    edx((Dword)startumost);
}
void rooms_prepare_clip_columns(void)
{
    esi(windowx1);
    ebx(xdimen);
    di(windowy1);
    esi(from_esi() + from_esi());
    ebx(from_ebx() - 1);
    edx(from_edx() + from_esi());
    esi(from_esi() + (Dword)startdmost);
}
void rooms_copy_clip_column(void)
{
    eax(from_ebx());
    cx(((const volatile short *)from_edx())[from_eax()]);
    ecx(from_ecx() - from_edi());
    room_upper_clip[from_ebx()] = from_cx();
    cx(((const volatile short *)from_esi())[from_eax()]);
    ecx(from_ecx() - from_edi());
    room_lower_clip[from_ebx()] = from_cx();
    ebx(from_ebx() - 1);
}
int rooms_finish_clip_column_zero(void)
{
    ax(*(const volatile short *)from_edx());
    eax(from_eax() - from_edi());
    room_upper_clip[0] = from_ax();
    ax(*(const volatile short *)from_esi());
    eax(from_eax() - from_edi());
    ebx(room_check_needed);
    room_lower_clip[0] = from_ax();
    return (Coord)from_ebx() >= 0;
}

void rooms_initialize_sector_scan(void)
{
    ebx((Dword)&room_view_sector);
    ax(scan_column_width);
    edx(globalposy);
    ecx(0);
    room_columns_left = from_ax();
    room_scan_count = from_cx();
    room_bunch_count = from_cx();
    room_wall_cursor = from_cx();
}
void rooms_scan_from_camera(void)
{
    ecx(0);
    eax(0);
    room_check_needed = from_ecx();
    room_mask_count = from_ax();
    eax(globalposx);
    spritesortcnt = from_ecx();
    updatesector(from_eax(), from_edx(), (volatile short *)from_ebx());
    scansector(room_view_sector);
}
int rooms_have_bunches(void)
{
    dx(room_bunch_count);
    return from_dx() > 0;
}
int rooms_have_visible_columns(void)
{
    return room_columns_left > 0;
}
void rooms_prepare_bunch_bitmap(void)
{
    ecx(from_dx());
    edi((Dword)room_bunch_checked);
    ecx(from_ecx() + 3);
    eax(0);
    ecx((Coord)from_ecx() >> 2);
    ebx(1);
}
void rooms_mark_initial_bunch(void)
{
    ah(1);
    ecx(0);
    room_bunch_checked[0] = from_ah();
}
int rooms_compare_bunches(void)
{
    edx(from_ecx());
    eax(from_ebx());
    return bunchfront(from_eax(), from_edx());
}
void rooms_mark_compared_bunch(void)
{
    dl(1);
    room_bunch_checked[from_ebx()] = from_dl();
}
void rooms_choose_front_bunch(void)
{
    room_bunch_checked[from_ecx()] = from_dl();
    ecx(from_ebx());
}
void rooms_increment_bunch(void)
{
    ebx(from_ebx() + 1);
}
int rooms_have_more_bunches_to_compare(void)
{
    eax(room_bunch_count);
    return (Coord)from_ebx() < (Coord)from_eax();
}
void rooms_restart_bunch_search(void)
{
    ebx(0);
}
int rooms_bunch_was_compared(void)
{
    return room_bunch_checked[from_ebx()] != 0;
}
void rooms_draw_front_bunch(void)
{
    eax(from_ecx());
    drawalls(from_eax());
}
int rooms_show_automap_walls(void)
{
    return room_automap_active != 0;
}
void rooms_first_wall_in_bunch(void)
{
    eax(bunchfirst[from_ecx()]);
}
int rooms_automap_next_wall(void)
{
    ebx(from_eax() + from_eax());
    si(*(const volatile short *)((const volatile unsigned char *)room_scan_wall + from_ebx()));
    esi(from_esi() & 7);
    eax(*(const volatile short *)((const volatile unsigned char *)room_scan_wall + from_ebx()));
    esi(from_si());
    eax((Coord)from_eax() >> 3);
    dl(pow2char[from_esi()]);
    show_2d_walls[from_eax()] |= from_dl();
    eax(*(const volatile short *)((const volatile unsigned char *)room_scan_next + from_ebx()));
    return (Coord)from_eax() >= 0;
}
void rooms_remove_drawn_bunch(void)
{
    si(room_bunch_count);
    esi(from_esi() - 1);
    eax(from_si());
    room_bunch_count = from_si();
    bx(bunchfirst[from_eax()]);
    ax(bunchlast[from_eax()]);
    bunchfirst[from_ecx()] = from_bx();
    bunchlast[from_ecx()] = from_ax();
}
