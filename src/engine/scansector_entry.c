/* Set up sector scans and collect visible sprites. */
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
    Dword sector;
    Dword padding[6];
    Dword wall_pointer, scan_begin, bunch_begin, wall_end, wall_begin, scan_cursor, sprite_or_wall;
} ScanFrame;

typedef struct {
    Dword x, y, z;
    short flags, tile;
    unsigned char between_tile_and_repeats[4];
    unsigned char xrepeat, yrepeat;
} ScanSprite;

extern const volatile unsigned char scan_allow_hidden, room_automap_active, pow2char[];
extern volatile unsigned char scan_drawn_sectors[], room_sectors_seen[];
extern volatile short scan_sector_stack[], scan_sector_depth;
extern const volatile short scan_sprite_head[], nextspritsect[], room_bunch_count, room_scan_count;
extern const volatile unsigned char sprites[], sector[], sector_wallnum[], wall[];
extern volatile unsigned char scan_visible_sprites[], scan_visible_owner[];
extern volatile Dword spritesortcnt;
extern const volatile Dword globalposx, globalposy, view_ray_x, view_ray_y;
extern short ax(short), bx(short), cx(short), dx(short), di(short), from_ax(void), from_cx(void), from_dx(void), from_si(void), from_bx(void);
extern unsigned char ah(unsigned char), dh(unsigned char), dl(unsigned char), cl(unsigned char);
extern unsigned char from_ah(void), from_al(void), from_dl(void), from_cl(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux di = "" parm [di] value [di] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];

int scan_sector_is_valid(void) { return from_ax() >= 0; }
int scan_update_automap(void) { return room_automap_active != 0; }

void scan_mark_automap_sector(void)
{
    volatile ScanFrame frame;
    edx(frame.sector);
    dh(0);
    dl(from_dl() & 7);
    eax((short)frame.sector);
    edx(from_dx());
    eax((Coord)from_eax() >> 3);
    dl(pow2char[from_edx()]);
    scan_drawn_sectors[from_eax()] |= from_dl();
}

void scan_start_sector_stack(void)
{
    volatile ScanFrame frame;
    eax(frame.sector);
    ebx(1);
    scan_sector_stack[0] = from_ax();
    scan_sector_depth = from_bx();
}

void scan_pop_sector(void)
{
    volatile ScanFrame frame;
    cx(scan_sector_depth);
    ecx(from_ecx() - 1);
    eax(from_cx());
    ax(scan_sector_stack[from_eax()]);
    frame.sector = from_eax();
    eax(from_ax());
    ax(scan_sprite_head[from_eax()]);
    scan_sector_depth = from_cx();
}

int scan_sprite_has_hidden_flag(void)
{
    eax(from_si());
    eax(from_eax() * 44);
    esi((Dword)sprites);
    esi(from_esi() + from_eax());
    eax(((const volatile ScanSprite *)from_esi())->flags);
    return (from_ah() & 128) != 0;
}

int scan_display_hidden_sprites(void) { return scan_allow_hidden != 0; }
int scan_sprite_has_xrepeat(void) { return ((const volatile ScanSprite *)from_esi())->xrepeat != 0; }
int scan_sprite_has_yrepeat(void) { return ((const volatile ScanSprite *)from_esi())->yrepeat != 0; }
int scan_sprite_list_has_space(void) { return (Coord)spritesortcnt < 1024; }

int scan_sprite_is_aligned(void)
{
    const volatile ScanSprite *sprite = (const volatile ScanSprite *)from_esi();
    ebx(globalposx);
    eax(sprite->x);
    eax(from_eax() - from_ebx());
    ebx(from_eax());
    ax(sprite->flags);
    ah(0);
    ecx(globalposy);
    al(from_al() & 0x30);
    edx(sprite->y);
    eax(from_ax());
    edx(from_edx() - from_ecx());
    return from_eax() != 0;
}

int scan_sprite_is_in_front(void)
{
    ebx(from_ebx() * view_ray_x);
    edx(from_edx() * view_ray_y);
    edx(from_edx() + from_ebx());
    return (Coord)from_edx() > 0;
}

int scan_sprite_prepare_copy(void)
{
    edi(spritesortcnt * 44);
    ecx(44);
    edi(from_edi() + (Dword)scan_visible_sprites);
    return (from_ecx() & 1) != 0;
}

void scan_sprite_commit_copy(void)
{
    volatile ScanFrame frame;
    eax(spritesortcnt);
    edx(from_eax() * 44);
    ebx(frame.sprite_or_wall);
    eax(from_eax() + 1);
    *(volatile short *)(scan_visible_owner + from_edx()) = from_bx();
    spritesortcnt = from_eax();
}

void scan_next_sprite_in_sector(void)
{
    volatile ScanFrame frame;
    eax((short)frame.sprite_or_wall);
    ax(nextspritsect[from_eax()]);
}

int scan_sector_has_next_sprite(void)
{
    volatile ScanFrame frame;
    frame.sprite_or_wall = from_eax();
    esi(frame.sprite_or_wall);
    return from_si() >= 0;
}

void scan_mark_sector_seen(void)
{
    volatile ScanFrame frame;
    edx(frame.sector);
    ebx((short)frame.sector);
    dh(0);
    eax(from_ebx());
    dl(from_dl() & 7);
    eax((Coord)from_eax() >> 3);
    edx(from_dx());
    cl(room_sectors_seen[from_eax()]);
    dl(pow2char[from_edx()]);
    cl(from_cl() | from_dl());
    room_sectors_seen[from_eax()] = from_cl();
}

void scan_setup_sector_wall_bounds(void)
{
    volatile ScanFrame frame;
    ax(room_bunch_count);
    frame.bunch_begin = from_eax();
    ax(room_scan_count);
    frame.scan_begin = from_eax();
    eax(from_ebx());
    eax(from_eax() << 2);
    eax(from_eax() + from_ebx());
    dx(*(const volatile short *)(sector + from_eax() * 8));
    di(*(const volatile short *)(sector_wallnum + from_eax() * 8));
    eax(frame.scan_begin);
    frame.wall_begin = from_edx();
    frame.scan_cursor = from_eax();
    edx(from_edx() + from_edi());
    eax(frame.wall_begin);
    frame.wall_end = from_edx();
    frame.sprite_or_wall = from_eax();
    eax(from_ax());
    edx((Dword)wall);
    eax(from_eax() << 5);
    edx(from_edx() + from_eax());
    frame.wall_pointer = from_edx();
}
