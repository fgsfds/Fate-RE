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



extern unsigned short from_dx(void);
#pragma aux from_dx = "" value [dx] modify exact [];
extern const volatile short inventory_scroll;

/* The selected load reads the bottom clip word already in the grid frame. */
void inventory_cell_bottom_clip(void);
#pragma aux inventory_cell_bottom_clip modify exact [ebx];
void inventory_cell_bottom_clip(void)
{
    volatile Dword bottom = from_edx();
    ebx(bottom);
}

void inventory_save_right_push_bottom(volatile InventoryFrame);
#pragma aux inventory_save_right_push_bottom modify exact [ecx];
void inventory_save_right_push_bottom(volatile InventoryFrame frame)
{
    ecx(frame.clip_right);
    push_tile_word(from_ebx());
}

typedef struct {
    Dword clip_bottom;
    InventoryFrame frame;
} GridAfterOnePush;

Dword inventory_read_cell_top_left(volatile GridAfterOnePush);
#pragma aux inventory_read_cell_top_left value [ebp] modify exact [esi];
Dword inventory_read_cell_top_left(volatile GridAfterOnePush stack)
{
    esi(stack.frame.clip_top);
    return stack.frame.clip_left;
}

#pragma code_seg("IVBGCLIP")
void inventory_push_background_clips(void);
#pragma aux inventory_push_background_clips modify exact [eax edx];
void inventory_push_background_clips(void)
{
    push_tile_word(from_ecx());
    eax((short)from_dx());
    push_tile_word(from_esi());
    edx(inventory_scroll);
    push_tile_word(from_ebp());
}

#pragma code_seg("_TEXT")
void inventory_push_background_flags(void);
#pragma aux inventory_push_background_flags modify exact [ebx ecx];
void inventory_push_background_flags(void)
{
    ebx(65536);
    ecx(0);
    push_tile_word(2);
}

/* A private context's return slot stands in for the first outgoing word. */
typedef struct {
    Dword outgoing[4], clip_bottom;
    InventoryFrame frame;
} GridAfterFivePushes;

void inventory_push_cell_background_palette(volatile GridAfterFivePushes);
#pragma aux inventory_push_cell_background_palette modify exact [esi];
void inventory_push_cell_background_palette(volatile GridAfterFivePushes stack)
{
    esi((short)stack.frame.cell_x);
    push_tile_word(0);
}

typedef struct {
    Dword outgoing[5], clip_bottom;
    InventoryFrame frame;
} GridAfterSixPushes;

Dword inventory_read_cell_y(volatile GridAfterSixPushes);
#pragma aux inventory_read_cell_y value [ebp] modify exact [];
Dword inventory_read_cell_y(volatile GridAfterSixPushes stack)
{
    return (long)(short)stack.frame.cell_y;
}

Dword inventory_draw_cell_background(void);
#pragma aux inventory_draw_cell_background value [edi] modify exact [eax ebx ecx edx esi edi];
Dword inventory_draw_cell_background(void)
{
    push_tile_word(0);
    esi(from_esi() << 16);
    edx(from_edx() + from_ebp());
    push_tile_word(from_eax());
    edx(from_edx() << 16);
    eax(from_esi());
    return draw_panel_tile();
}

Dword inventory_read_item_bottom(void);
#pragma aux inventory_read_item_bottom value [eax] modify exact [];
Dword inventory_read_item_bottom(void)
{
    volatile Dword bottom = from_edx();
    return bottom;
}

void inventory_push_item_bottom(void)
{
    push_tile_word(from_eax());
}

void inventory_push_item_right(volatile GridAfterOnePush);
#pragma aux inventory_push_item_right modify exact [edx];
void inventory_push_item_right(volatile GridAfterOnePush stack)
{
    edx(stack.frame.clip_right);
    push_tile_word(from_edx());
}

typedef struct {
    Dword outgoing, clip_bottom;
    InventoryFrame frame;
} GridAfterTwoPushes;

void inventory_push_item_top(volatile GridAfterTwoPushes);
#pragma aux inventory_push_item_top modify exact [ebx];
void inventory_push_item_top(volatile GridAfterTwoPushes stack)
{
    ebx(stack.frame.clip_top);
    push_tile_word(from_ebx());
}

typedef struct {
    Dword outgoing[2], clip_bottom;
    InventoryFrame frame;
} GridAfterThreePushes;

void inventory_push_item_left(volatile GridAfterThreePushes);
#pragma aux inventory_push_item_left modify exact [ecx];
void inventory_push_item_left(volatile GridAfterThreePushes stack)
{
    ecx(stack.frame.clip_left);
    push_tile_word(from_ecx());
}

typedef struct {
    Dword outgoing[3], clip_bottom;
    InventoryFrame frame;
} GridAfterFourPushes;

Dword inventory_draw_cell_item(volatile GridAfterFourPushes);
#pragma aux inventory_draw_cell_item value [edi] modify exact [eax ebx ecx edx edi];
Dword inventory_draw_cell_item(volatile GridAfterFourPushes stack)
{
    eax((short)stack.frame.cell_item);
    push_tile_word(2);
    edx(inventory_scroll);
    push_tile_word(0);
    ebx(32767);
    edx(from_edx() + from_ebp());
    push_tile_word(0);
    edx(from_edx() << 16);
    push_tile_word(from_eax());
    ecx(0);
    eax(from_esi());
    return draw_panel_tile();
}

extern void forget_ecx(void);
#pragma aux forget_ecx = "" modify exact [ecx];

extern Dword from_edi(void);
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned short from_si(void);
#pragma aux from_si = "" value [si] modify exact [];
extern void edi(Dword);
#pragma aux edi = parm [edi] modify exact [];
extern const volatile short inventory_cursor_x, inventory_cursor_y;
extern void inventory_cursor_draw(void);
#pragma aux inventory_cursor_draw parm [] aborts modify exact [];

/* The placed loads borrow the clipping words from the calling grid frame. */
void inventory_held_push_bottom(void);
#pragma aux inventory_held_push_bottom modify exact [edi];
void inventory_held_push_bottom(void)
{
    volatile Dword bottom = from_edx();
    edi(bottom);
    push_tile_word(from_edi());
}

Dword inventory_held_read_right(volatile GridAfterOnePush);
#pragma aux inventory_held_read_right value [ebp] modify exact [];
Dword inventory_held_read_right(volatile GridAfterOnePush stack)
{
    return stack.frame.clip_right;
}

void inventory_push_clip_ebp(void) { push_tile_word(from_ebp()); }

void inventory_held_push_top(volatile GridAfterTwoPushes);
#pragma aux inventory_held_push_top modify exact [eax];
void inventory_held_push_top(volatile GridAfterTwoPushes stack)
{
    eax(stack.frame.clip_top);
    push_tile_word(from_eax());
}

void inventory_held_push_left(volatile GridAfterThreePushes);
#pragma aux inventory_held_push_left modify exact [edx];
void inventory_held_push_left(volatile GridAfterThreePushes stack)
{
    edx(stack.frame.clip_left);
    push_tile_word(from_edx());
}

void inventory_draw_held_tile(void);
#pragma aux inventory_draw_held_tile modify exact [eax ebx ecx edx];
void inventory_draw_held_tile(void)
{
    push_tile_word(2);
    ebx(32767);
    ecx(0);
    forget_ecx();
    push_tile_word(0);
    eax((short)from_si());
    push_tile_word(0);
    edx(inventory_cursor_y);
    push_tile_word(from_eax());
    eax(inventory_cursor_x);
    edx(from_edx() << 16);
    eax(from_eax() << 16);
    draw_panel_tile();
    inventory_cursor_draw();
}

void inventory_cursor_push_bottom(void);
#pragma aux inventory_cursor_push_bottom modify exact [esi];
void inventory_cursor_push_bottom(void)
{
    volatile Dword bottom = from_edx();
    esi(bottom);
    push_tile_word(from_esi());
}

void inventory_cursor_push_right(volatile GridAfterOnePush);
#pragma aux inventory_cursor_push_right modify exact [edi];
void inventory_cursor_push_right(volatile GridAfterOnePush stack)
{
    edi(stack.frame.clip_right);
    push_tile_word(from_edi());
}

Dword inventory_cursor_read_top(volatile GridAfterTwoPushes);
#pragma aux inventory_cursor_read_top value [ebp] modify exact [];
Dword inventory_cursor_read_top(volatile GridAfterTwoPushes stack)
{
    return stack.frame.clip_top;
}

void inventory_cursor_push_left(volatile GridAfterThreePushes);
#pragma aux inventory_cursor_push_left modify exact [eax];
void inventory_cursor_push_left(volatile GridAfterThreePushes stack)
{
    eax(stack.frame.clip_left);
    push_tile_word(from_eax());
}

#pragma code_seg("IVCURSOR")
Dword inventory_draw_cursor_tile(void);
#pragma aux inventory_draw_cursor_tile value [edi] modify exact [eax ebx ecx edx edi];
Dword inventory_draw_cursor_tile(void)
{
    ebx(32767);
    push_tile_word(2);
    edx(inventory_cursor_y);
    ecx(0);
    forget_ecx();
    push_tile_word(0);
    edx(from_edx() << 16);
    push_tile_word(0);
    eax(inventory_cursor_x);
    push_tile_word(0x174);
    eax(from_eax() << 16);
    return draw_panel_tile();
}
