typedef unsigned long Dword;
typedef struct {
    Dword clip_right, clip_top, clip_left;
    Dword group, down_arrow, highlighted_row, cell_item, cell_x;
    union { short low; Dword word; } cursor_row;
    Dword column, group_slot, highlighted_column, cell_y;
} InventoryFrame;
extern Dword from_eax(void), from_edx(void), from_esi(void), from_edi(void), from_ecx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
extern unsigned short from_ax(void), from_dx(void), from_di(void);
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];
extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
#pragma aux edi = parm [edi] modify exact [];
extern void forget_eax(void);
#pragma aux forget_eax = "" modify exact [eax];
extern void ax(unsigned short), dx(unsigned short), di(unsigned short);
#pragma aux ax = parm [ax] modify exact [];
#pragma aux dx = parm [dx] modify exact [];
#pragma aux di = parm [di] modify exact [];
extern volatile short held_item, button_latch, original_row, original_column, original_item;
extern volatile short selection_3_stock, selection_3_enabled;
extern volatile Dword selected_item;
extern volatile unsigned char inventory_grid[];
extern void inventory_sound(void);
#pragma aux inventory_sound "play_sound_" parm [] modify exact [eax ebx ecx edx];
extern void inventory_select(void);
#pragma aux inventory_select "select_item_" parm [] modify exact [eax ebx ecx edx];

void inventory_drop_index(volatile InventoryFrame);
#pragma aux inventory_drop_index modify exact [eax edx esi];
void inventory_drop_index(volatile InventoryFrame frame)
{
    edx((short)frame.highlighted_row);
    eax(from_edx());
    eax(from_eax() << 2);
    esi((short)frame.highlighted_column);
    eax(from_eax() - from_edx());
    esi(from_esi() + from_esi());
    eax(from_eax() << 2);
    esi(from_esi() + from_eax());
}

Dword inventory_drop_into_empty(void);
#pragma aux inventory_drop_into_empty value [edi] modify exact [eax ebx ecx edx];
Dword inventory_drop_into_empty(void)
{
    ax(held_item);
    ecx(0);
    ebx(0);
    edx(0);
    *(volatile unsigned short *)(inventory_grid + from_esi()) = from_ax();
    eax(13);
    inventory_sound();
    return from_eax();
}

Dword inventory_credit_selection(void);
#pragma aux inventory_credit_selection value [edi] modify exact [eax ebx ecx edx esi edi];
Dword inventory_credit_selection(void)
{
    eax(3);
    ecx(0);
    di(selection_3_stock);
    *(volatile unsigned short *)(inventory_grid + from_esi()) = (unsigned short)from_ecx();
    forget_eax();
    esi(3);
    edi(from_edi() + 50);
    selected_item = from_esi();
    esi(1);
    selection_3_stock = from_di();
    selection_3_enabled = (unsigned short)from_esi();
    inventory_select();
    return from_eax();
}

void inventory_drop_replacement(void);
#pragma aux inventory_drop_replacement modify exact [eax ebx ecx edx];
void inventory_drop_replacement(void)
{
    eax(12);
    ecx(0);
    ebx(0);
    edx(0);
    inventory_sound();
    *(volatile unsigned short *)(inventory_grid + from_esi()) = from_di();
}

#pragma code_seg("IVSOUND")
Dword inventory_restore_sound(void);
#pragma aux inventory_restore_sound value [edi] modify exact [eax ebx ecx edx];
Dword inventory_restore_sound(void)
{
    eax(14);
    ecx(0);
    ebx(0);
    edx(0);
    inventory_sound();
    return from_eax();
}

#pragma code_seg("_TEXT")
void inventory_restore_original(void);
#pragma aux inventory_restore_original modify exact [eax edx];
void inventory_restore_original(void)
{
    edx(original_row);
    eax(from_edx());
    eax(from_eax() << 2);
    eax(from_eax() - from_edx());
    edx(from_eax());
    eax(original_column);
    edx(from_edx() << 2);
    eax(from_eax() + from_eax());
    eax(from_eax() + from_edx());
    dx(original_item);
    *(volatile unsigned short *)(inventory_grid + from_eax()) = from_dx();
}

void inventory_clear_held(void);
#pragma aux inventory_clear_held modify exact [eax];
void inventory_clear_held(void)
{
    eax(0);
    held_item = from_ax();
}

void inventory_clear_latch(void);
#pragma aux inventory_clear_latch modify exact [edx];
void inventory_clear_latch(void)
{
    edx(0);
    button_latch = from_dx();
}
