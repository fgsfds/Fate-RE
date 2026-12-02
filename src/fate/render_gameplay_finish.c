/* Draw the final network and status messages, then finish the gameplay frame. */
extern volatile short frame_sync_error;
extern volatile unsigned char frame_missed_packet;
extern const char frame_out_of_sync_text[], frame_missed_packet_text[];
extern volatile long frame_text_message_timeout, frame_totalclock;
extern volatile unsigned char frame_view_scale_key, frame_view_scale_shift;

extern void draw_screen_text(long x, long y, long foreground, long background,
                             const char *text, int small_font);
#pragma aux draw_screen_text parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void draw_status_banner(void);
#pragma aux draw_status_banner modify exact [eax];
extern void nextpage(void);
#pragma aux nextpage modify exact [eax];
extern void restoreinterpolations(void);
#pragma aux restoreinterpolations modify exact [eax];

/* Clear the actual held key through the owner's byte register. */
extern unsigned char frame_key_byte(unsigned char);
#pragma aux frame_key_byte = "" parm [ch] value [ch] modify exact [];

/* The owning renderer preserves EBX and ECX across its final cleanup. */
void render_gameplay_finish(void);
#pragma aux render_gameplay_finish modify exact [eax edx];
void render_gameplay_finish(void)
{
    long timeout;

    if (frame_sync_error != 0)
        draw_screen_text(68, 84, 31, 0, frame_out_of_sync_text, 0);
    if (frame_missed_packet != 0)
        draw_screen_text(68, 92, 31, 0, frame_missed_packet_text, 0);

    timeout = frame_text_message_timeout;
    if (timeout > frame_totalclock)
        draw_status_banner();

    nextpage();
    if (frame_view_scale_key > 0) {
        frame_view_scale_key = frame_key_byte(0);
        frame_view_scale_shift ^= 1;
    }
    restoreinterpolations();
}

