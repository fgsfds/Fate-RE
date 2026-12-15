enum { VIDEO_WIDTH = 320, VIDEO_HEIGHT = 200 };

struct ResolutionIndices {
    short width;
    short height;
};
typedef char CheckVideoResolutionPair[sizeof(struct ResolutionIndices)==4 ? 1 : -1];

extern const short chain_mode_widths[3], chain_mode_heights[3];
extern const struct ResolutionIndices chain_resolution_indices[3];
extern const short vesa_mode_widths[2], vesa_mode_heights[2];
extern const struct ResolutionIndices vesa_resolution_indices[2];
extern const char *video_mode_names[6];
extern long text_mode, text_width, text_height;
extern short selected_resolution, resolution_count;

extern const char video_switch_hint[], video_enter_hint[], video_escape_hint[];
extern const char video_default_format[], video_arrow_hint[];
extern const char video_mode_hint[], video_resolution_hint[];

extern short set_cursor_enabled(short);
#pragma aux set_cursor_enabled modify exact [eax];
extern void set_text_window(short, short, short, short);
#pragma aux set_text_window modify exact [eax edx ebx ecx];
extern long set_background_color(long);
#pragma aux set_background_color modify exact [eax];
extern short set_text_color(short);
#pragma aux set_text_color modify exact [eax];
extern void clear_screen(short);
#pragma aux clear_screen modify exact [eax];
extern void print_video_text_at(short, short, const char *, ...);
#pragma aux print_video_text_at parm caller [] modify exact [eax];
extern void prompt_video_settings(short);
#pragma aux prompt_video_settings modify exact [eax];
extern int getch(void);
#pragma aux getch modify exact [eax];

/* Materialize the Boolean as an int in EAX before passing its low word. */
extern int video_boolean_in_eax(int);
#pragma aux video_boolean_in_eax = "" parm [eax] value [eax] modify exact [];

/* These empty constraints only fix Watcom's register choices. The height
 * and width constants have different live ranges on the two arrow paths.
 */
extern void keep_default_dimensions(long height, long width);
#pragma aux keep_default_dimensions = parm [ebx] [edx] modify exact [];
extern long width_in_edx(long);
#pragma aux width_in_edx = parm [edx] value [edx] modify exact [];
extern long value_in_eax(long);
#pragma aux value_in_eax = parm [eax] value [eax] modify exact [];
extern long next_mode_in_ecx(long);
#pragma aux next_mode_in_ecx = parm [ecx] value [ecx] modify exact [];

void apply_video_mode(void);
#pragma aux apply_video_mode modify exact [eax];

void apply_video_mode(void)
{
    /* Watcom narrows to the low word and sign-extends it on promotion.
     * Escape restores these snapshots even though the live globals are longs.
     */
    short saved_mode;
    short saved_height;
    short saved_width;
    unsigned int choosing_resolution = 0;
    int pending = 1;
    unsigned int key;
    unsigned long mode;
    long width, height;
    int resolution;

    saved_mode = (short)text_mode;
    saved_width = (short)text_width;
    saved_height = (short)text_height;

    set_cursor_enabled(0);
    set_text_window(3, 1, 25, 80);
    set_background_color(0);
    clear_screen(2);
    print_video_text_at(-1, 10, video_switch_hint);
    print_video_text_at(-1, 19, video_enter_hint);
    print_video_text_at(-1, 20, video_escape_hint);
    print_video_text_at(-1, 21, video_default_format,
                        video_mode_names[saved_mode], (int)saved_width, (int)saved_height);

    do {
        set_background_color(0);
        set_text_color(11);
        switch (choosing_resolution) {
        case 0: {
            set_text_color(10);
            print_video_text_at(-1, 1, video_arrow_hint);
            print_video_text_at(-1, 2, video_mode_hint);
        }
            break;
        case 1: {
            set_text_color(13);
            print_video_text_at(-1, 1, video_arrow_hint);
            print_video_text_at(-1, 2, video_resolution_hint);
        }
            break;
        }
        prompt_video_settings((short)video_boolean_in_eax(!choosing_resolution));

        key = (unsigned int)getch();
        switch (key) {
        case 0:
            key = (unsigned int)getch();
            switch (key) {
            case 0x4b:
                if (choosing_resolution == 1)
                    choosing_resolution = 0;
                break;
            case 0x4d:
                if (choosing_resolution == 0)
                    choosing_resolution = 1;
                break;
            case 0x50:
                switch (choosing_resolution) {
                case 0: {
                    text_mode = next_mode_in_ecx((long)((unsigned long)text_mode + 1UL));
                    if (text_mode >= 6)
                        text_mode = value_in_eax(0);
                }
                    break;
                case 1: {
                    selected_resolution = (short)(selected_resolution + 1);
                    if (selected_resolution >= resolution_count)
                        selected_resolution = (short)(resolution_count - 1);
                    mode = text_mode;
                    switch (mode) {
                    case 0:
                    chain_dimensions:
                        resolution = selected_resolution;
                        width = chain_mode_widths[chain_resolution_indices[resolution].width];
                        height = chain_mode_heights[chain_resolution_indices[resolution].height];
                    store_dimensions:
                        text_width = width_in_edx(width);
                        goto store_height;
                    case 1:
                    vesa_dimensions:
                        resolution = selected_resolution;
                        width = vesa_mode_widths[vesa_resolution_indices[resolution].width];
                        height = vesa_mode_heights[vesa_resolution_indices[resolution].height];
                        goto store_dimensions;
                    case 2:
                    case 3:
                    case 4:
                    case 5:
                        keep_default_dimensions(VIDEO_HEIGHT, VIDEO_WIDTH);
                        text_width = VIDEO_WIDTH;
                        text_height = VIDEO_HEIGHT;
                        break;
                    }
                }
                    break;
                }
                break;
            case 0x48:
                switch (choosing_resolution) {
                case 0: {
                    text_mode = (long)((unsigned long)text_mode - 1UL);
                    if (text_mode < 0)
                        text_mode = 5;
                }
                    break;
                case 1: {
                    selected_resolution = (short)(selected_resolution - 1);
                    if (selected_resolution < 0)
                        selected_resolution = 0;
                    mode = text_mode;
                    switch (mode) {
                    case 0:
                        goto chain_dimensions;
                    case 1:
                        goto vesa_dimensions;
                    case 2:
                    case 3:
                    case 4:
                    case 5:
                    restore_default_dimensions:
                        text_width = VIDEO_WIDTH;
                        text_height = VIDEO_HEIGHT;
                        goto next_frame;
                    }
                }
                    break;
                }
                break;
            }
            break;
        case 9:
            choosing_resolution ^= 1;
            break;
        case 13:
            mode = text_mode;
            pending = 0;
            switch (mode) {
            case 0:
                goto chain_dimensions;
            case 1:
                goto vesa_dimensions;
            case 2:
            case 3:
            case 4:
            case 5:
                goto restore_default_dimensions;
            }
            break;
        case 27:
            text_mode = saved_mode;
            text_width = saved_width;
            height = value_in_eax(saved_height);
            pending = 0;
        store_height:
            text_height = height;
            break;
        }
        goto next_frame;

    next_frame:
        ;
    } while (pending);

    set_background_color(0);
    set_text_color(14);
    clear_screen(2);
}

/* The parser returns through the restore sequence at the end of the menu.
 * Keeping help between them preserves the original displacement.
 */
#ifdef FATE_DOS_SHORT_NAMES
#include "cmdhelp.c"
#include "launch.c"
#else
#include "command_line_help.c"
#include "parse_startup_arguments.c"
#endif
