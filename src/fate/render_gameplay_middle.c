/* Ripple, map and message phase. Only verified compiler spans are linked. */
typedef union {
    unsigned long full;
    short low_word;
} RenderWordHome;

typedef struct {
    RenderWordHome player;
    long zoom, z, horizon, y, x;
    unsigned char previous_view_homes[0x34];
    unsigned long loop_index;
    RenderWordHome angle;
} RenderMiddleFrame;

typedef char render_middle_frame_size[sizeof(RenderMiddleFrame) == 0x54 ? 1 : -1];

#define RIPPLE_TILE 0x122
#define RIPPLE_BIT (1 << (RIPPLE_TILE & 7))
#define MESSAGE_COLUMNS 40

extern volatile unsigned char gotpic[];
extern volatile unsigned long waloff[];
extern volatile short player_sector[16];
extern volatile unsigned char player_mode[16];
extern volatile short overhead_map_width;
extern volatile unsigned char sector_visibility_window[8192];
extern char status_message_buffer[];
extern volatile unsigned char timed_message_source[280], timed_message_length;
extern volatile long totalclock, timed_message_deadline, presentation_width;
extern volatile short player_count, listener_index, local_player;
extern volatile short first_player, next_player[16];
extern const char listener_view_format[];

extern void animate_ripple_texture(unsigned char *);
#pragma aux animate_ripple_texture parm [eax] modify exact [eax];
extern void finalize_board_state(long);
#pragma aux finalize_board_state parm [eax] modify exact [eax];
extern void clearview(long);
#pragma aux clearview parm [eax] modify exact [eax];
extern void drawmapview(long, long, long, long);
#pragma aux drawmapview parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void draw_map_overlays(long, long, long, long);
#pragma aux draw_map_overlays parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void draw_screen_text(long, long, long, long, const char *, int);
#pragma aux draw_screen_text parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern int format_string(char *, const char *, ...);
#pragma aux format_string parm caller [] value [eax] modify exact [eax];
extern unsigned long measure_message(const char *);
#pragma aux measure_message parm [eax] value [eax] modify exact [eax];

/* Byte and pointer identities name values already held in these registers. */
extern unsigned char ripple_al(unsigned char);
#pragma aux ripple_al = "" parm [al] value [al] modify exact [];
extern unsigned long ripple_esi(unsigned long);
#pragma aux ripple_esi = "" parm [esi] value [esi] modify exact [];

void render_gameplay_middle(volatile RenderMiddleFrame);
#pragma aux render_gameplay_middle parm caller [] modify exact [eax ebx ecx edx esi edi];
void render_gameplay_middle(volatile RenderMiddleFrame frame)
{
    int ripple_request;
    unsigned char ripple_flags, visible, character;
    unsigned long pixels, ordinal, length;
    long player, sector, bit, offset, column, end, last_line, line_y;
    long zoom, width, x, y, angle, tick, listener;

    ripple_flags = ripple_al(gotpic[RIPPLE_TILE >> 3]);
    ripple_request = ripple_al((unsigned char)(ripple_flags & RIPPLE_BIT));
    if (ripple_request > 0) {
        ripple_flags = (unsigned char)(ripple_al(gotpic[RIPPLE_TILE >> 3]) & ~RIPPLE_BIT);
        pixels = ripple_esi(waloff[RIPPLE_TILE]);
        gotpic[RIPPLE_TILE >> 3] = ripple_al(ripple_flags);
        if (pixels != 0)
            animate_ripple_texture((unsigned char *)pixels);
    }

    player = frame.player.low_word;
    sector = player_sector[player];
    /* The original signed sector index can address bytes before the bitset. */
    visible = sector_visibility_window[4096 + (sector >> 3)];
    bit = (unsigned short)player_sector[player] & 7;
    if (!(visible & (1UL << bit)))
        finalize_board_state(sector);

    player = frame.player.low_word;
    if (player_mode[player] != 3) {
        width = overhead_map_width;
        zoom = frame.zoom;
        /* Exact signed quotient for inputs on which the original IDIV succeeds.
           Splitting the quotient and remainder keeps both products in range. */
        zoom = (zoom / 320) * width + ((zoom % 320) * width) / 320;
        if (player_mode[player] == 2) {
            angle = frame.angle.low_word;
            y = frame.y;
            clearview(0);
            x = frame.x;
            drawmapview(x, y, zoom, angle);
        }
        angle = frame.angle.low_word;
        y = frame.y;
        x = frame.x;
        draw_map_overlays(x, y, zoom, angle);
    }

    if (timed_message_length > 0) {
        offset = 0;
        while (offset <= timed_message_length) {
            frame.loop_index = 0;
            while ((column = (long)frame.loop_index) < MESSAGE_COLUMNS) {
                character = timed_message_source[offset + column];
                frame.loop_index = (unsigned long)(column + 1);
                ((volatile unsigned char *)status_message_buffer)[column] = character;
            }
            end = timed_message_length;
            column = end < offset + MESSAGE_COLUMNS ? end - offset : MESSAGE_COLUMNS;
            ((volatile unsigned char *)status_message_buffer)[column] = 0;

            last_line = ((long)timed_message_length - 1) / MESSAGE_COLUMNS;
            line_y = 160 + 8 * (offset / MESSAGE_COLUMNS - last_line);
            offset += MESSAGE_COLUMNS;
            draw_screen_text(0, line_y, 151, -1, status_message_buffer, 0);
        }

        tick = totalclock;
        if (tick > timed_message_deadline)
            timed_message_length = 0;
    }

    if (player_count < 2)
        return;
    listener = listener_index;
    if (listener == local_player)
        return;

    player = first_player;
    listener = listener_index;
    frame.loop_index = 1;
    while (player >= 0 && player != listener) {
        ordinal = frame.loop_index + 1;
        player = next_player[player];
        frame.loop_index = ordinal;
    }
    ordinal = frame.loop_index;
    format_string(status_message_buffer, listener_view_format, (long)ordinal);
    draw_screen_text((length = measure_message(status_message_buffer),
                      width = presentation_width,
                      (long)((unsigned long)(width >> 1) - length * 4UL)),
                     0, 24, -1, status_message_buffer, 0);
}
