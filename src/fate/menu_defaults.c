long menu_loop_state = 0;
long menu_reserved = 0;  /* No direct reference in the demo. */
long menu_first_row_y = 0;
long menu_tile_frame = 0;
long menu_color_frame = 0;

/* The three font indices select 16.16 zoom, horizontal advance and line spacing. */
long menu_font_zoom[3] = { 65536, 65536, 32768 };
long small_text_character_widths[3] = { 8, 13, 8 };
long menu_row_height[3] = { 12, 16, 8 };
long menu_plain_row_height[3] = { 10, 16, 8 };
