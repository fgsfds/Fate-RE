typedef unsigned long Dword;

typedef struct {
    Dword clip_right, clip_top, clip_left;
    Dword alternate_left, down_arrow, data18, cell_item, cell_x;
    short row, pad26;
    Dword column, data2c, data30, cell_y;
} InventoryFrame;

extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void),
    from_esi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern unsigned char from_al(void), from_ah(void), from_bl(void), from_cl(void);
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];

extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
extern void al(unsigned char), bl(unsigned char), cl(unsigned char);
#pragma aux al = parm [al] modify exact [];
#pragma aux bl = parm [bl] modify exact [];
#pragma aux cl = parm [cl] modify exact [];

extern const volatile Dword window_right, window_left, window_bottom, window_top;
extern const volatile unsigned char inventory_grid[];
extern volatile unsigned char occupied_rows;
extern void push_tile_word(Dword);
#pragma aux push_tile_word = "" parm routine [] modify exact [];

extern Dword draw_panel_tile(void);
#pragma aux draw_panel_tile "rotatesprite_" parm [] value [eax] modify exact [eax ebx ecx edx];


extern const volatile short scroll_step, inventory_cursor_y;
extern volatile short inventory_scroll;
extern volatile unsigned char scroll_row;
extern unsigned char from_dl(void);
#pragma aux from_dl = "" value [dl] modify exact [];
extern unsigned short from_bx(void), from_si(void);
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
extern void dl(unsigned char), bx(unsigned short), dx(unsigned short), si(unsigned short);
#pragma aux dl = parm [dl] modify exact [];
#pragma aux bx = parm [bx] modify exact [];
#pragma aux dx = parm [dx] modify exact [];
#pragma aux si = parm [si] modify exact [];
extern long inventory_absolute(long);
#pragma aux inventory_absolute parm [eax] value [eax] modify exact [eax];

void inventory_scroll_dividend(void);
#pragma aux inventory_scroll_dividend modify exact [eax ebx edx];
void inventory_scroll_dividend(void)
{
    edx(inventory_scroll);
    edx(from_edx() + 92);
    ebx(5);
    eax(from_edx());
    edx((long)from_edx() >> 31);
}

long inventory_divide_scroll(void);
#pragma aux inventory_divide_scroll value [eax] modify exact [eax edx];
long inventory_divide_scroll(void)
{
    return (long)from_eax() / (long)from_ebx();
}

long inventory_scroll_absolute(void);
#pragma aux inventory_scroll_absolute value [edx] modify exact [eax edx];
long inventory_scroll_absolute(void)
{
    eax(from_eax() - 32);
    return inventory_absolute((long)from_eax());
}

void inventory_scroll_row_dividend(void);
#pragma aux inventory_scroll_row_dividend modify exact [ebx edx];
void inventory_scroll_row_dividend(void)
{
    ebx(6);
    edx((long)from_edx() >> 31);
}

int inventory_record_visible_row(void);
#pragma aux inventory_record_visible_row modify exact [edx];
int inventory_record_visible_row(void)
{
    dl(occupied_rows);
    scroll_row = from_al();
    return from_dl() == 0;
}

void inventory_init_rows_below(void);
#pragma aux inventory_init_rows_below modify exact [eax ecx];
void inventory_init_rows_below(void)
{
    cl(from_al());
    eax(1);
}

/* x86 already limits a 32-bit shift count to five bits at placement. */
void inventory_shift_row_bit(void);
#pragma aux inventory_shift_row_bit modify exact [eax ecx];
void inventory_shift_row_bit(void)
{
    eax(from_eax() << (from_ecx() & 31));
}

void inventory_check_rows_below(void);
#pragma aux inventory_check_rows_below modify exact [eax ebx edx];
void inventory_check_rows_below(void)
{
    ebx(0);
    edx(from_eax());
    bl(occupied_rows);
    edx(~from_edx());
    edx(from_edx() & from_ebx());
    al((long)from_edx() > (long)from_eax());
}

void inventory_check_rows_above(void);
#pragma aux inventory_check_rows_above modify exact [ebx ecx edx];
void inventory_check_rows_above(void)
{
    edx(1);
    ebx(0);
    edx(from_edx() << (from_ecx() & 31));
    bl(occupied_rows);
    edx(~from_edx());
    edx(from_edx() & from_ebx());
}

int inventory_save_arrow_flags(volatile InventoryFrame);
#pragma aux inventory_save_arrow_flags modify exact [ecx edx];
int inventory_save_arrow_flags(volatile InventoryFrame frame)
{
    edx(from_edx() << (from_ecx() & 31));
    frame.down_arrow = from_eax();
    return (long)from_edx() <= 1;
}

int inventory_first_visible_row(void)
{
    return from_cl() == 0;
}

void inventory_show_up_arrow(void);
#pragma aux inventory_show_up_arrow modify exact [esi];
void inventory_show_up_arrow(void) { esi(1); }

void inventory_hide_up_arrow(void);
#pragma aux inventory_hide_up_arrow modify exact [esi];
void inventory_hide_up_arrow(void) { esi(0); }

int inventory_has_up_arrow(void) { return from_si() != 0; }

void inventory_up_arrow_clip(void);
#pragma aux inventory_up_arrow_clip modify exact [ebx ecx esi];
void inventory_up_arrow_clip(void)
{
    ebx(window_bottom);
    push_tile_word(from_ebx());
    ecx(window_right);
    push_tile_word(from_ecx());
    esi(window_top);
    push_tile_word(from_esi());
}

Dword inventory_up_arrow_left(void);
#pragma aux inventory_up_arrow_left value [ebp] modify exact [];
Dword inventory_up_arrow_left(void) { return window_left; }

Dword inventory_draw_up_arrow(void);
#pragma aux inventory_draw_up_arrow value [edi] modify exact [eax ebx ecx edx edi];
Dword inventory_draw_up_arrow(void)
{
    push_tile_word(from_ebp());
    push_tile_word(18);
    push_tile_word(0);
    push_tile_word(0);
    edx(4UL << 16);
    eax(152UL << 16);
    push_tile_word(0x17d);
    ebx(65536);
    ecx(0);
    return draw_panel_tile();
}

int inventory_has_down_arrow(volatile InventoryFrame frame)
{
    return (unsigned short)frame.down_arrow != 0;
}

Dword inventory_draw_down_arrow(void);
#pragma aux inventory_draw_down_arrow value [edi] modify exact [eax ebx ecx edx edi];
Dword inventory_draw_down_arrow(void)
{
    eax(window_bottom);
    push_tile_word(from_eax());
    edx(window_right);
    push_tile_word(from_edx());
    ebx(window_top);
    push_tile_word(from_ebx());
    ecx(window_left);
    push_tile_word(from_ecx());
    push_tile_word(18);
    push_tile_word(0);
    push_tile_word(0);
    eax(152UL << 16);
    edx(45UL << 16);
    push_tile_word(0x17e);
    ebx(65536);
    ecx(0);
    return draw_panel_tile();
}

int inventory_pointing_at_down_arrow(void);
#pragma aux inventory_pointing_at_down_arrow modify exact [eax edx];
int inventory_pointing_at_down_arrow(void)
{
    dx(scroll_step);
    eax(inventory_cursor_y);
    edx(from_edx() + from_edx());
    return from_eax() == 91;
}

int inventory_can_scroll_down(void)
{
    eax(inventory_scroll);
    return (long)from_eax() < 68;
}

int inventory_scroll_down(void);
#pragma aux inventory_scroll_down modify exact [eax ebx];
int inventory_scroll_down(void)
{
    bx(inventory_scroll);
    ebx(from_ebx() + from_edx());
    eax((short)from_bx());
    inventory_scroll = from_bx();
    return (long)from_eax() <= 68;
}

void inventory_max_scroll(void) { inventory_scroll = 68; }
int inventory_pointing_at_up_arrow(void) { return from_eax() == 110; }

long inventory_current_scroll(void) { return inventory_scroll; }

void inventory_scroll_up(void);
#pragma aux inventory_scroll_up modify exact [eax esi];
void inventory_scroll_up(void)
{
    si(inventory_scroll);
    esi(from_esi() - from_edx());
    eax((short)from_si());
    inventory_scroll = from_si();
}

int inventory_scroll_up_within_bounds(void) { return (long)from_eax() >= -92; }

void inventory_min_scroll(void) { inventory_scroll = -92; }
