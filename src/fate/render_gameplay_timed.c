/* Draw and expire the timed gameplay message. */
typedef struct {
    long z, horizon, y, x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long focus_y, focus_x;
    unsigned long copy_index, interpolated_angle;
} TimedMessageFrame;

typedef char timed_message_frame_size[sizeof(TimedMessageFrame) == 76 ? 1 : -1];

extern volatile unsigned char timed_message_length, timed_message_source[280];
extern volatile unsigned char status_message_buffer[];
extern volatile long totalclock, timed_message_deadline;

extern void draw_screen_text(long, long, long, long, const volatile unsigned char *, int);
#pragma aux draw_screen_text parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

extern long timed_eax(long), timed_ebx(long), timed_edx(long), timed_esi(long);
#pragma aux timed_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux timed_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux timed_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux timed_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned char timed_al(unsigned char), timed_bl(unsigned char);
extern unsigned char timed_dh(unsigned char), timed_dl(unsigned char);
#pragma aux timed_al = "" parm [al] value [al] modify exact [];
#pragma aux timed_bl = "" parm [bl] value [bl] modify exact [];
#pragma aux timed_dh = "" parm [dh] value [dh] modify exact [];
#pragma aux timed_dl = "" parm [dl] value [dl] modify exact [];

#define WRAP_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define WRAP_SUB(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))

void render_gameplay_timed_message(volatile TimedMessageFrame);
#pragma aux render_gameplay_timed_message parm caller [] modify exact [eax ebx ecx edx edi];
void render_gameplay_timed_message(volatile TimedMessageFrame frame)
{
    long columns, offset, index, next_index, cursor;
    long end, row_end, last_row, row, last_y, y, tick;
    unsigned char character;

    if (timed_message_length > 0) {
        columns = timed_esi(40);
        offset = 0;
        goto line_check;

copy_line:
        frame.copy_index = (unsigned long)timed_eax(0);
        goto column_check;

copy_byte:
        cursor = timed_eax(index);
        next_index = timed_ebx(index + 1);
        character = timed_al(timed_message_source[offset + cursor]);
        frame.copy_index = (unsigned long)next_index;
        status_message_buffer[index] = character;

column_check:
        index = timed_edx((long)frame.copy_index);
        if (columns > index)
            goto copy_byte;

        row_end = timed_edx(WRAP_ADD(columns, offset));
        end = timed_eax(timed_message_length);
        if (end >= row_end)
            goto terminate_full_line;
        end = timed_eax(WRAP_SUB(end, offset));
        status_message_buffer[end] = timed_bl(0);
        goto draw_line;

terminate_full_line:
        status_message_buffer[columns] = timed_dh(0);

draw_line:
        last_row = timed_edx((long)timed_message_length - 1);
        last_row = timed_ebx(last_row / columns);
        row = timed_eax(offset / columns);
        row = timed_eax((long)((unsigned long)row << 3));
        last_y = timed_ebx((long)((unsigned long)last_row << 3));
        y = timed_edx(WRAP_SUB(WRAP_ADD(row, 160), last_y));
        offset = WRAP_ADD(offset, columns);
        draw_screen_text(0, y, 151, -1, status_message_buffer, 0);

line_check:
        end = timed_eax(timed_message_length);
        if (offset <= end)
            goto copy_line;

        tick = timed_eax(totalclock);
        if (tick > timed_message_deadline)
            timed_message_length = timed_dl(0);
    }
}
