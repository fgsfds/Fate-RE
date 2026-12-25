/* The preceding C functions supply the return shared by the text and menu
 * renderers. Preserve their observed public order and alignment here. */
#ifdef PASS_RETURN
#ifdef FATE_DOS_SHORT_NAMES
#include "menutext.c"
#include "menudraw.c"
#include "drawintr.c"
#include "animint.c"
#include "showintr.c"
#else
#include "draw_menu_text.c"
#include "menu_redraw.c"
#include "draw_intro_screen.c"
#include "draw_animated_intro.c"
#include "show_intro.c"
#endif
#endif

/* Draw the heading art and each enabled row of a menu.
 * Watcom 386 uses 32-bit longs and pointers, signed arithmetic right shifts,
 * and low-bit truncation for the explicit integer conversions below. */
#include "menurec.h"

enum {
    MENU_PLAIN = 0,
    MENU_TOGGLE = 1,
    MENU_SLIDER = 2,
    MENU_CENTERED = 3,
    MENU_CENTERED_ALT = 4,
    MENU_LEFT = 5,
    MENU_RIGHT = 6
};

extern MenuRecord *options_entries[], *difficulty_entries[], *demo_entries[];
extern MenuRecord *help_entries[], *confirm_entries[], *controller_entries[];
extern MenuRecord *mouse_entries[], *mouse_button_entries[], *audio_entries[];
extern MenuRecord *limits_entries[], *help_extra_entries[], *key_confirm_entries[];
extern MenuRecord *pause_entries[];
extern const unsigned char menu_on_caption[], menu_off_caption[];
extern unsigned char editing_save_slot_name;
extern long menu_color_frame, menu_first_row_y;
extern long presentation_width, presentation_height;
/* The text renderer already declares its width table const. The standalone
 * passes allow a text call to change the widths before the next lookup. */
#ifndef PASS_RETURN
extern long small_text_character_widths[3];
#endif
extern long menu_row_height[3], menu_plain_row_height[3];
extern short tilesizx[];

/* The original routine shares the small-text return. These empty register
 * constraints keep actual menu values live without emitting instructions.
 * All builds run the entire renderer, including every row type. */
extern MenuRecord *entry_in_eax(MenuRecord *);
#pragma aux entry_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned short height_kind(unsigned short);
#pragma aux height_kind = "" parm [dx] value [dx] modify exact [];
extern long active_index(long);
#pragma aux active_index = "" parm [edi] value [edi] modify exact [];
extern long check_count(long);
#pragma aux check_count = "" parm [eax] value [eax] modify exact [];
extern long focus_index(long);
#pragma aux focus_index = "" parm [edx] value [edx] modify exact [];
extern MenuRecord *right_entry(MenuRecord *);
#pragma aux right_entry = "" parm [edx] value [edx] modify exact [];
extern unsigned right_width(unsigned);
#pragma aux right_width = "" parm [esi] value [esi] modify exact [];
extern MenuRecord **right_slot(MenuRecord **);
#pragma aux right_slot = "" parm [edx] value [edx] modify exact [];
extern long right_edge(long);
#pragma aux right_edge = "" parm [ebx] value [ebx] modify exact [];
extern MenuRecord **row_address(MenuRecord **);
#pragma aux row_address = "" parm [edx] value [edx] modify exact [];
extern MenuRecord **rows_in_esi(MenuRecord **);
#pragma aux rows_in_esi = "" parm [esi] value [esi] modify exact [];
extern long center_x(long);
#pragma aux center_x = "" parm [edx] value [edx] modify exact [];
extern unsigned center_length(unsigned);
#pragma aux center_length = "" parm [esi] value [esi] modify exact [];
extern long bar_step(long);
#pragma aux bar_step = "" parm [ecx] value [ecx] modify exact [];
extern long pause_step(long);
#pragma aux pause_step = "" parm [edx] value [edx] modify exact [];
extern long slider_limit(long);
#pragma aux slider_limit = "" parm [ebx] value [ebx] modify exact [];
extern long render_y(long);
#pragma aux render_y = "" parm [edi] value [edi] modify exact [];
extern void measured_height(long);
#pragma aux measured_height = "" parm [esi] modify exact [];
extern MenuRecord **title_rows_in_edx(MenuRecord **);
#pragma aux title_rows_in_edx = "" parm [edx] value [edx] modify exact [];

extern unsigned caption_length(const unsigned char *);
#pragma aux caption_length "strlen_" parm [eax] value [eax] modify exact [eax];

extern void draw_menu_text(long, long, long, const unsigned char *, int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void rotatesprite(long, long, long, short, short, signed char, unsigned char,
                         unsigned char, long, long, long, long);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

#define FIXED(coordinate) ((long)((unsigned long)(coordinate) << 16))
#define DRAW_MENU_TILE(x, y, zoom, tile, shade, flags) \
    rotatesprite(FIXED(x), FIXED(y), zoom, 0, tile, shade, 0, flags, 0, 0, \
                 (long)((unsigned long)presentation_width - 1UL), (long)((unsigned long)presentation_height - 1UL))
#define CENTRED_X(length, font) \
    (160 - ((long)((length) * (unsigned long)small_text_character_widths[font]) >> 1))

typedef struct MenuRenderFrame {
    MenuRecord **right_slot;
    long right_margin;
    MenuRecord **plain_slot;
    long shade;
    MenuRecord **dispatch_slot;
    long index;
} MenuRenderFrame;

#if defined(PASS_RETURN)
#define RENDER_MENU menu_shared_return
#pragma aux menu_shared_return parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#elif defined(PASS_FOCUS)
#define RENDER_MENU menu_focus_rows
#pragma aux menu_focus_rows parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#elif defined(PASS_SWITCH)
#define RENDER_MENU menu_row_switch
#pragma aux menu_row_switch parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#elif defined(PASS_SLIDER)
#define RENDER_MENU menu_slider_rows
#pragma aux menu_slider_rows parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#elif defined(PASS_TOGGLE)
#define RENDER_MENU menu_toggle_rows
#pragma aux menu_toggle_rows parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#elif defined(PASS_LOOP)
#define RENDER_MENU menu_row_loop
#pragma aux menu_row_loop parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#else
#error Select the complete menu renderer to compile
#endif

/* The return pass keeps the initial coordinates in EDI. The other passes
 * use EDI for the active row or the cursor height. */
#ifdef PASS_RETURN
#define INITIAL_Y(v) render_y(v)
#define ROW_KIND(v) (v)
#define PAUSE_ROWS(v) (v)
#if defined(FATE_MENU_GROUP) && __WATCOMC__ < 1050
/* In 10.0a keep the centered row in EDX and its X in EBX. This
 * preserves the renderer's extent before the shared menu exits. */
#define CENTER_ENTRY(v) right_entry(v)
#define CENTER_X(v) right_edge(v)
#else
#define CENTER_ENTRY(v) (v)
#define CENTER_X(v) (v)
#endif
#else
#define INITIAL_Y(v) (v)
#define ROW_KIND(v) height_kind(v)
#define PAUSE_ROWS(v) rows_in_esi(v)
#define CENTER_ENTRY(v) entry_in_eax(v)
#define CENTER_X(v) center_x(v)
#endif

#if defined(PASS_RETURN) || defined(PASS_SLIDER)
#define VISIBLE_ROW(v) (v)
#else
#define VISIBLE_ROW(v) entry_in_eax(v)
#endif

#ifdef PASS_SWITCH
#define CAPTION_ROWS(v) row_address(v)
#else
#define CAPTION_ROWS(v) (v)
#endif
#ifdef PASS_TOGGLE
#define SLIDER_LIMIT(v) slider_limit(v)
#else
#define SLIDER_LIMIT(v) (v)
#endif

void RENDER_MENU(long selected, short count, short heading_tile,
                 const void *context, MenuRecord **rows)
{
    MenuRenderFrame frame;
    long heading_y, y, total_height;

    switch ((unsigned short)heading_tile) {
    case 0x820:
    case 0x874:
    case 0x875:
        heading_y = render_y(75);
        break;
    default:
        heading_y = render_y(0);
        break;
    }
    if (heading_tile != 0)
        DRAW_MENU_TILE(0, heading_y, 65536L, heading_tile, 0, 0x92);

    if ((long)heading_tile == 0x820) {
        MenuRecord **title_rows = title_rows_in_edx(rows);
        short title_tile = 0x822;
        if (title_rows == options_entries)
            title_tile = 0x823;
        else if (title_rows == difficulty_entries)
            title_tile = 0x82f;
        else if (title_rows == demo_entries)
            title_tile = 0x82e;
        else if (title_rows == help_entries)
            title_tile = 0x830;
        else if (title_rows == confirm_entries)
            title_tile = 0x832;
        else if (title_rows == controller_entries || title_rows == mouse_entries ||
                 title_rows == mouse_button_entries)
            title_tile = 0x833;
        DRAW_MENU_TILE(0, 75, 65536L, title_tile, 0, 0x92);
    }

    /* The reference computes this height, then uses fixed offsets below. */
    total_height = 0;
#if defined(PASS_SWITCH)
    for (frame.index = 0; check_count(count) > active_index(frame.index); ++frame.index) {
#elif defined(PASS_LOOP)
    for (frame.index = 0; active_index(frame.index) < count; ++frame.index) {
#else
    for (frame.index = 0; frame.index < count; ++frame.index) {
#endif
        MenuRecord *entry = rows[frame.index];
#ifndef PASS_RETURN
        entry = entry_in_eax(entry);
#endif
        if (entry->enabled) {
            if (ROW_KIND(entry->kind) == MENU_SLIDER)
                total_height = (long)((unsigned long)total_height + 2UL * (unsigned long)menu_row_height[entry->marker_scale]);
            else
                total_height = (long)((unsigned long)total_height + (unsigned long)menu_row_height[entry->marker_scale]);
        }
    }
    measured_height(total_height);

    if (rows[0]->marker_scale == 0) {
        y = INITIAL_Y(0);
    } else if (rows == audio_entries) {
#ifdef PASS_FOCUS
        y = render_y(16);
#else
        y = INITIAL_Y(16);
#endif
    } else if (rows == limits_entries) {
        y = INITIAL_Y(16);
    } else if (rows == help_extra_entries) {
        y = INITIAL_Y((long)(200UL - 3UL * (unsigned long)menu_row_height[1] - (unsigned long)(menu_row_height[1] >> 2)));
    } else if (rows == key_confirm_entries) {
        y = INITIAL_Y((long)(200UL - 2UL * (unsigned long)menu_row_height[1] - (unsigned long)(menu_row_height[1] >> 2)));
    } else {
        y = INITIAL_Y(100);
    }
    menu_first_row_y = y;

    for (frame.index = 0; frame.index < count; ++frame.index) {
        long x, step;
        unsigned length;
        MenuRecord *entry;
        const unsigned char *caption;
#ifdef PASS_SLIDER
        MenuRecord **bar;
#endif

        frame.shade = 8;
#ifdef PASS_SLIDER
        if (selected == focus_index(frame.index))
#else
        if (selected == frame.index)
#endif
            frame.shade = -1;
        entry = VISIBLE_ROW(rows[frame.index]);
        if (!entry->enabled)
            continue;

        if (entry->marker_scale != 0)
            entry->y = (short)y;
        caption = CAPTION_ROWS(rows)[frame.index]->text.caption;
        if ((long)editing_save_slot_name == 1L && selected == frame.index && menu_color_frame >= 2)
            DRAW_MENU_TILE(164, (unsigned long)y - 2UL, 16384L, 0x2a2, -32, 0x12);

        frame.dispatch_slot = &rows[frame.index];
        entry = entry_in_eax(*frame.dispatch_slot);
        switch (entry->kind) {
        default:
        case MENU_PLAIN:
            frame.plain_slot = &rows[frame.index];
            entry = *frame.plain_slot;
            if (entry->marker_scale == 0) {
                draw_menu_text(entry->x, entry->y, frame.shade, caption, entry->marker_scale);
            } else {
                length = caption_length(caption);
                entry = *frame.plain_slot;
                x = CENTRED_X(length, entry->marker_scale);
                draw_menu_text(x, y, frame.shade, caption, entry->marker_scale);
                if (PAUSE_ROWS(rows) == pause_entries) {
#if defined(PASS_LOOP) || defined(PASS_SLIDER)
                    step = pause_step(menu_plain_row_height[(*frame.plain_slot)->marker_scale]);
#else
                    step = menu_plain_row_height[(*frame.plain_slot)->marker_scale];
#endif
                    /* The pause menu closes up one eighth of each line. */
#if defined(PASS_SLIDER)
                    y = (long)((unsigned long)y + (unsigned long)(step - (step >> 3)));
#elif defined(PASS_LOOP)
                    y = (long)(((unsigned long)y + (unsigned long)step) - (unsigned long)(step >> 3));
#else
                    y = (long)((unsigned long)y + (unsigned long)step);
                    y = (long)((unsigned long)y - (unsigned long)(step >> 3));
#endif
                } else {
                    y = (long)((unsigned long)y + (unsigned long)menu_plain_row_height[(*frame.plain_slot)->marker_scale]);
                }
            }
            continue;

        case MENU_CENTERED:
        case MENU_CENTERED_ALT:
#ifdef PASS_FOCUS
            length = center_length(caption_length(caption));
#else
            length = caption_length(caption);
#endif
            frame.right_slot = &rows[frame.index];
            entry = CENTER_ENTRY(*frame.right_slot);
            x = CENTRED_X(length, entry->marker_scale);
            x = CENTER_X(x);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.right_slot)->marker_scale);
            y = (long)((unsigned long)y + (unsigned long)menu_row_height[(*frame.right_slot)->marker_scale]);
            continue;

        case MENU_LEFT:
            x = (long)(32UL + (unsigned long)small_text_character_widths[entry->marker_scale]);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->marker_scale);
            y = (long)((unsigned long)y + (unsigned long)menu_row_height[(*frame.dispatch_slot)->marker_scale]);
            continue;

        case MENU_SLIDER:
            length = caption_length(caption);
            entry = *frame.dispatch_slot;
            x = CENTRED_X(length, entry->marker_scale);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->marker_scale);

#ifdef PASS_FOCUS
            step = bar_step(menu_row_height[(*frame.dispatch_slot)->marker_scale]);
#else
            step = menu_row_height[(*frame.dispatch_slot)->marker_scale];
#endif
            x = 160 - ((long)tilesizx[0x876] >> 1);
            y = (long)((unsigned long)y + (unsigned long)step);
#ifdef PASS_SLIDER
            bar = frame.dispatch_slot;
#endif
            DRAW_MENU_TILE(x, y, 65536L, 0x876, 0, 0x12);
#ifdef PASS_SLIDER
            if ((*bar)->detail.slider.limit != 0) {
                long spacing = ((long)tilesizx[0x876] - 8) / (*bar)->detail.slider.limit;
                x = (long)((unsigned long)x +
                           (unsigned long)spacing * (unsigned long)(*bar)->detail.slider.value);
            }
#else
            entry = *frame.dispatch_slot;
            if (entry->detail.slider.limit != 0) {
                long spacing = ((long)tilesizx[0x876] - 8) / SLIDER_LIMIT(entry->detail.slider.limit);
                x = (long)((unsigned long)x +
                           (unsigned long)spacing * (unsigned long)entry->detail.slider.value);
            }
#endif
            /* Slide the handle three pixels right and one down. The switch
             * pass adds one pixel after scaling to 16.16 screen coordinates. */
#ifdef PASS_SWITCH
            rotatesprite(FIXED((unsigned long)x + 3), (long)((unsigned long)FIXED(y) + 65536UL),
                         65536L, 0, 0x877, 0, 0, 0x12, 0, 0,
                         (long)((unsigned long)presentation_width - 1UL),
                         (long)((unsigned long)presentation_height - 1UL));
#else
            DRAW_MENU_TILE((unsigned long)x + 3, (unsigned long)y + 1UL, 65536L, 0x877, 0, 0x12);
#endif
#ifdef PASS_FOCUS
            y = (long)((unsigned long)y + (unsigned long)menu_row_height[rows_in_esi(rows)[frame.index]->marker_scale]);
#else
            y = (long)((unsigned long)y + (unsigned long)menu_row_height[rows[frame.index]->marker_scale]);
#endif
            continue;

        case MENU_RIGHT:
#ifdef PASS_SWITCH
            length = right_width(caption_length(caption));
            entry = right_entry(*right_slot(frame.dispatch_slot));
            x = (long)((unsigned long)right_edge(320UL - length *
                       (unsigned long)small_text_character_widths[entry->marker_scale])
                    - (unsigned long)small_text_character_widths[entry->marker_scale]);
#else
            length = caption_length(caption);
            entry = *frame.dispatch_slot;
            x = (long)(320UL - length * (unsigned long)small_text_character_widths[entry->marker_scale]
                    - (unsigned long)small_text_character_widths[entry->marker_scale]);
#endif
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->marker_scale);
            y = (long)((unsigned long)y + (unsigned long)menu_row_height[(*frame.dispatch_slot)->marker_scale]);
            continue;

        case MENU_TOGGLE:
            frame.right_margin = 128;
            x = (long)(32UL + (unsigned long)small_text_character_widths[entry->marker_scale]);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->marker_scale);

#ifdef PASS_FOCUS
            entry = entry_in_eax(*frame.dispatch_slot);
#else
            entry = *frame.dispatch_slot;
#endif
            caption = entry->detail.slider.value != 0 ? menu_on_caption : menu_off_caption;
            frame.right_slot = &rows[frame.index];
            step = (*frame.right_slot)->marker_scale;
            length = caption_length(caption);
            entry = *frame.right_slot;
            x = (long)((unsigned long)frame.right_margin + 160UL
                - length * (unsigned long)small_text_character_widths[step]
                - (unsigned long)small_text_character_widths[entry->marker_scale]);
            draw_menu_text(x, y, frame.shade, caption, entry->marker_scale);
            y = (long)((unsigned long)y + (unsigned long)menu_row_height[(*frame.right_slot)->marker_scale]);
            continue;
        }
    }
}
