extern short item_enabled[], item_stock[], item_alternate_stock[];
extern long selected_inventory_slot;

void refresh_inventory(void)
{
    short slot;
    for (slot = 7; slot >= 0; --slot) {
        long available = item_enabled[slot];
        if (available != 1)
            continue;
        if (item_stock[slot] > 0 || item_alternate_stock[slot] > 0) {
            selected_inventory_slot = slot;
            break;
        }
    }
    if ((int)slot == -1)
        selected_inventory_slot = 0;
}
