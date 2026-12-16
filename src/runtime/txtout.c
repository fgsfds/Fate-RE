/* Advance the cursor for a translated newline. */
extern short text_cursor_column;
extern volatile short text_cursor_row;
extern short text_window_left, text_window_bottom;
extern void scroll_text_window(long, long);
#pragma aux scroll_text_window parm [eax] [edx] modify exact [eax edx];
extern void newline_eax_arg(long);
#pragma aux newline_eax_arg = "" parm [eax] modify exact [];
extern void newline_edx_arg(long);
#pragma aux newline_edx_arg = "" parm [edx] modify exact [];
extern long newline_from_edx(void);
#pragma aux newline_from_edx = "" value [edx] modify exact [];
extern long newline_from_eax(void);
#pragma aux newline_from_eax = "" value [eax] modify exact [];
extern void newline_edi_arg(long);
#pragma aux newline_edi_arg = "" parm [edi] modify exact [];
void newline_column(void);
#pragma aux newline_column modify exact [eax] aborts;
void newline_column(void) { text_cursor_column = text_window_left; }
extern void newline_ax_arg(short);
#pragma aux newline_ax_arg = "" parm [ax] modify exact [];
extern short newline_ax_value(void);
#pragma aux newline_ax_value = "" value [eax] modify exact [];
void text_newline(void);
#pragma aux text_newline modify exact [eax ebx ecx edx edi] aborts;
void text_newline(void)
{
    if (text_cursor_row != text_window_bottom)
        goto advance;
    newline_eax_arg(1);
    newline_edx_arg(newline_from_eax());
    scroll_text_window(newline_from_eax(), newline_from_edx());
    goto done;
advance:
    ++text_cursor_row;
done:
    newline_edi_arg(1);
}
extern short text_wrap_enabled, text_window_right;
void text_wrap_cursor(void);
#pragma aux text_wrap_cursor modify exact [eax ebx ecx edx edi] aborts;
void text_wrap_cursor(void)
{
    if (text_cursor_column <= *(volatile short *)&text_window_right)
        goto done;
    if (!text_wrap_enabled)
        goto disable;
    text_cursor_column = text_window_left;
    if (text_cursor_row != text_window_bottom)
        goto advance;
    newline_eax_arg(1);
    newline_edx_arg(newline_from_eax());
    scroll_text_window(newline_from_eax(), newline_from_edx());
    goto done;
advance:
    ++text_cursor_row;
    goto done;
disable:
    text_cursor_column = text_window_right;
    newline_edi_arg(0);
done:
    ;
}

extern void draw_text_character(long row, long column, long character);
#pragma aux draw_text_character parm [eax] [edx] [ebx] modify exact [eax edx ebx];
void text_draw_single(long character);
#pragma aux text_draw_single parm [eax] modify exact [eax ebx edx] aborts;
void text_draw_single(long character)
{
    draw_text_character(text_cursor_row, text_cursor_column, (short)character);
    ++text_cursor_column;
}

/* Prepare the cursor column and translation flag for a carriage return. */
void text_carriage_return(void);
#pragma aux text_carriage_return modify exact [eax edi] aborts;
void text_carriage_return(void)
{
    newline_ax_arg(text_window_left);
    newline_edi_arg(1);
}

/* Only the first 27 bytes match the original BIOS cursor path. The
 * remaining position packing and BIOS sequence retain their assembly owner. */
extern short active_text_page;
extern void cursor_dx_arg(short);
#pragma aux cursor_dx_arg = "" parm [dx] modify exact [];
extern void cursor_bx_arg(short);
#pragma aux cursor_bx_arg = "" parm [bx] modify exact [];
extern void cursor_cx_arg(long);
#pragma aux cursor_cx_arg = "" parm [ecx] modify exact [];
extern long cursor_from_bx(void);
#pragma aux cursor_from_bx = "" value [ebx] modify exact [];
extern void text_bios_cursor(int service, short page, int reserved, short position);
#pragma aux text_bios_cursor = "push bp" "int 10h" "pop bp" parm [eax] [bx] [ecx] [dx] modify exact [eax ebx ecx edx];
void text_update_bios_cursor(void);
#pragma aux text_update_bios_cursor modify exact [eax ebx ecx edx] aborts;
void text_update_bios_cursor(void)
{
    newline_eax_arg(0x200);
    cursor_dx_arg(text_cursor_row);
    cursor_bx_arg(active_text_page);
    cursor_cx_arg(0);
    newline_edx_arg(newline_from_edx() << 8);
    cursor_bx_arg(cursor_from_bx() << 8);
    text_bios_cursor(newline_from_eax(), (short)cursor_from_bx(), 0,
        (short)(newline_from_edx() + text_cursor_column));
}

long text_pair_fits(void);
#pragma aux text_pair_fits value [eax] modify exact [eax edx];
long text_pair_fits(void)
{
    newline_eax_arg(text_window_right);
    newline_edx_arg(text_cursor_column);
    newline_eax_arg(newline_from_eax() - 1);
    return newline_from_edx() <= newline_from_eax();
}

extern short cursor_dx_value(void);
#pragma aux cursor_dx_value = "" value [dx] modify exact [];
extern void cursor_interrupt(void);
#pragma aux cursor_interrupt = "push bp" "int 10h" "pop bp" modify exact [eax ebx ecx edx];
/* Finish packing the row and column and update the BIOS cursor. */
void finish_text_cursor_update(void);
#pragma aux finish_text_cursor_update modify exact [eax ebx ecx edx] aborts;
void finish_text_cursor_update(void)
{
    cursor_dx_arg(cursor_dx_value() + text_cursor_column);
    cursor_interrupt();
}

extern short video_mode, mono_text_selector, color_text_selector;
extern long mono_text_offset, color_text_offset;
extern void cell_offset(long);
#pragma aux cell_offset = "" parm [eax] modify exact [];
extern void cell_selector(short);
#pragma aux cell_selector = "" parm [dx] modify exact [];
void select_text_cell_buffer(void);
#pragma aux select_text_cell_buffer modify exact [eax edx] aborts;
void select_text_cell_buffer(void)
{
    if (video_mode == 7) {
        cell_offset(mono_text_offset);
        cell_selector(mono_text_selector);
    } else {
        cell_offset(color_text_offset);
        cell_selector(color_text_selector);
    }
}

/* The row mover keeps the text selector in CX. */
extern void row_selector(short);
#pragma aux row_selector = "" parm [cx] modify exact [];
void select_text_row_buffer(void);
#pragma aux select_text_row_buffer modify exact [eax ecx] aborts;
void select_text_row_buffer(void)
{
    if (video_mode == 7) {
        cell_offset(mono_text_offset);
        row_selector(mono_text_selector);
    } else {
        cell_offset(color_text_offset);
        row_selector(color_text_selector);
    }
}

extern unsigned char font_8_rows[], font_14_rows[];
extern long glyph_eax(void);
#pragma aux glyph_eax = "" value [eax] modify exact [];
extern long glyph_edx(void);
#pragma aux glyph_edx = "" value [edx] modify exact [];
extern short glyph_bx(void);
#pragma aux glyph_bx = "" value [bx] modify exact [];
extern void glyph_set_eax(long);
#pragma aux glyph_set_eax = "" parm [eax] modify exact [];
extern void glyph_set_edx(long);
#pragma aux glyph_set_edx = "" parm [edx] modify exact [];
extern long *glyph_frame(void);
#pragma aux glyph_frame = "" value [ebp] modify exact [];
/* Select the bitmap font and its height in the text renderer's frame. */
void select_bitmap_glyph(short height);
#pragma aux select_bitmap_glyph parm [ax] modify exact [eax edx] aborts;
void select_bitmap_glyph(short height)
{
    volatile long *frame = glyph_frame();
    if (height < 14) {
        glyph_set_eax((short)glyph_bx());
        glyph_set_edx((long)font_8_rows);
        glyph_set_eax(glyph_eax() << 3);
        glyph_set_edx(glyph_edx() + glyph_eax());
        frame[-8] = 8;
    } else {
        glyph_set_eax((short)glyph_bx());
        glyph_set_eax(glyph_eax() * 14);
        glyph_set_edx((long)font_14_rows);
        glyph_set_edx(glyph_edx() + glyph_eax());
        frame[-8] = 14;
    }
}

extern short pixel_height, text_rows;
extern long glyph_ecx(void);
#pragma aux glyph_ecx = "" value [ecx] modify exact [];
extern void glyph_set_ecx(long);
#pragma aux glyph_set_ecx = "" parm [ecx] modify exact [];
/* Determine the pixel height of one text row. */
void measure_bitmap_text_height(void);
#pragma aux measure_bitmap_text_height modify exact [eax ecx edx] aborts;
void measure_bitmap_text_height(void)
{
    glyph_set_eax((short)pixel_height);
    glyph_set_ecx((short)text_rows);
    glyph_set_ecx(glyph_eax() / glyph_ecx());
}

extern long glyph_edi(void);
#pragma aux glyph_edi = "" value [edi] modify exact [];
extern void glyph_set_edi(long);
#pragma aux glyph_set_edi = "" parm [edi] modify exact [];
/* Prepare the bitmap glyph position in the renderer's frame. */
void prepare_bitmap_glyph_position(void);
#pragma aux prepare_bitmap_glyph_position modify exact [eax ecx edx edi] aborts;
void prepare_bitmap_glyph_position(void)
{
    volatile long *frame = glyph_frame();
    frame[-9] = glyph_edx();
    glyph_set_edi(glyph_edi() * glyph_ecx());
    glyph_set_eax(frame[-7]);
    glyph_set_eax(glyph_eax() << 3);
    frame[-4] = glyph_eax();
    glyph_set_eax(glyph_ecx());
    glyph_set_eax(glyph_eax() - frame[-8]);
    frame[-5] = glyph_eax();
    frame[-3] = glyph_edi();
    if ((short)glyph_eax() > 0) {
        glyph_set_eax((short)glyph_eax() / 2);
        glyph_set_edx(glyph_eax());
        glyph_set_eax((short)glyph_edi());
        glyph_set_eax(glyph_eax() + glyph_edx());
        frame[-3] = glyph_eax();
    }
}

/* Write a counted string into the active text window. */
void write_text_window(const unsigned char *text, long length, long translate);
#pragma aux write_text_window parm [eax] [edx] [ebx] modify exact [eax ebx edx];
void write_text_window(const unsigned char *text, long length, long translate)
{
    int enabled = 1;
    while ((short)length > 0) {
        unsigned char ch = *text++;
        --length;
        if ((short)translate && ch == 10) {
            text_cursor_column = text_window_left;
            if (text_cursor_row == text_window_bottom)
                scroll_text_window(1, 1);
            else
                ++text_cursor_row;
            enabled = 1;
        } else if ((short)translate && ch == 13) {
            text_cursor_column = text_window_left;
            enabled = 1;
        } else if (enabled) {
            draw_text_character(text_cursor_row, text_cursor_column, ch);
            ++text_cursor_column;
            if (text_cursor_column > text_window_right) {
                if (text_wrap_enabled) {
                    text_cursor_column = text_window_left;
                    if (text_cursor_row == text_window_bottom)
                        scroll_text_window(1, 1);
                    else
                        ++text_cursor_row;
                } else {
                    text_cursor_column = text_window_right;
                    enabled = 0;
                }
            }
        }
    }
    text_bios_cursor(0x200, (short)(active_text_page << 8), 0,
                     (short)((text_cursor_row << 8) + text_cursor_column));
}
