/* Traverse the linked players to find the displayed listener's rank. */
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

long render_listener_rank(volatile ListenerRankFrame);
#pragma aux render_listener_rank parm caller [] value [ebp] modify exact [eax ebx ecx edx esi edi];
long render_listener_rank(volatile ListenerRankFrame frame)
{
    long player, listener, width;
    short guarded_listener;
    unsigned long first_ordinal, ordinal, length;

    if (rank_eax(player_count) < 2)
        return incoming_player_iterator();
    guarded_listener = rank_ax(listener_index);
    if (guarded_listener == local_player)
        return incoming_player_iterator();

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
    return player;
}
