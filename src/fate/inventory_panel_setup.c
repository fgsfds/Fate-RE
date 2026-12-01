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

int inventory_width_640(volatile InventoryFrame);
#pragma aux inventory_width_640 modify exact [eax edx esi];
int inventory_width_640(volatile InventoryFrame frame)
{
    eax(window_right);
    edx(window_left);
    esi(0);
    eax(from_eax() - from_edx());
    frame.down_arrow = from_esi();
    return from_eax() == 639;
}

Dword inventory_clip_left_640(void);
#pragma aux inventory_clip_left_640 value [ebp] modify exact [];
Dword inventory_clip_left_640(void) { return 120; }

void inventory_clip_640(volatile InventoryFrame);
#pragma aux inventory_clip_640 modify exact [eax ebx edx];
void inventory_clip_640(volatile InventoryFrame frame)
{
    eax(506);
    edx(29);
    ebx(106);
    frame.clip_left = from_ebp();
    frame.clip_right = from_eax();
    frame.clip_top = from_edx();
}

int inventory_width_400(void) { return from_eax() == 399; }

void inventory_clip_400(volatile InventoryFrame);
#pragma aux inventory_clip_400 modify exact [eax ebx ecx edx];
void inventory_clip_400(volatile InventoryFrame frame)
{
    eax(75);
    edx(316);
    ebx(24);
    ecx(88);
    frame.clip_left = from_eax();
    frame.clip_right = from_edx();
    frame.clip_top = from_ebx();
}

int inventory_width_360(void) { return from_eax() == 359; }

Dword inventory_clip_regs_360(void);
#pragma aux inventory_clip_regs_360 value [ebp] modify exact [ebx ecx edx];
Dword inventory_clip_regs_360(void)
{
    edx(68);
    ebx(285);
    ecx(22);
    return 79;
}

void inventory_clip_360(volatile InventoryFrame frame)
{
    frame.clip_left = from_edx();
    frame.clip_right = from_ebx();
    frame.clip_top = from_ecx();
}

Dword inventory_clip_regs_default(void);
#pragma aux inventory_clip_regs_default value [ebp] modify exact [ebx ecx];
Dword inventory_clip_regs_default(void)
{
    ebx(60);
    ecx(253);
    return 12;
}

void inventory_clip_default(volatile InventoryFrame);
#pragma aux inventory_clip_default modify exact [eax];
void inventory_clip_default(volatile InventoryFrame frame)
{
    eax(44);
    frame.clip_left = from_ebx();
    frame.clip_right = from_ecx();
    frame.clip_top = from_ebp();
}

void inventory_panel_clip_bottom(void);
#pragma aux inventory_panel_clip_bottom modify exact [ecx];
void inventory_panel_clip_bottom(void)
{
    ecx(window_bottom);
    push_tile_word(from_ecx());
}

Dword inventory_panel_clip_right(void);
#pragma aux inventory_panel_clip_right value [ebp] modify exact [];
Dword inventory_panel_clip_right(void) { return window_right; }

Dword inventory_draw_panel_tile(void);
#pragma aux inventory_draw_panel_tile value [esi] modify exact [eax ebx ecx edx esi];
Dword inventory_draw_panel_tile(void)
{
    push_tile_word(from_ebp());
    eax(window_top);
    push_tile_word(from_eax());
    edx(window_left);
    push_tile_word(from_edx());
    push_tile_word(18);
    push_tile_word(0);
    push_tile_word(0);
    ebx(65536);
    ecx(0);
    push_tile_word(0x82d);
    eax(61UL << 16);
    edx(4UL << 16);
    return draw_panel_tile();
}

void inventory_reset_rows(volatile InventoryFrame);
#pragma aux inventory_reset_rows modify exact [ebx];
void inventory_reset_rows(volatile InventoryFrame frame)
{
    ebx(0);
    occupied_rows = from_ah();
    frame.row = (short)from_ebx();
}

void inventory_reset_mask_column(volatile InventoryFrame);
#pragma aux inventory_reset_mask_column modify exact [edx];
void inventory_reset_mask_column(volatile InventoryFrame frame)
{
    edx(0);
    frame.column = from_edx();
}

int inventory_mask_cell_empty(volatile InventoryFrame);
#pragma aux inventory_mask_cell_empty modify exact [eax ebx edx];
int inventory_mask_cell_empty(volatile InventoryFrame frame)
{
    ebx(frame.row);
    eax(from_ebx());
    eax(from_eax() << 2);
    edx(from_edx() + from_edx());
    eax(from_eax() - from_ebx());
    return *(const volatile short *)(inventory_grid + from_edx() + 4 * from_eax()) == 0;
}

void inventory_mark_occupied_row(volatile InventoryFrame);
#pragma aux inventory_mark_occupied_row modify exact [eax ebx ecx];
void inventory_mark_occupied_row(volatile InventoryFrame frame)
{
    cl(*(const volatile unsigned char *)&frame.row);
    al(1);
    bl(occupied_rows);
    /* The row counter is in 0..5 on this path. */
    al((Dword)from_al() << from_cl());
    bl(from_bl() | from_al());
    occupied_rows = from_bl();
}

void inventory_next_mask_column(volatile InventoryFrame frame) { ++frame.column; }
void inventory_next_mask_row(volatile InventoryFrame frame) { ++frame.row; }

int inventory_mask_column_remaining(volatile InventoryFrame);
#pragma aux inventory_mask_column_remaining modify exact [edx];
int inventory_mask_column_remaining(volatile InventoryFrame frame)
{
    edx((short)frame.column);
    return (long)from_edx() <= 5;
}

int inventory_mask_row_remaining(volatile InventoryFrame frame)
{
    eax(frame.row);
    return (long)from_eax() <= 5;
}



/* The selected stores borrow the inventory frame's first stack slot. */
void inventory_clip_bottom_640(void)
{
    volatile Dword clip_bottom;
    clip_bottom = from_ebx();
}

void inventory_clip_bottom_400(void)
{
    volatile Dword clip_bottom;
    clip_bottom = from_ecx();
}

void inventory_clip_bottom_360(void)
{
    volatile Dword clip_bottom;
    clip_bottom = from_ebp();
}

void inventory_clip_bottom_default(void)
{
    volatile Dword clip_bottom;
    clip_bottom = from_eax();
}

extern void ah(unsigned char);
#pragma aux ah = parm [ah] modify exact [];
void inventory_clear_panel_return_high_byte(void)
{
    ah(0);
}
