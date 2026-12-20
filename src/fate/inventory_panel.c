/* Draw the inventory grid, combine or split items and update the cursor. */
extern long window_right, window_left, window_bottom, window_top;
extern unsigned char occupied_rows, scroll_row;
extern short inventory_grid[6][6], item_groups[6][8];
extern short inventory_scroll, scroll_step, inventory_cursor_y, inventory_cursor_x;
extern short held_item, mouse_buttons, button_latch, original_row, original_column, original_item;
extern unsigned char active_player, player_item_mode[];
extern short selection_3_stock, selection_3_enabled;
extern long selected_item;

extern void draw_tile(long, long, long, long, long, long, long, long, long, long, long, long);
extern void play_sound(long, long, long, long);
extern void select_item(long);
extern int absolute_int(int);

#if defined(PANEL_GROUPS)
#define draw_inventory_panel inventory_panel_groups
#elif defined(PANEL_ACTIONS)
#define draw_inventory_panel inventory_panel_actions
#elif defined(PANEL_GRID)
#define draw_inventory_panel inventory_panel_cells
#elif defined(PANEL_MASKS)
#define draw_inventory_panel inventory_panel_masks
#elif defined(PANEL_ARROWS)
#define draw_inventory_panel inventory_panel_arrows
#else
#define PANEL_PLAIN
#endif

/* The bundled compiler emits different branches depending on the width
 * and lifetime of loop counters. These bindings carry values in registers.
 * None supplies instructions. The plain build uses no bindings. */
#ifdef PANEL_PLAIN
#define at_eax(v) (v)
#define at_edx(v) (v)
#else
extern long at_eax(long);
#ifdef PANEL_MASKS
#pragma aux at_eax = parm [eax] value [eax] modify exact [eax];
#else
#pragma aux at_eax = parm [eax] value [eax] modify exact [];
#endif
extern long at_edx(long);
#pragma aux at_edx = parm [edx] value [edx] modify exact [];
#ifndef PANEL_ARROWS
extern long at_ebx(long);
#pragma aux at_ebx = parm [ebx] value [ebx] modify exact [];
#endif
#endif

#if defined(PANEL_GROUPS) || defined(PANEL_ACTIONS) || defined(PANEL_MASKS)
#define mask_row at_eax
#else
#define mask_row(v) (v)
#endif
#ifdef PANEL_GRID
#define mask_column(v) (v)
#else
#define mask_column at_edx
#endif

#if defined(PANEL_ACTIONS) || defined(PANEL_ARROWS) || defined(PANEL_GRID)
#define scroll_value at_eax
#else
#define scroll_value(v) (v)
#endif
#if defined(PANEL_ACTIONS) || defined(PANEL_GRID)
#define grid_row at_eax
#define grid_column at_ebx
#define held_mask at_ebx
#elif defined(PANEL_GROUPS)
#define grid_row at_eax
#define grid_column at_edx
#define held_mask at_eax
#else
#define grid_row(v) (v)
#define grid_column(v) (v)
#define held_mask at_eax
#endif
#ifdef PANEL_GRID
#define target_mask at_ebx
#elif defined(PANEL_MASKS)
#define target_mask(v) (v)
#else
#define target_mask at_eax
#endif
#if defined(PANEL_ACTIONS) || defined(PANEL_ARROWS)
#define button_value at_eax
#define result_tile at_eax
#else
#define button_value(v) (v)
#define result_tile(v) (v)
#endif
#ifdef PANEL_ACTIONS
#define split_mask at_ebx
#else
#define split_mask at_eax
#endif

void draw_inventory_panel(void)
{
#if defined(PANEL_GROUPS)
    short picked, remainder, row, col, x, y, item, tile, chosen_row, chosen_col;
    short a, b, replacement, down, step;
    long group;
#elif defined(PANEL_ACTIONS) || defined(PANEL_ARROWS)
    short picked, remainder, row, col, x, y, item, tile, chosen_row, chosen_col;
    short group, a, b, replacement, down, step;
#else
    short picked, remainder, row, x, y, item, tile, chosen_row, chosen_col;
    short group, a, b, replacement, down, step;
    long col;
#endif
    long left, top, right, bottom;

    /* The second mask index first holds the up-arrow flag. */
#define up b
    down = up = 0;
    if (window_right - window_left == 639)
    {
        left = 120; right = 506; top = 29; bottom = 106;
    }
    else if (window_right - window_left == 399)
    {
        left = 75; right = 316; top = 24; bottom = 88;
    }
    else if (window_right - window_left == 359)
    {
        left = 68; right = 285; top = 22; bottom = 79;
    }
    else
    {
        left = 60; right = 253; top = 12; bottom = 44;
    }

    draw_tile(61<<16, 4<<16, 65536, 0, 2093, 0, 0, 18,
              window_left, window_top, window_right, window_bottom);
    occupied_rows = 0;
    for (row = 0; mask_row(row) <= 5; row++)
        for (col = 0; mask_column(col) <= 5; col++)
            if (inventory_grid[row][col] != 0)
                occupied_rows |= (1 << row);

    scroll_row = absolute_int((inventory_scroll+92)/5-32)/6;
    if (occupied_rows)
    {
        down = (occupied_rows & ~(1<<scroll_row)) > (1<<scroll_row);
        up = ((occupied_rows & ~(1<<scroll_row)) << scroll_row) > 1 && scroll_row;
    }
    if (up)
        draw_tile(152<<16, 4<<16, 65536, 0, 381, 0, 0, 18,
                  window_left, window_top, window_right, window_bottom);
    if (down)
        draw_tile(152<<16, 45<<16, 65536, 0, 382, 0, 0, 18,
                  window_left, window_top, window_right, window_bottom);

#undef up
    step = scroll_step * 2;
#ifdef PANEL_GROUPS
    {
        long cursor_y = inventory_cursor_y;
#else
#define cursor_y at_eax(inventory_cursor_y)
#endif
    if (cursor_y == 91)
    {
        if (scroll_value(inventory_scroll) < 68)
        {
            inventory_scroll += step;
            if (scroll_value(inventory_scroll) > 68) inventory_scroll = 68;
        }
    }
    else if (cursor_y == 110)
    {
        if (scroll_value(inventory_scroll) >= -92)
        {
            inventory_scroll -= step;
            if (scroll_value(inventory_scroll) < -92) inventory_scroll = -92;
        }
    }
#ifdef PANEL_GROUPS
    }
#else
#undef cursor_y
#endif

    /* Slots are 31 units apart horizontally and 32 vertically. The last
     * highlighted slot receives the mouse action after the grid is drawn. */
    for (y = 31, row = 0; grid_row(row) <= 5; y += 32, row++)
        for (x = 84, col = 0; grid_column(col) <= 5; x += 31, col++)
        {
            item = inventory_grid[row][col];
            if (absolute_int(inventory_cursor_y - (y + inventory_scroll)) < 17 &&
                absolute_int(inventory_cursor_x - x) < 16)
            {
                chosen_row = row;
                chosen_col = col;
                replacement = 0;
                /* Two items combine when their masks are disjoint and
                 * the group has a tile for their union. */
                if (held_item && item)
                    for (group = 0; at_eax(group) <= 5; group++)
                        for (a = 1; held_mask(a) <= 7; a++)
#ifdef PANEL_GROUPS
                            if (item_groups[group][a] == held_item)
#else
                            if (held_item == item_groups[group][a])
#endif
                                for (b = 1; target_mask(b) <= 7; b++)
                                    if (item == item_groups[group][b] && (a | b) == (a ^ b))
                                    {
                                        replacement = item_groups[group][a ^ b];
                                        if (replacement) goto highlight;
                                    }
highlight:
                if (replacement) tile = 390;
                else tile = 380;
            }
            else tile = 400;
            draw_tile(x<<16, (inventory_scroll+y)<<16, 65536, 0, tile, 0, 0, 2,
                      left, top, right, bottom);
            if (item)
                draw_tile(x<<16, (inventory_scroll+y)<<16, 32767, 0, item, 0, 0, 2,
                          left, top, right, bottom);
        }

    if (button_value((short)(mouse_buttons & 1)))
    {
        if (!button_latch)
        {
            play_sound(11, 0, 0, 0);
            button_latch = 1;
        }
        if (!held_item)
        {
            original_row = chosen_row;
            original_column = chosen_col;
            original_item = inventory_grid[chosen_row][chosen_col];
            if (!player_item_mode[active_player])
            {
                held_item = inventory_grid[chosen_row][chosen_col];
                inventory_grid[chosen_row][chosen_col] = 0;
            }
            else
            {
                picked = inventory_grid[chosen_row][chosen_col];
                if (picked)
                    for (group = 0; at_eax(group) <= 5; group++)
                        for (a = 1; split_mask(a) <= 7; a++)
                            if (picked == item_groups[group][a])
                            {
                                b = a;
                                /* Single-bit items have nothing to split. */
#if defined(PANEL_GRID) || defined(PANEL_GROUPS)
                                if (at_eax(a) == 1 || at_eax(a) == 2 || at_eax(a) == 4) goto cursor;
#elif defined(PANEL_MASKS)
                                if (a == 1 || at_eax(a) == 2 || at_eax(a) == 4) goto cursor;
#elif defined(PANEL_ACTIONS)
                                if (at_eax(a) == 1 || a == 2 || a == 4) goto cursor;
#else
                                if (a == 1 || a == 2 || a == 4) goto cursor;
#endif
                                do
                                {
                                    a--;
                                    remainder = item_groups[group][a];
#ifdef PANEL_ARROWS
                                } while (!remainder || (at_edx(a) | at_eax(b)) != b);
#else
                                } while (!remainder || (a | b) != b);
#endif
                                inventory_grid[chosen_row][chosen_col] = remainder;
                                a ^= b;
                                held_item = item_groups[group][a];
                                goto cursor;
                            }
            }
        }
        else
            draw_tile(inventory_cursor_x<<16, inventory_cursor_y<<16, 32767, 0, held_item,
                      0, 0, 2, left, top, right, bottom);
    }
    else
    {
        if (held_item)
        {
            if (inventory_grid[chosen_row][chosen_col] == 0)
            {
                inventory_grid[chosen_row][chosen_col] = held_item;
                play_sound(13, 0, 0, 0);
            }
            else if (replacement)
            {
                /* Tile 671 converts to 50 units of stock for slot 3. */
                if (result_tile(replacement) == 671)
                {
                    inventory_grid[chosen_row][chosen_col] = 0;
                    selection_3_stock += 50;
                    selected_item = 3;
                    selection_3_enabled = 1;
                    select_item(3);
                }
                else
                {
                    play_sound(12, 0, 0, 0);
                    inventory_grid[chosen_row][chosen_col] = replacement;
                }
            }
            else
            {
                play_sound(14, 0, 0, 0);
                inventory_grid[original_row][original_column] = original_item;
            }
            held_item = 0;
        }
        button_latch = 0;
    }
cursor:
    draw_tile(inventory_cursor_x<<16, inventory_cursor_y<<16, 32767, 0, 372,
              0, 0, 2, left, top, right, bottom);
}
