struct ResolutionIndices {
    short width;
    short height;
};
typedef char CheckVideoResolutionPair[sizeof(struct ResolutionIndices)==4 ? 1 : -1];

extern const short apply_video_chain_mode_widths[3], apply_video_chain_mode_heights[3];
extern const struct ResolutionIndices apply_video_chain_resolution_indices[3];
extern const short apply_video_vesa_mode_widths[2], apply_video_vesa_mode_heights[2];
extern const struct ResolutionIndices apply_video_vesa_resolution_indices[2];
extern const char *apply_video_video_mode_names[6];
extern long apply_video_text_mode, apply_video_text_width, apply_video_text_height;
extern short apply_video_selected_resolution, apply_video_resolution_count;

extern const char apply_video_video_switch_hint[], apply_video_video_enter_hint[], apply_video_video_escape_hint[];
extern const char apply_video_video_default_format[], apply_video_video_arrow_hint[];
extern const char apply_video_video_mode_hint[], apply_video_video_resolution_hint[];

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

void apply_video_mode(void);
#pragma aux apply_video_mode modify exact [eax];

void apply_video_mode(void)
{
    /* Watcom narrows to the low word and sign-extends it on promotion.
     * Escape restores these snapshots even though the live globals are longs.
     */
    short saved_width;
    short saved_mode;
    short saved_height;
    unsigned int choosing_resolution = 0;
    int pending = 1;
    unsigned int key;
    unsigned long mode;
    long width, height;
    short resolution;

    saved_mode = (short)apply_video_text_mode;
    saved_width = (short)apply_video_text_width;
    saved_height = (short)apply_video_text_height;

    set_cursor_enabled(0);
    set_text_window(3, 1, 25, 80);
    set_background_color(0);
    clear_screen(2);
    print_video_text_at(-1, 10, apply_video_video_switch_hint);
    print_video_text_at(-1, 19, apply_video_video_enter_hint);
    print_video_text_at(-1, 20, apply_video_video_escape_hint);
    print_video_text_at(-1, 21, apply_video_video_default_format,
                        apply_video_video_mode_names[saved_mode], (int)saved_width, (int)saved_height);

    do {
        set_background_color(0);
        set_text_color(11);
        switch (choosing_resolution) {
        case 0: {
            set_text_color(10);
            print_video_text_at(-1, 1, apply_video_video_arrow_hint);
            print_video_text_at(-1, 2, apply_video_video_mode_hint);
        }
            break;
        case 1: {
            set_text_color(13);
            print_video_text_at(-1, 1, apply_video_video_arrow_hint);
            print_video_text_at(-1, 2, apply_video_video_resolution_hint);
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
                    apply_video_text_mode = (long)((unsigned long)apply_video_text_mode + 1UL);
                    if (apply_video_text_mode >= 6)
                        apply_video_text_mode = 0;
                }
                    break;
                case 1: {
                    apply_video_selected_resolution = (short)(apply_video_selected_resolution + 1);
                    if (apply_video_selected_resolution >= apply_video_resolution_count)
                        apply_video_selected_resolution = (short)(apply_video_resolution_count - 1);
                    mode = apply_video_text_mode;
                    switch (mode) {
                    case 0:
                    chain_dimensions:
                        resolution = apply_video_selected_resolution;
                        width = apply_video_chain_mode_widths[apply_video_chain_resolution_indices[resolution].width];
                        height = apply_video_chain_mode_heights[apply_video_chain_resolution_indices[resolution].height];
                    store_dimensions:
                        apply_video_text_width = width;
                        goto store_height;
                    case 1:
                    vesa_dimensions:
                        resolution = apply_video_selected_resolution;
                        width = apply_video_vesa_mode_widths[apply_video_vesa_resolution_indices[resolution].width];
                        height = apply_video_vesa_mode_heights[apply_video_vesa_resolution_indices[resolution].height];
                        goto store_dimensions;
                    case 2:
                    case 3:
                    case 4:
                    case 5:
                        apply_video_text_width = 320;
                        apply_video_text_height = 200;
                        break;
                    }
                }
                    break;
                }
                break;
            case 0x48:
                switch (choosing_resolution) {
                case 0: {
                    apply_video_text_mode = (long)((unsigned long)apply_video_text_mode - 1UL);
                    if (apply_video_text_mode < 0)
                        apply_video_text_mode = 5;
                }
                    break;
                case 1: {
                    apply_video_selected_resolution = (short)(apply_video_selected_resolution - 1);
                    if (apply_video_selected_resolution < 0)
                        apply_video_selected_resolution = 0;
                    mode = apply_video_text_mode;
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
                        apply_video_text_width = 320;
                        apply_video_text_height = 200;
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
            mode = apply_video_text_mode;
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
            apply_video_text_mode = saved_mode;
            apply_video_text_width = saved_width;
            height = saved_height;
            pending = 0;
        store_height:
            apply_video_text_height = height;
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
