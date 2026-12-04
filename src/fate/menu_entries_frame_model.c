/* Draw the heading art and each enabled row of a menu.
 * Watcom 386 uses 32-bit longs and pointers, signed arithmetic right shifts,
 * and low-bit truncation for the explicit integer conversions below. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value;
    long limit;
    short x;
    short y;
    short font;
} MenuEntry;
#pragma pack(pop)

enum {
    MENU_PLAIN = 0,
    MENU_TOGGLE = 1,
    MENU_SLIDER = 2,
    MENU_CENTERED = 3,
    MENU_CENTERED_ALT = 4,
    MENU_LEFT = 5,
    MENU_RIGHT = 6
};

extern MenuEntry *options_entries[], *difficulty_entries[], *demo_entries[];
extern MenuEntry *help_entries[], *confirm_entries[], *controller_entries[];
extern MenuEntry *mouse_entries[], *mouse_button_entries[], *audio_entries[];
extern MenuEntry *limits_entries[], *help_extra_entries[], *key_confirm_entries[];
extern MenuEntry *pause_entries[];
extern const unsigned char menu_on_caption[], menu_off_caption[];
extern unsigned char editing_save_slot_name;
extern long menu_color_frame, menu_first_row_y;
extern long presentation_width, presentation_height;
extern long small_text_character_widths[3];
extern long menu_row_height[3], menu_plain_row_height[3];
extern short tilesizx[];

/* Keep the original render position and measurement accumulator in their
 * live registers at the points where Watcom schedules the drawing passes. */
extern long render_y(long);
#pragma aux render_y = "" parm [edi] value [edi] modify exact [];
extern void measured_height(long);
#pragma aux measured_height = "" parm [esi] modify exact [];
extern MenuEntry **title_rows_in_edx(MenuEntry **);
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

/* Copy actual inputs into one ordinary, addressable local frame.
 * The unused words model the owner's distance to its stack argument. */
typedef struct Local52 {
    short count;
    unsigned short count_padding;
    long selected;
    MenuEntry **right_slot;
    long right_margin;
    MenuEntry **plain_slot;
    long shade;
    MenuEntry **dispatch_slot;
    long index;
    unsigned long reserved[4];
    MenuEntry **rows;
} Local52;
typedef char Local52_size_is_52[(sizeof(Local52) == 52) ? 1 : -1];

/* A real address input in EAX, with no code, output or register clobbers. */
extern void local52_address(Local52 *);
#pragma aux local52_address = "" parm [eax] modify exact [];

void menu_local52(long selected, short count, short heading_tile,
                       const void *context, MenuEntry **rows);
#pragma aux menu_local52 parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void menu_local52(long selected, short count, short heading_tile,
                       const void *context, MenuEntry **rows)
{
    Local52 frame;
    long heading_y, y, total_height;

    frame.count = count;
    frame.selected = selected;
    frame.rows = rows;
    local52_address(&frame);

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
        MenuEntry **title_rows = title_rows_in_edx(frame.rows);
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
    for (frame.index = 0; frame.index < frame.count; ++frame.index) {
        MenuEntry *entry = frame.rows[frame.index];
        if (entry->flags) {
            if (entry->type == MENU_SLIDER)
                total_height = (long)((unsigned long)total_height + 2UL * (unsigned long)menu_row_height[entry->font]);
            else
                total_height = (long)((unsigned long)total_height + (unsigned long)menu_row_height[entry->font]);
        }
    }
    measured_height(total_height);

    if (frame.rows[0]->font == 0) {
        y = render_y(0);
    } else if (frame.rows == audio_entries || frame.rows == limits_entries) {
        y = render_y(16);
    } else if (frame.rows == help_extra_entries) {
        y = render_y((long)(200UL - 3UL * (unsigned long)menu_row_height[1] - (unsigned long)(menu_row_height[1] >> 2)));
    } else if (frame.rows == key_confirm_entries) {
        y = render_y((long)(200UL - 2UL * (unsigned long)menu_row_height[1] - (unsigned long)(menu_row_height[1] >> 2)));
    } else {
        y = render_y(100);
    }
    menu_first_row_y = y;

    for (frame.index = 0; frame.index < frame.count; ++frame.index) {
        long x, step;
        unsigned length;
        MenuEntry *entry;
        const unsigned char *caption;

        frame.shade = 8;
        if (frame.selected == frame.index)
            frame.shade = -1;
        entry = frame.rows[frame.index];
        if (!entry->flags)
            continue;

        if (entry->font != 0)
            entry->y = (short)y;
        caption = entry->caption;
        if (editing_save_slot_name == 1 && frame.selected == frame.index && menu_color_frame >= 2)
            DRAW_MENU_TILE(164, (unsigned long)y - 2UL, 16384L, 0x2a2, -32, 0x12);

        frame.dispatch_slot = &frame.rows[frame.index];
        entry = *frame.dispatch_slot;
        switch (entry->type) {
        default:
        case MENU_PLAIN:
            frame.plain_slot = &frame.rows[frame.index];
            entry = *frame.plain_slot;
            if (entry->font == 0) {
                draw_menu_text(entry->x, entry->y, frame.shade, caption, 0);
            } else {
                length = caption_length(caption);
                entry = *frame.plain_slot;
                x = CENTRED_X(length, entry->font);
                draw_menu_text(x, y, frame.shade, caption, entry->font);
                step = menu_plain_row_height[(*frame.plain_slot)->font];
                y = render_y((long)((unsigned long)y + (unsigned long)step));
                if (frame.rows == pause_entries)
                    y = render_y((long)((unsigned long)y - (unsigned long)(step >> 3)));
            }
            continue;

        case MENU_CENTERED:
        case MENU_CENTERED_ALT:
            length = caption_length(caption);
            frame.right_slot = &frame.rows[frame.index];
            entry = *frame.right_slot;
            x = CENTRED_X(length, entry->font);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.right_slot)->font);
            goto advance_right_slot;

        case MENU_LEFT:
            x = (long)(32UL + (unsigned long)small_text_character_widths[entry->font]);
            goto draw_aligned;

        case MENU_RIGHT:
            length = caption_length(caption);
            entry = *frame.dispatch_slot;
            x = (long)(320UL - length * (unsigned long)small_text_character_widths[entry->font]
                    - (unsigned long)small_text_character_widths[entry->font]);
        draw_aligned:
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->font);
            break;

        case MENU_SLIDER:
            length = caption_length(caption);
            entry = *frame.dispatch_slot;
            x = CENTRED_X(length, entry->font);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->font);

            step = menu_row_height[(*frame.dispatch_slot)->font];
            x = 160 - ((long)tilesizx[0x876] >> 1);
            y = render_y((long)((unsigned long)y + (unsigned long)step));
            DRAW_MENU_TILE(x, y, 65536L, 0x876, 0, 0x12);
            entry = *frame.dispatch_slot;
            if (entry->limit != 0) {
                long spacing = ((long)tilesizx[0x876] - 8) / entry->limit;
                x = (long)((unsigned long)x +
                           (unsigned long)spacing * (unsigned long)entry->value);
            }
            DRAW_MENU_TILE((unsigned long)x + 3, (unsigned long)y + 1UL, 65536L, 0x877, 0, 0x12);
            y = render_y((long)((unsigned long)y + (unsigned long)menu_row_height[frame.rows[frame.index]->font]));
            continue;

        case MENU_TOGGLE:
            frame.right_margin = 128;
            x = (long)(32UL + (unsigned long)small_text_character_widths[entry->font]);
            entry->x = (short)x;
            draw_menu_text(x, y, frame.shade, caption, (*frame.dispatch_slot)->font);

            entry = *frame.dispatch_slot;
            caption = entry->value != 0 ? menu_on_caption : menu_off_caption;
            frame.right_slot = &frame.rows[frame.index];
            step = (*frame.right_slot)->font;
            length = caption_length(caption);
            entry = *frame.right_slot;
            x = (long)((unsigned long)frame.right_margin + 160UL
                - length * (unsigned long)small_text_character_widths[step]
                - (unsigned long)small_text_character_widths[entry->font]);
            draw_menu_text(x, y, frame.shade, caption, entry->font);
        advance_right_slot:
            y = render_y((long)((unsigned long)y + (unsigned long)menu_row_height[(*frame.right_slot)->font]));
            continue;
        }
        y = render_y((long)((unsigned long)y + (unsigned long)menu_row_height[(*frame.dispatch_slot)->font]));
    }
}
