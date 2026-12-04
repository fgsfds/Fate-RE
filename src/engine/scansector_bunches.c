/* Collect and chain visible wall scans into bunches. */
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
    Dword sector, camera_x, portal_length, next_x, next_y, end_x, start_x, wall_pointer;
    Dword scan_begin, bunch_begin, wall_end, wall_begin, scan_cursor, sprite_or_wall;
} ScanBunchFrame;

extern volatile short room_scan_count, room_bunch_count, room_scan_wall[], room_scan_next[], bunchfirst[], bunchlast[];
extern volatile short scan_record_sector[], scan_previous_next[];
extern const volatile short scan_sector_depth;
extern const volatile unsigned char wall_point2[];
extern volatile Dword scan_x1[], scan_x2[], scan_y1[], scan_y2[];
extern const volatile Dword scan_left_column[], scan_right_column[];
extern short ax(short), bx(short), cx(short), dx(short), si(short);
extern short from_ax(void), from_cx(void), from_dx(void), from_di(void), from_si(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];

void scan_record_clipped_wall(void)
{
    volatile ScanBunchFrame frame;
    edx(frame.sector);
    scan_record_sector[from_esi()] = from_dx();
    edx(frame.sprite_or_wall);
    room_scan_wall[from_esi()] = from_dx();
    edx(frame.camera_x);
    *(volatile Dword *)((volatile unsigned char *)scan_x1 + from_eax()) = from_edx();
    edx(frame.next_x);
    *(volatile Dword *)((volatile unsigned char *)scan_x2 + from_eax()) = from_edx();
    edx(frame.next_y);
    *(volatile Dword *)((volatile unsigned char *)scan_y1 + from_eax()) = from_ebp();
    *(volatile Dword *)((volatile unsigned char *)scan_y2 + from_eax()) = from_edx();
    ax(room_scan_count);
    eax(from_eax() + 1);
    room_scan_count = from_ax();
    room_scan_next[from_esi()] = from_ax();
}

int scan_wall_closes_run(void)
{
    volatile ScanBunchFrame frame;
    eax((short)frame.sprite_or_wall);
    eax(from_eax() << 5);
    edi(frame.sprite_or_wall);
    return from_di() > *(const volatile short *)(wall_point2 + from_eax());
}

int scan_run_has_a_wall(void)
{
    volatile ScanBunchFrame frame;
    eax(frame.scan_cursor);
    dx(room_scan_count);
    return from_ax() < from_dx();
}

void scan_close_linked_run(void)
{
    volatile ScanBunchFrame frame;
    eax(from_dx());
    edx(frame.scan_cursor);
    scan_previous_next[from_eax()] = from_dx();
    ax(room_scan_count);
    frame.scan_cursor = from_eax();
}

void scan_increment_wall_index(void)
{
    volatile ScanBunchFrame frame;
    ebx(frame.sprite_or_wall);
}

#pragma aux scan_current_wall_pointer value [ebp];
Dword scan_current_wall_pointer(void)
{
    volatile ScanBunchFrame frame;
    return frame.wall_pointer;
}

void scan_increment_wall(void)
{
    ebx(from_ebx() + 1);
}

#pragma aux scan_advance_wall_pointer value [ebp];
Dword scan_advance_wall_pointer(void)
{
    return from_ebp() + 32;
}

void scan_store_next_wall(void)
{
    volatile ScanBunchFrame frame;
    frame.sprite_or_wall = from_ebx();
    frame.wall_pointer = from_ebp();
}

int scan_sector_has_more_walls(void)
{
    volatile ScanBunchFrame frame;
    eax(frame.sprite_or_wall);
    return from_ax() < (short)frame.wall_end;
}

void scan_initialize_bunch_pass(void)
{
    volatile ScanBunchFrame frame;
    eax(frame.scan_begin);
    edi(-1UL);
    frame.sprite_or_wall = from_eax();
}

int scan_adjacent_walls_stay_linked(void)
{
    edx(from_ax());
    ebx(room_scan_wall[from_edx()]);
    ecx(room_scan_next[from_edx()]);
    ebx(from_ebx() << 5);
    si(room_scan_wall[from_ecx()]);
    return from_si() == *(const volatile short *)(wall_point2 + from_ebx());
}

int scan_adjacent_wall_columns_are_ordered(void)
{
    edx(scan_right_column[from_edx()]);
    return (Coord)from_edx() < (Coord)scan_left_column[from_ecx()];
}

void scan_split_bunch(void)
{
    volatile ScanBunchFrame frame;
    dx(room_bunch_count);
    eax((short)frame.sprite_or_wall);
    ebx(from_dx());
    cx(room_scan_next[from_eax()]);
    edx(from_edx() + 1);
    bunchfirst[from_ebx()] = from_cx();
    room_scan_next[from_eax()] = from_di();
    room_bunch_count = from_dx();
}

void scan_increment_bunch_cursor(void)
{
    volatile ScanBunchFrame frame;
    ++frame.sprite_or_wall;
}

int scan_has_more_scans_for_bunching(void)
{
    volatile ScanBunchFrame frame;
    eax(frame.sprite_or_wall);
    return from_ax() < room_scan_count;
}

void scan_initialize_bunch_tail_pass(void)
{
    volatile ScanBunchFrame frame;
    eax(frame.bunch_begin);
    frame.sprite_or_wall = from_eax();
}

void scan_read_bunch_head(void)
{
    edx(from_ax());
    dx(bunchfirst[from_edx()]);
}

int scan_bunch_has_more_walls(void)
{
    eax(from_dx());
    eax(from_eax() + from_eax());
    cx(*(const volatile short *)((const volatile unsigned char *)room_scan_next + from_eax()));
    return from_cx() >= 0;
}

void scan_follow_bunch_link(void) { edx(from_ecx()); }

void scan_record_bunch_tail(void)
{
    volatile ScanBunchFrame frame;
    esi(frame.sprite_or_wall);
    eax((short)frame.sprite_or_wall);
    esi(from_esi() + 1);
    bunchlast[from_eax()] = from_dx();
    frame.sprite_or_wall = from_esi();
}

int scan_has_more_bunch_tails(void)
{
    volatile ScanBunchFrame frame;
    eax(frame.sprite_or_wall);
    return from_ax() < room_bunch_count;
}
int scan_stack_has_sectors(void) { return scan_sector_depth > 0; }
