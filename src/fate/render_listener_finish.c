/* Draw the listener rank if needed, then run the shared gameplay finish. */
typedef struct {
    long zoom, z, horizon, y, x;
    unsigned char previous_view_homes[0x34];
    unsigned long ordinal;
} ListenerRankFrame;

typedef char listener_rank_frame_size[sizeof(ListenerRankFrame) == 0x4c ? 1 : -1];

extern volatile short player_count, listener_index, local_player;
extern volatile short first_player, next_player[16];
extern char status_message_buffer[];
extern const char listener_view_format[];
extern volatile long presentation_width;

extern int format_string(char *, const char *, ...);
#pragma aux format_string parm caller [] value [eax] modify exact [eax];
extern unsigned measure_message(const char *);
#pragma aux measure_message parm [eax] value [eax] modify exact [eax];
extern void draw_screen_text(long, long, long, long, const char *, int);
#pragma aux draw_screen_text parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

/* Draw the final network and status messages, then finish the gameplay frame. */
extern volatile short frame_sync_error;
extern volatile unsigned char frame_missed_packet;
extern const char frame_out_of_sync_text[], frame_missed_packet_text[];
extern volatile long frame_text_message_timeout, frame_totalclock;
extern volatile unsigned char frame_view_scale_key, frame_view_scale_shift;

extern void draw_status_banner(void);
#pragma aux draw_status_banner modify exact [eax];
extern void nextpage(void);
#pragma aux nextpage modify exact [eax];
extern void restoreinterpolations(void);
#pragma aux restoreinterpolations modify exact [eax];

/* Clear the actual held key through the owner's byte register. */
extern unsigned char frame_key_byte(unsigned char);
#pragma aux frame_key_byte = "" parm [ch] value [ch] modify exact [];

/* These identities keep actual inputs and outputs in the renderer registers. */
extern short rank_ax(short);
#pragma aux rank_ax = "" parm [ax] value [ax] modify exact [];
extern long rank_eax(long);
#pragma aux rank_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long rank_ecx(unsigned long), rank_esi(unsigned long), rank_edi(unsigned long);
#pragma aux rank_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux rank_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux rank_edi = "" parm [edi] value [edi] modify exact [];
extern long incoming_player_iterator(void);
#pragma aux incoming_player_iterator = "" value [ebp] modify exact [];

long render_listener_finish(volatile ListenerRankFrame);
#pragma aux render_listener_finish parm caller [] value [ebp] modify exact [eax ebx ecx edx esi edi];
long render_listener_finish(volatile ListenerRankFrame frame)
{
    long player = incoming_player_iterator();
    long listener, width, timeout;
    short guarded_listener;
    unsigned long first_ordinal, ordinal, length;

    if (rank_eax(player_count) < 2)
        goto finish;
    guarded_listener = rank_ax(listener_index);
    if (guarded_listener == local_player)
        goto finish;

    first_ordinal = rank_ecx(1);
    player = first_player;
    listener = rank_eax(listener_index);
    frame.ordinal = first_ordinal;
    goto check_player;

next_link:
    if (player == listener)
        goto show_rank;
    ordinal = rank_esi(frame.ordinal);
    ++ordinal;
    player = next_player[player];
    frame.ordinal = ordinal;

check_player:
    if (player >= 0)
        goto next_link;

show_rank:
    ordinal = rank_edi(frame.ordinal);
    format_string(status_message_buffer, listener_view_format, (long)ordinal);
    draw_screen_text((length = measure_message(status_message_buffer),
                      width = presentation_width,
                      (long)((unsigned long)(width >> 1) - length * 4UL)),
                     0, 24, -1, status_message_buffer, 0);
finish:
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
    return player;
}
