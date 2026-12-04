typedef unsigned long Dword;

typedef struct {
    Dword clip_right, clip_top, clip_left;
    Dword group, down_arrow, highlighted_row, cell_item, cell_x;
    union { short low; Dword word; } cursor_row;
    Dword column, group_slot, highlighted_column, cell_y;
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
extern Dword from_edi(void);
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned short from_dx(void), from_di(void), from_si(void), from_cx(void);
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
extern void edi(Dword), ax(unsigned short), dx(unsigned short), si(unsigned short), di(unsigned short);
#pragma aux edi = parm [edi] modify exact [];
#pragma aux ax = parm [ax] modify exact [];
#pragma aux dx = parm [dx] modify exact [];
#pragma aux si = parm [si] modify exact [];
#pragma aux di = parm [di] modify exact [];

extern const volatile short inventory_scroll, inventory_cursor_x, inventory_cursor_y, held_item;
extern const volatile unsigned char item_groups[];
extern long inventory_absolute(long);
#pragma aux inventory_absolute parm [eax] value [eax] modify exact [eax];

extern void inventory_loop_row_check(void), inventory_loop_column_check(void);
#pragma aux inventory_loop_row_check parm [] aborts modify exact [];
#pragma aux inventory_loop_column_check parm [] aborts modify exact [];
extern void inventory_ordinary_cell(void), inventory_choose_highlight(void);
#pragma aux inventory_ordinary_cell parm [] aborts modify exact [];
#pragma aux inventory_choose_highlight parm [] aborts modify exact [];

void inventory_begin_grid(volatile InventoryFrame);
#pragma aux inventory_begin_grid modify exact [eax esi];
void inventory_begin_grid(volatile InventoryFrame frame)
{
    esi(31);
    eax(0);
    frame.cell_y = from_esi();
    frame.cursor_row.low = (short)from_eax();
    inventory_loop_row_check();
}

void inventory_begin_grid_row(volatile InventoryFrame);
#pragma aux inventory_begin_grid_row modify exact [ebx edx];
void inventory_begin_grid_row(volatile InventoryFrame frame)
{
    edx(84);
    ebx(0);
    frame.cell_x = from_edx();
    frame.column = from_ebx();
    inventory_loop_column_check();
}

void inventory_read_grid_item(volatile InventoryFrame);
#pragma aux inventory_read_grid_item modify exact [eax edx];
void inventory_read_grid_item(volatile InventoryFrame frame)
{
    edx(frame.cursor_row.low);
    eax(from_edx());
    eax(from_eax() << 2);
    eax(from_eax() - from_edx());
    edx(from_eax());
    edx(from_edx() << 2);
    eax(from_ebx());
}

unsigned short inventory_grid_item_word(void);
#pragma aux inventory_grid_item_word value [ax] modify exact [];
unsigned short inventory_grid_item_word(void)
{
    return *(const volatile unsigned short *)(inventory_grid + from_edx() + 2 * from_eax());
}

void inventory_save_grid_item(volatile InventoryFrame);
#pragma aux inventory_save_grid_item modify exact [edx];
void inventory_save_grid_item(volatile InventoryFrame frame)
{
    edx(inventory_scroll);
    frame.cell_item = from_eax();
}

#pragma code_seg("IVCURY")
void inventory_cursor_within_y(volatile InventoryFrame);
#pragma aux inventory_cursor_within_y modify exact [eax edx];
void inventory_cursor_within_y(volatile InventoryFrame frame)
{
    eax((short)frame.cell_y);
    eax(from_eax() + from_edx());
    edx(inventory_cursor_y);
    edx(from_edx() - from_eax());
    eax(from_edx());
    if (inventory_absolute((long)from_eax()) >= 17)
        inventory_ordinary_cell();
}

#pragma code_seg("IVCURX")
void inventory_cursor_within_x(volatile InventoryFrame);
#pragma aux inventory_cursor_within_x modify exact [eax edx];
void inventory_cursor_within_x(volatile InventoryFrame frame)
{
    edx((short)frame.cell_x);
    eax(inventory_cursor_x);
    eax(from_eax() - from_edx());
    if (inventory_absolute((long)from_eax()) >= 16)
        inventory_ordinary_cell();
}

#pragma code_seg("IVHELD")
void inventory_remember_highlighted_cell(volatile InventoryFrame);
#pragma aux inventory_remember_highlighted_cell modify exact [eax esi edi];
void inventory_remember_highlighted_cell(volatile InventoryFrame frame)
{
    eax(frame.cursor_row.word);
    si(held_item);
    frame.highlighted_row = from_eax();
    eax(frame.column);
    edi(0);
    frame.highlighted_column = from_eax();
    if (from_si() == 0)
        inventory_choose_highlight();
}

#pragma code_seg("IVEMPTY")
void inventory_skip_empty_highlight(volatile InventoryFrame frame)
{
    if ((unsigned short)frame.cell_item == 0)
        inventory_choose_highlight();
}

#pragma code_seg("_TEXT")
extern void inventory_highlight_group_check(void);
#pragma aux inventory_highlight_group_check parm [] aborts modify exact [];
void inventory_begin_replacement_search(volatile InventoryFrame frame)
{
    frame.group = from_edi();
    inventory_highlight_group_check();
}

void inventory_initialize_group_slot(volatile InventoryFrame frame) { frame.group_slot = 1; }

int inventory_group_contains_held(volatile InventoryFrame);
#pragma aux inventory_group_contains_held modify exact [ebx edx];
int inventory_group_contains_held(volatile InventoryFrame frame)
{
    ebx((short)frame.group);
    ebx(from_ebx() << 4);
    dx(held_item);
    return from_dx() == *(const volatile unsigned short *)(item_groups + from_ebx() + 2 * from_eax());
}

void inventory_first_replacement_candidate(void);
#pragma aux inventory_first_replacement_candidate modify exact [edx];
void inventory_first_replacement_candidate(void) { edx(1); }

int inventory_group_has_cell_item(volatile InventoryFrame);
#pragma aux inventory_group_has_cell_item modify exact [ebx ecx esi];
int inventory_group_has_cell_item(volatile InventoryFrame frame)
{
    esi((short)frame.group);
    ebx(from_eax());
    esi(from_esi() << 4);
    ecx(frame.cell_item);
    return from_cx() == *(const volatile unsigned short *)(item_groups + from_esi() + 2 * from_ebx());
}

int inventory_group_slots_compatible(volatile InventoryFrame);
#pragma aux inventory_group_slots_compatible modify exact [eax ebx ecx];
int inventory_group_slots_compatible(volatile InventoryFrame frame)
{
    ebx((short)frame.group_slot);
    ecx(from_ebx());
    ecx(from_eax() | from_ecx());
    eax(from_eax() ^ from_ebx());
    return from_ecx() == from_eax();
}

int inventory_lookup_replacement(void);
#pragma aux inventory_lookup_replacement modify exact [edi];
int inventory_lookup_replacement(void)
{
    di(*(const volatile unsigned short *)(item_groups + from_esi() + 2 * from_eax()));
    return from_di() != 0;
}

void inventory_advance_candidate(void);
#pragma aux inventory_advance_candidate modify exact [edx];
void inventory_advance_candidate(void) { edx(from_edx()+1); }
int inventory_candidate_within_group(void)
{
    eax((short)from_dx());
    return (long)from_eax() <= 7;
}

void inventory_advance_group_slot(volatile InventoryFrame frame) { ++frame.group_slot; }
int inventory_group_slot_remaining(volatile InventoryFrame frame)
{
    eax((short)frame.group_slot);
    return (long)from_eax() <= 7;
}

void inventory_advance_item_group(volatile InventoryFrame frame) { ++frame.group; }
extern void inventory_start_highlight_group(void);
#pragma aux inventory_start_highlight_group parm [] aborts modify exact [];
#pragma code_seg("IVGROUP")
void inventory_highlight_group_remaining(volatile InventoryFrame frame)
{
    eax((short)frame.group);
    if ((long)from_eax() <= 5)
        inventory_start_highlight_group();
}

#pragma code_seg("_TEXT")
int inventory_has_replacement(void) { return from_di() != 0; }

void inventory_use_replacement_tile(void);
#pragma aux inventory_use_replacement_tile modify exact [edx];
void inventory_use_replacement_tile(void) { edx(0x186); }

void inventory_use_highlight_tile(void);
#pragma aux inventory_use_highlight_tile modify exact [edx];
void inventory_use_highlight_tile(void) { edx(0x17c); }

void inventory_use_ordinary_tile(void);
#pragma aux inventory_use_ordinary_tile modify exact [edx];
void inventory_use_ordinary_tile(void) { edx(0x190); }

int inventory_cell_has_item(volatile InventoryFrame frame)
{
    return (unsigned short)frame.cell_item != 0;
}

void inventory_advance_grid_column(volatile InventoryFrame);
#pragma aux inventory_advance_grid_column modify exact [ebx ecx];
void inventory_advance_grid_column(volatile InventoryFrame frame)
{
    ebx(frame.cell_x);
    ecx(frame.column);
    ebx(from_ebx() + 31);
    ecx(from_ecx() + 1);
    frame.cell_x = from_ebx();
    frame.column = from_ecx();
}

extern void inventory_check_grid_cell(void);
#pragma aux inventory_check_grid_cell parm [] aborts modify exact [];
#pragma code_seg("IVCELLS")
void inventory_grid_column_remaining(volatile InventoryFrame);
#pragma aux inventory_grid_column_remaining modify exact [ebx];
void inventory_grid_column_remaining(volatile InventoryFrame frame)
{
    ebx((short)frame.column);
    if ((long)from_ebx() <= 5)
        inventory_check_grid_cell();
}

#pragma code_seg("_TEXT")
void inventory_advance_grid_row(volatile InventoryFrame);
#pragma aux inventory_advance_grid_row modify exact [ebx ecx];
void inventory_advance_grid_row(volatile InventoryFrame frame)
{
    ebx(frame.cell_y);
    ecx(frame.cursor_row.word);
    ebx(from_ebx() + 32);
    ecx(from_ecx() + 1);
    frame.cell_y = from_ebx();
    frame.cursor_row.low = (short)from_ecx();
}

extern void inventory_start_grid_row(void);
#pragma aux inventory_start_grid_row parm [] aborts modify exact [];
#pragma code_seg("IVROWS")
void inventory_grid_row_remaining(volatile InventoryFrame frame)
{
    eax(frame.cursor_row.low);
    if ((long)from_eax() <= 5)
        inventory_start_grid_row();
}
#pragma code_seg("_TEXT")
