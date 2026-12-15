/* Draw the menu background, entries, marker and optional save preview. */
typedef struct MenuEntry MenuEntry;
typedef MenuEntry **MenuRows;

extern long redraw_menu_frame;
extern MenuEntry *save_slot_menu_rows[];
extern long presentation_height, presentation_width;

extern int advance_menu_animation(void);
#pragma aux advance_menu_animation modify exact [eax];
extern void draw_menu_entries(long, long, long, const void *, MenuRows);
#pragma aux draw_menu_entries parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void draw_menu_selection_marker(long, long, MenuRows);
#pragma aux draw_menu_selection_marker parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void draw_save_slot_preview(void);
#pragma aux draw_save_slot_preview modify exact [eax];
extern void nextpage(void);
#pragma aux nextpage modify exact [eax];
extern void rotatesprite(long, long, long, long, long, long, long, long,
                         long, long, long, long);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

/* The shared return in draw_small_tile_text restores EBP, EDI and ESI.
 * Drop this function's local highlight slot before the tail jump. */
extern void release_frame(void);
#pragma aux release_frame = "add esp,4" modify exact [];
extern void menu_frame_return(void);
#pragma aux menu_frame_return aborts modify exact [];

/* Watcom uses signed 32-bit tests, including two bounds for the
 * single-tile range. The following range shares its draw path. */
#define heading_tile(n) ((long)(short)(n))
#define heading_in_range(n, lo, hi) (heading_tile(n) >= (lo) && heading_tile(n) <= (hi))
#define draw_background(tile) rotatesprite(0, 0, 65536L, 0, tile, 0, 0, 0x92, 0, 0, \
                                           presentation_width - 1, presentation_height - 1)

void draw_menu_frame(long, long, long, const void *, MenuRows);
#pragma aux draw_menu_frame parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void draw_menu_frame(long selected, long highlight, long background,
                     const void *context, MenuRows rows)
{
    if (advance_menu_animation() || redraw_menu_frame) {
        if (heading_tile(background) == 0x820 || heading_tile(background) == 0x874 ||
            heading_tile(background) == 0x875) {
            draw_background(0x81f);
        } else if (heading_in_range(background, 0x834, 0x834)) {
            draw_background(0x821);
        } else if (heading_in_range(background, 0x835, 0x837)) {
            draw_background(0x821);
        } else if (heading_tile(background) == 0x83e) {
            draw_background(0x821);
        }
        draw_menu_entries(selected, (short)highlight, (short)background, context, rows);
        draw_menu_selection_marker((short)selected, (short)highlight, rows);
        if (rows == save_slot_menu_rows)
            draw_save_slot_preview();
        nextpage();
    }
    release_frame();
    menu_frame_return();
}
