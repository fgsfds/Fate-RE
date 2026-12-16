/* Scale the scroll count to the graphics text cell dimensions. */
typedef long S32;
extern short pixel_height, pixel_width, text_rows, text_columns;
extern S32 scroll_height(S32);
#pragma aux scroll_height = "" parm [ebx] value [ebx] modify exact [];
extern void scroll_width(S32);
#pragma aux scroll_width = "" parm [eax] modify exact [];
extern void scroll_scaled_count(S32);
#pragma aux scroll_scaled_count = "" parm [esi] modify exact [];
/* Watcom emits a longer sign extension for C division; the target uses CDQ. */
extern void scroll_eax_arg(S32);
#pragma aux scroll_eax_arg = "" parm [eax] modify exact [];
extern S32 scroll_eax_value(void);
#pragma aux scroll_eax_value = "" value [eax] modify exact [];
extern S32 scroll_divide_b(S32, S32);
#pragma aux scroll_divide_b = "cdq" "idiv ebx" parm [eax] [ebx] value [eax] modify exact [eax edx];
extern S32 scroll_divide_c(S32, S32);
#pragma aux scroll_divide_c = "cdq" "idiv ecx" parm [eax] [ecx] value [eax] modify exact [eax edx];
void scroll_height_size(void);
#pragma aux scroll_height_size modify exact [eax ebx edx] aborts;
void scroll_height_size(void)
{
    scroll_eax_arg((S32)pixel_height);
    scroll_height(scroll_divide_b(scroll_eax_value(), (S32)text_rows));
}
void scroll_width_size(void);
#pragma aux scroll_width_size modify exact [eax ecx edx] aborts;
void scroll_width_size(void)
{
    scroll_eax_arg((S32)pixel_width);
    scroll_width(scroll_divide_c(scroll_eax_value(), (S32)text_columns));
}
void scroll_scale_count(S32 count, S32 height);
#pragma aux scroll_scale_count parm [esi] [ebx] modify exact [esi] aborts;
void scroll_scale_count(S32 count, S32 height)
{
    scroll_scaled_count(count * height);
}

extern short text_window_top, text_window_bottom, text_window_left, text_window_right;
/* The original word loads preserve the upper half of EDX between products.
 * EBP points at the owning scroll frame; its four slots hold the bounds. */
extern S32 scroll_top(S32);
#pragma aux scroll_top = "mov dx,word ptr [text_window_top]" parm [edx] value [edx] modify exact [edx];
extern S32 scroll_bottom(S32);
#pragma aux scroll_bottom = "mov dx,word ptr [text_window_bottom]" parm [edx] value [edx] modify exact [edx];
extern S32 scroll_left(S32);
#pragma aux scroll_left = "mov dx,word ptr [text_window_left]" parm [edx] value [edx] modify exact [edx];
extern S32 scroll_right(S32);
#pragma aux scroll_right = "mov dx,word ptr [text_window_right]" parm [edx] value [edx] modify exact [edx];
extern S32 *scroll_frame(void);
#pragma aux scroll_frame = "" value [ebp] modify exact [];
extern S32 scroll_edx_value(void);
#pragma aux scroll_edx_value = "" value [edx] modify exact [];
extern S32 scroll_eax_value(void);
#pragma aux scroll_eax_value = "" value [eax] modify exact [];
extern void scroll_edx_arg(S32);
#pragma aux scroll_edx_arg = "" parm [edx] modify exact [];
void scroll_graphics_y_bounds(S32 height, S32 remainder);
#pragma aux scroll_graphics_y_bounds parm [ebx] [edx] modify exact [edx] aborts;
void scroll_graphics_y_bounds(S32 height, S32 remainder)
{
    volatile S32 *frame = scroll_frame();
    scroll_edx_arg(scroll_top(remainder) * height);
    frame[-2] = scroll_edx_value();
    scroll_edx_arg(scroll_bottom(scroll_edx_value()) * height + height - 1);
    frame[-3] = scroll_edx_value();
}
void scroll_graphics_x_bounds(S32 width, S32 remainder);
#pragma aux scroll_graphics_x_bounds parm [eax] [edx] modify exact [eax edx] aborts;
void scroll_graphics_x_bounds(S32 width, S32 remainder)
{
    volatile S32 *frame = scroll_frame();
    scroll_edx_arg(scroll_left(remainder) * width);
    frame[-4] = scroll_edx_value();
    scroll_eax_arg(width + scroll_right(scroll_edx_value()) * width);
    scroll_edx_arg(frame[-3]);
    scroll_eax_arg(scroll_eax_value() - 1);
    scroll_edx_arg(scroll_edx_value() - frame[-2]);
    frame[-1] = scroll_eax_value();
}

extern void scroll_ebx_arg(S32);
#pragma aux scroll_ebx_arg = "" parm [ebx] modify exact [];
extern void scroll_ecx_arg(S32);
#pragma aux scroll_ecx_arg = "" parm [ecx] modify exact [];
extern void scroll_esi_arg(S32);
#pragma aux scroll_esi_arg = "" parm [esi] modify exact [];
extern S32 scroll_esi_value(void);
#pragma aux scroll_esi_value = "" value [esi] modify exact [];
extern unsigned short scroll_di_value(void);
#pragma aux scroll_di_value = "" value [di] modify exact [];
extern void scroll_clear_graphics(void);
#pragma aux scroll_clear_graphics "clear_graphics_region_" modify exact [eax ebx ecx edx];
void scroll_clear_bounds(S32 count);
#pragma aux scroll_clear_bounds parm [esi] modify exact [eax ebx ecx edx esi] aborts;
void scroll_clear_bounds(S32 count)
{
    if (scroll_di_value() == 2) {
        scroll_eax_arg(scroll_frame()[-2] + count);
        scroll_ebx_arg((short)scroll_frame()[-1]);
        scroll_eax_arg(scroll_eax_value() - 1);
        scroll_edx_arg((short)scroll_frame()[-2]);
        scroll_ecx_arg((short)scroll_eax_value());
    } else {
        scroll_eax_arg(scroll_frame()[-3]);
        scroll_esi_arg(count - 1);
        scroll_ecx_arg((short)scroll_frame()[-3]);
        scroll_eax_arg(scroll_eax_value() - scroll_esi_value());
        scroll_ebx_arg((short)scroll_frame()[-1]);
        scroll_edx_arg((short)scroll_eax_value());
    }
    scroll_eax_arg((short)scroll_frame()[-4]);
    scroll_clear_graphics();
}

extern S32 scroll_ecx_value(void);
#pragma aux scroll_ecx_value = "" value [ecx] modify exact [];
extern S32 scroll_ebx_value(void);
#pragma aux scroll_ebx_value = "" value [ebx] modify exact [];
/* The row mover consumes the two pushed horizontal bounds. */
extern void scroll_push_eax(S32);
#pragma aux scroll_push_eax = "push eax" parm [eax] modify exact [];
extern void scroll_move_graphics(void);
#pragma aux scroll_move_graphics "move_graphics_rows_" modify exact [eax ebx ecx edx];
void scroll_move_bounds(void);
#pragma aux scroll_move_bounds modify exact [eax ebx ecx edx] aborts;
void scroll_move_bounds(void)
{
    if (scroll_di_value() == 2) {
        scroll_eax_arg((short)scroll_eax_value());
        scroll_ecx_arg((short)scroll_edx_value());
        scroll_edx_arg((short)scroll_frame()[-3]);
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)scroll_frame()[-4]);
        scroll_ebx_arg(scroll_edx_value());
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)scroll_esi_value());
        scroll_ebx_arg(scroll_ebx_value() - scroll_eax_value());
        scroll_ecx_arg(scroll_ecx_value() - scroll_eax_value());
        scroll_eax_arg(scroll_ebx_value());
        scroll_ebx_arg(-1);
    } else {
        scroll_eax_arg((short)scroll_eax_value());
        scroll_ebx_arg(1);
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)scroll_frame()[-4]);
        scroll_ecx_arg((short)scroll_edx_value());
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)scroll_esi_value());
        scroll_edx_arg((short)scroll_frame()[-2]);
        scroll_ecx_arg(scroll_ecx_value() - scroll_eax_value());
        scroll_eax_arg(scroll_eax_value() + scroll_edx_value());
    }
    scroll_move_graphics();
}

/* Text mode uses the same row mover with character coordinates. */
extern void scroll_move_text(void);
#pragma aux scroll_move_text "move_text_rows_" modify exact [eax ebx ecx edx];
void scroll_text_move_bounds(void);
#pragma aux scroll_text_move_bounds modify exact [eax ebx ecx edx] aborts;
void scroll_text_move_bounds(void)
{
    if ((short)scroll_eax_value() == 2) {
        scroll_eax_arg((short)text_window_right);
        scroll_ecx_arg((short)scroll_edx_value());
        scroll_edx_arg((short)text_window_bottom);
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)text_window_left);
        scroll_ebx_arg(scroll_edx_value());
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)scroll_esi_value());
        scroll_ebx_arg(scroll_ebx_value() - scroll_eax_value());
        scroll_ecx_arg(scroll_ecx_value() - scroll_eax_value());
        scroll_eax_arg(scroll_ebx_value());
        scroll_ebx_arg(-1);
    } else {
        scroll_eax_arg((short)text_window_right);
        scroll_ebx_arg(1);
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)text_window_left);
        scroll_ecx_arg((short)scroll_edx_value());
        scroll_push_eax(scroll_eax_value());
        scroll_eax_arg((short)scroll_esi_value());
        scroll_edx_arg((short)text_window_top);
        scroll_ecx_arg(scroll_ecx_value() - scroll_eax_value());
        scroll_eax_arg(scroll_eax_value() + scroll_edx_value());
    }
    scroll_move_text();
}

/* The text clear path retains the high half of EAX when loading AX. */
extern S32 scroll_top_ax(void);
#pragma aux scroll_top_ax = "mov ax,word ptr [text_window_top]" value [eax] modify exact [eax];
extern void scroll_clear_text(void);
#pragma aux scroll_clear_text "clear_text_region_" modify exact [eax ebx ecx edx];
void scroll_clear_text_top(void);
#pragma aux scroll_clear_text_top modify exact [eax ebx ecx edx] aborts;
void scroll_clear_text_top(void)
{
    scroll_top_ax();
    scroll_eax_arg(scroll_eax_value() + scroll_esi_value());
    scroll_ecx_arg((short)text_window_right);
    scroll_eax_arg(scroll_eax_value() - 1);
    scroll_edx_arg((short)text_window_left);
    scroll_ebx_arg((short)scroll_eax_value());
    scroll_eax_arg((short)text_window_top);
    scroll_clear_text();
}

extern S32 scroll_bottom_ax(void);
#pragma aux scroll_bottom_ax = "mov ax,word ptr [text_window_bottom]" value [eax] modify exact [eax];
void scroll_clear_text_bottom(void);
#pragma aux scroll_clear_text_bottom modify exact [eax ebx ecx edx esi] aborts;
void scroll_clear_text_bottom(void)
{
    scroll_ecx_arg((short)text_window_right);
    scroll_bottom_ax();
    scroll_esi_arg(scroll_esi_value() - 1);
    scroll_ebx_arg((short)text_window_bottom);
    scroll_eax_arg(scroll_eax_value() - scroll_esi_value());
    scroll_edx_arg((short)text_window_left);
    scroll_eax_arg((short)scroll_eax_value());
}

extern short active_text_page;
extern void scroll_edi_arg(S32);
#pragma aux scroll_edi_arg = "" parm [edi] modify exact [];
extern S32 scroll_edi_value(void);
#pragma aux scroll_edi_value = "" value [edi] modify exact [];
/* Form the two row addresses in the text mover's caller frame. */
void prepare_text_row_addresses(void);
#pragma aux prepare_text_row_addresses modify exact [eax ebx ecx edx esi edi] aborts;
void prepare_text_row_addresses(void)
{
    volatile S32 *frame = scroll_frame();
    scroll_ebx_arg((short)active_text_page);
    scroll_edx_arg(scroll_edx_value() * scroll_ebx_value());
    scroll_ebx_arg((short)scroll_esi_value());
    scroll_eax_arg(scroll_eax_value() + scroll_edx_value());
    scroll_edx_arg((short)text_columns);
    scroll_esi_arg(scroll_ebx_value());
    scroll_esi_arg(scroll_esi_value() * scroll_edx_value());
    scroll_ebx_arg((short)frame[5]);
    scroll_esi_arg(scroll_esi_value() + scroll_ebx_value());
    scroll_esi_arg(scroll_esi_value() * 2);
    scroll_edi_arg(scroll_eax_value() + scroll_esi_value());
    scroll_esi_arg((short)frame[-6]);
    scroll_edx_arg(scroll_edx_value() * scroll_esi_value());
    scroll_ebx_arg(scroll_ebx_value() + scroll_edx_value());
    scroll_ebx_arg(scroll_ebx_value() * 2);
    scroll_ebx_arg(scroll_ebx_value() + scroll_eax_value());
}

/* Save the row-copy parameters in the text mover's caller frame. */
void prepare_text_row_copy(void);
#pragma aux prepare_text_row_copy modify exact [eax edx] aborts;
void prepare_text_row_copy(void)
{
    volatile S32 *frame = scroll_frame();
    scroll_eax_arg(frame[6]);
    frame[-2] = scroll_ecx_value();
    scroll_eax_arg(scroll_eax_value() - frame[5]);
    frame[-1] = scroll_ecx_value();
    scroll_eax_arg(scroll_eax_value() + 1);
    frame[-7] = scroll_edi_value();
    scroll_eax_arg(scroll_eax_value() * 2);
    scroll_edx_arg(frame[-1]);
    frame[-5] = scroll_eax_value();
}

/* The row step is scaled in the low word while retaining the high word. */
void scale_text_row_stride(void);
#pragma aux scale_text_row_stride modify exact [eax] aborts;
void scale_text_row_stride(void)
{
    volatile S32 *frame = scroll_frame();
    union { S32 whole; short low; } step;
    step.whole = frame[-3];
    step.low *= text_columns;
    frame[-3] = step.whole;
}

/* Load the far-copy arguments from the text mover's caller frame. */
void load_text_row_copy(void);
#pragma aux load_text_row_copy modify exact [eax ecx esi edi] aborts;
void load_text_row_copy(void)
{
    volatile S32 *frame = scroll_frame();
    scroll_eax_arg((short)frame[-5]);
    scroll_ecx_arg(frame[-2]);
    scroll_esi_arg(frame[-7]);
    scroll_edi_arg(scroll_ebx_value());
}

/* Advance both row addresses after a copy. */
void advance_text_row_copy(void);
#pragma aux advance_text_row_copy modify exact [eax ebx] aborts;
void advance_text_row_copy(void)
{
    volatile S32 *frame = scroll_frame();
    scroll_eax_arg((short)frame[-3]);
    scroll_eax_arg(scroll_eax_value() * 2);
    --frame[-4];
    frame[-7] += scroll_eax_value();
    scroll_ebx_arg(scroll_ebx_value() + scroll_eax_value());
}

/* Scroll the active text window in character or pixel coordinates. */
extern unsigned char graphics_active;
extern void move_window_text_rows(long, long, long, long, long, long);
#pragma aux move_window_text_rows "move_text_rows_" parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void move_window_graphics_rows(long, long, long, long, long, long);
#pragma aux move_window_graphics_rows "move_graphics_rows_" parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void clear_window_text(long, long, long, long);
#pragma aux clear_window_text "clear_text_region_" parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void clear_window_graphics(long, long, long, long);
#pragma aux clear_window_graphics "clear_graphics_region_" parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void scroll_text_window(long direction, long count);
#pragma aux scroll_text_window parm [eax] [edx] modify exact [eax edx];
void scroll_text_window(long direction, long count)
{
    long top, bottom, left, right, rows;
    int down = (short)direction == 2;
    if (graphics_active) {
        long cell_height = (long)pixel_height / text_rows;
        long cell_width = (long)pixel_width / text_columns;
        top = text_window_top * cell_height;
        bottom = text_window_bottom * cell_height + cell_height - 1;
        left = text_window_left * cell_width;
        right = text_window_right * cell_width + cell_width - 1;
        count *= cell_height;
        rows = bottom - top + 1;
        if ((short)count != 0) {
            if (down)
                move_window_graphics_rows(bottom - count, bottom, -1, rows - count, left, right);
            else
                move_window_graphics_rows(top + count, top, 1, rows - count, left, right);
        }
        if (down)
            clear_window_graphics(left, top, right, top + count - 1);
        else
            clear_window_graphics(left, bottom - count + 1, right, bottom);
    } else {
        top = text_window_top;
        bottom = text_window_bottom;
        left = text_window_left;
        right = text_window_right;
        count = (short)count;
        rows = bottom - top + 1;
        if (count != 0) {
            if (down)
                move_window_text_rows(bottom - count, bottom, -1, rows - count, left, right);
            else
                move_window_text_rows(top + count, top, 1, rows - count, left, right);
        }
        if (down)
            clear_window_text(top, left, top + count - 1, right);
        else
            clear_window_text(bottom - count + 1, left, bottom, right);
    }
}
