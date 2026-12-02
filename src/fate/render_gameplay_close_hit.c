/* Draw the four-frame close-hit effect and advance its tick clock. */
#pragma pack(push, 1)
typedef struct {
    unsigned long value;
} CloseHitClock;
#pragma pack(pop)

typedef char close_hit_clock_is_dword[sizeof(CloseHitClock) == 4 ? 1 : -1];

extern volatile short close_hit_tile, close_hit_frame;
extern volatile CloseHitClock close_hit_last_tick;
extern volatile unsigned long close_hit_totalclock;
extern volatile long close_hit_left, close_hit_top, close_hit_right, close_hit_bottom;

extern void play_sound(long sample, long x, long y, long repeat);
#pragma aux play_sound parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

/* The last eight parameters occupy dword slots. The renderer consumes the
 * narrow tile, shade and palette fields from those same slots. */
extern void rotatesprite(long x, long y, long zoom, long angle,
                         long tile, long shade, long palette, long flags,
                         long left, long top, long right, long bottom);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

/* Preserve the real clip and tile register roles for the outgoing draw call. */
extern long overlay_in_eax(long);
#pragma aux overlay_in_eax = "" parm [eax] value [eax] modify exact [];
extern long overlay_in_edx(long);
#pragma aux overlay_in_edx = "" parm [edx] value [edx] modify exact [];
extern long overlay_in_ebx(long);
#pragma aux overlay_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long overlay_in_ecx(long);
#pragma aux overlay_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long overlay_in_edi(long);
#pragma aux overlay_in_edi = "" parm [edi] value [edi] modify exact [];

void render_gameplay_close_hit(void);
#pragma aux render_gameplay_close_hit modify exact [eax ebx ecx edx edi];
void render_gameplay_close_hit(void)
{
    if (close_hit_tile != 0) {
        long frame;

        if (close_hit_last_tick.value == 0xffffffffUL) {
            close_hit_last_tick.value = close_hit_totalclock;
            play_sound(0x5e, 0, 0, 0);
        }

        frame = overlay_in_eax(close_hit_frame);
        if (frame <= 3) {
            unsigned long now, elapsed;

            /* The private code must retain the original volatile read order.
             * Check it with the real Watcom right-to-left stack evaluation. */
            rotatesprite(160L << 16, 100L << 16, 0x40000L, 0,
                         frame + overlay_in_edx(close_hit_tile), 0, 0, 2,
                         overlay_in_ecx(close_hit_left),
                         overlay_in_ebx(close_hit_top),
                         overlay_in_edx(close_hit_right), close_hit_bottom);

            now = close_hit_totalclock;
            elapsed = now - close_hit_last_tick.value;
            if ((long)elapsed > 12) {
                close_hit_frame = (short)(close_hit_frame + 1L);
                close_hit_last_tick.value = close_hit_totalclock;
            }
        } else {
            long cleared = overlay_in_edi(0);
            close_hit_tile = (short)cleared;
            close_hit_frame = (short)cleared;
            close_hit_last_tick.value = 0xffffffffUL;
        }
    }
}
