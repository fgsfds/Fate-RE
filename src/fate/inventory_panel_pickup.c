typedef unsigned long Dword;
typedef struct {
    Dword clip_right, clip_top, clip_left;
    Dword pickup_group, down_arrow, highlighted_row, cell_item, cell_x;
    union { short low; Dword word; } cursor_row;
    Dword column, pickup_slot, highlighted_column, cell_y;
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


extern Dword from_ebx(void);
#pragma aux from_ebx = "" value [ebx] modify exact [];
extern unsigned short from_si(void), from_bx(void), from_cx(void);
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
extern void bx(unsigned short), cx(unsigned short), si(unsigned short), al(unsigned char), ah(unsigned char);
#pragma aux bx = parm [bx] modify exact [];
#pragma aux cx = parm [cx] modify exact [];
#pragma aux si = parm [si] modify exact [];
#pragma aux al = parm [al] modify exact [];
#pragma aux ah = parm [ah] modify exact [];
extern volatile unsigned short mouse_buttons;
extern volatile unsigned char active_player, player_item_mode[];
extern volatile unsigned char item_groups[];

void inventory_press_sound(void);
#pragma aux inventory_press_sound modify exact [eax ebx ecx edx];
void inventory_press_sound(void)
{
    eax(11);
    ecx(0);
    ebx(0);
    edx(0);
    inventory_sound();
    button_latch = 1;
}

void inventory_save_pickup_location(volatile InventoryFrame);
#pragma aux inventory_save_pickup_location modify exact [eax edx ecx];
void inventory_save_pickup_location(volatile InventoryFrame frame)
{
    eax(frame.highlighted_row);
    original_row = from_ax();
    eax(frame.highlighted_column);
    edx((short)frame.highlighted_row);
    original_column = from_ax();
    eax(from_edx());
    eax(from_eax() << 2);
    ecx((short)frame.highlighted_column);
    eax(from_eax() - from_edx());
    ecx(from_ecx() + from_ecx());
    eax(from_eax() << 2);
    ecx(from_ecx() + from_eax());
    ax(*(volatile unsigned short *)(inventory_grid + from_ecx()));
    original_item = from_ax();
}

void inventory_read_active_player(void);
#pragma aux inventory_read_active_player modify exact [eax];
void inventory_read_active_player(void)
{
    eax(0);
    al(active_player);
}

void inventory_pickup_direct(void);
#pragma aux inventory_pickup_direct modify exact [eax];
void inventory_pickup_direct(void)
{
    ax(*(volatile unsigned short *)(inventory_grid + from_ecx()));
    held_item = from_ax();
    *(volatile unsigned short *)(inventory_grid + from_ecx()) = from_si();
}

void inventory_read_group_item(void);
#pragma aux inventory_read_group_item modify exact [ecx];
void inventory_read_group_item(void)
{
    cx(*(volatile unsigned short *)(inventory_grid + from_ecx()));
}

void inventory_start_pickup_groups(volatile InventoryFrame);
#pragma aux inventory_start_pickup_groups modify exact [];
void inventory_start_pickup_groups(volatile InventoryFrame frame)
{
    frame.pickup_group = from_esi();
}

void inventory_start_pickup_slots(volatile InventoryFrame);
#pragma aux inventory_start_pickup_slots modify exact [];
void inventory_start_pickup_slots(volatile InventoryFrame frame)
{
    frame.pickup_slot = 1;
}

void inventory_pickup_group_base(volatile InventoryFrame);
#pragma aux inventory_pickup_group_base modify exact [edx ebx];
void inventory_pickup_group_base(volatile InventoryFrame frame)
{
    edx((short)frame.pickup_group);
    ebx(from_eax());
    edx(from_edx() << 4);
}

void inventory_load_pickup_slot(volatile InventoryFrame);
#pragma aux inventory_load_pickup_slot modify exact [esi];
void inventory_load_pickup_slot(volatile InventoryFrame frame)
{
    esi(frame.pickup_slot);
}

void inventory_find_previous_slot(volatile InventoryFrame);
#pragma aux inventory_find_previous_slot modify exact [eax ecx edx ebx];
void inventory_find_previous_slot(volatile InventoryFrame frame)
{
    eax(frame.pickup_slot);
    ecx((short)frame.pickup_group);
    eax(from_eax() - 1);
    ecx(from_ecx() << 4);
    edx((short)from_ax());
    frame.pickup_slot = from_eax();
    eax(from_edx());
    bx(*(volatile unsigned short *)(item_groups + from_ecx() + 2 * from_eax()));
}

void inventory_store_pickup_replacement(volatile InventoryFrame);
#pragma aux inventory_store_pickup_replacement modify exact [eax edx];
void inventory_store_pickup_replacement(volatile InventoryFrame frame)
{
    edx((short)frame.highlighted_row);
    eax(from_edx());
    eax(from_eax() << 2);
    eax(from_eax() - from_edx());
    edx(from_eax());
    eax((short)frame.highlighted_column);
    edx(from_edx() << 2);
    *(volatile unsigned short *)(inventory_grid + from_edx() + 2 * from_eax()) = from_bx();
    edx(frame.pickup_slot);
    edx(from_edx() ^ from_esi());
    eax((short)from_dx());
    ax(*(volatile unsigned short *)(item_groups + from_ecx() + 2 * from_eax()));
    frame.pickup_slot = from_edx();
    held_item = from_ax();
}

void inventory_advance_pickup_slot(volatile InventoryFrame);
#pragma aux inventory_advance_pickup_slot modify exact [];
void inventory_advance_pickup_slot(volatile InventoryFrame frame)
{
    ++frame.pickup_slot;
}

void inventory_load_pickup_index(volatile InventoryFrame);
#pragma aux inventory_load_pickup_index modify exact [eax];
void inventory_load_pickup_index(volatile InventoryFrame frame)
{
    eax((short)frame.pickup_slot);
}

void inventory_advance_pickup_group(volatile InventoryFrame);
#pragma aux inventory_advance_pickup_group modify exact [];
void inventory_advance_pickup_group(volatile InventoryFrame frame)
{
    ++frame.pickup_group;
}

void inventory_load_pickup_group(volatile InventoryFrame);
#pragma aux inventory_load_pickup_group modify exact [eax];
void inventory_load_pickup_group(volatile InventoryFrame frame)
{
    eax((short)frame.pickup_group);
}

extern unsigned char from_al(void);
#pragma aux from_al = "" value [al] modify exact [];
void inventory_read_mouse_button(void);
#pragma aux inventory_read_mouse_button modify exact [eax];
void inventory_read_mouse_button(void)
{
    ax(mouse_buttons);
    ah(0);
    al(from_al() & 1);
    eax((short)from_ax());
}

void inventory_read_held_item(void);
#pragma aux inventory_read_held_item modify exact [esi];
void inventory_read_held_item(void)
{
    si(held_item);
}

int inventory_player_mode_active(void)
{
    return player_item_mode[from_eax()] != 0;
}

int inventory_pickup_item_equal(void)
{
    return from_cx() == *(volatile unsigned short *)(item_groups + from_edx() + 2 * from_ebx());
}

int inventory_previous_slot_empty(void)
{
    return from_bx() == 0;
}

void inventory_pickup_subset_mask(void);
#pragma aux inventory_pickup_subset_mask modify exact [eax edx];
void inventory_pickup_subset_mask(void)
{
    eax((short)from_si());
    edx(from_edx() | from_eax());
}
