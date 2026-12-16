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
