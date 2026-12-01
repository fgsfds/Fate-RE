struct ResolutionIndices {
    short width;
    short height;
};

union DefaultResolution {
    unsigned long mode_index;
    struct ResolutionIndices indices;
};

/* This initialized record is in CODE at a two-byte-aligned address. */
#pragma pack(push, 2)
struct VideoModeDefault {
    unsigned long mode_index;
    short width;
    short height;
};
#pragma pack(pop)

extern const volatile struct VideoModeDefault video_mode_default;
extern const short chain_mode_widths[3], chain_mode_heights[3];
extern const struct ResolutionIndices chain_resolution_indices[3];
extern const short vesa_mode_widths[2], vesa_mode_heights[2];
extern const struct ResolutionIndices vesa_resolution_indices[2];
extern const char *video_mode_names[6];
extern long text_mode, text_width, text_height;
extern short selected_resolution, resolution_count;

extern const char video_resolution_header[], video_resolution_blank[];
extern const char video_resolution_row[], video_resolution_footer[];

extern long set_background_color(long color);
#pragma aux set_background_color modify exact [eax];
extern short set_text_color(short color);
#pragma aux set_text_color modify exact [eax];
extern short get_text_color(void);
#pragma aux get_text_color modify exact [eax];
extern void print_video_text_at(short column, short row, const char *format, ...);
#pragma aux print_video_text_at parm caller [] modify exact [eax];

extern long keep_in_eax(long value);
#pragma aux keep_in_eax = "" parm [eax] value [eax] modify exact [];

/* Preserve the input short while constraining its register to CX. */
extern short brightness_in_cx(short value);
#pragma aux brightness_in_cx = "" parm [cx] value [cx] modify exact [];

void prompt_video_mode(short mode, short bright);
#pragma aux prompt_video_mode modify exact [eax edx];

void prompt_video_mode(short mode, short bright)
{
    union DefaultResolution default_resolution;
    short default_height, default_width;
    const struct ResolutionIndices *resolutions;
    const short *widths, *heights;
    short index, first, end, row;

    bright = brightness_in_cx(bright);

    default_resolution.mode_index = video_mode_default.mode_index;
    default_width = video_mode_default.width;
    default_height = video_mode_default.height;

    switch ((unsigned short)mode) {
    case 0:
        resolutions = chain_resolution_indices;
        widths = chain_mode_widths;
        heights = chain_mode_heights;
        resolution_count = 3;
        break;
    case 1:
        resolutions = vesa_resolution_indices;
        widths = vesa_mode_widths;
        heights = vesa_mode_heights;
        resolution_count = 2;
        break;
    case 2:
    case 3:
    case 4:
    case 5:
        /* Watcom little-endian overlay of the default record's first dword.
         * Both indices are zero in this singleton resolution table.
         */
        resolutions = &default_resolution.indices;
        widths = &default_width;
        heights = &default_height;
        resolution_count = 1;
        break;
    default:
        /* The caller only supplies mode indices 0 through 5. */
        return;
    }

    if (selected_resolution >= resolution_count)
        selected_resolution = resolution_count - 1;

    index = 0;
    goto check_resolution;
    do {
        short width = widths[resolutions[index].width];
        short height = heights[resolutions[index].height];

        if (width == text_width && height == text_height)
            selected_resolution = index;
        ++index;
    check_resolution:
        ;
    } while (index < resolution_count);

    first = (short)(selected_resolution - 5);
    if (first < 0)
        first = 0;
    end = (short)(first + 11);

    set_background_color(bright ? 11 : 3);
    set_text_color(0);
    print_video_text_at(47, 5, video_resolution_header, video_mode_names[text_mode]);
    set_background_color(1);
    set_text_color(bright ? 11 : 3);

    index = first;
    goto check_row;
    while (1) {
        if (index >= resolution_count) {
            print_video_text_at(47, row, video_resolution_blank);
        } else {
            if (index == selected_resolution) {
                set_background_color(bright ? 7 : 1);
                set_text_color(15);
            }
            print_video_text_at(47, (short)(index + 6 - first), video_resolution_row,
                                (int)widths[resolutions[index].width],
                                (int)heights[resolutions[index].height]);
            if (keep_in_eax(get_text_color()) == 15) {
                set_background_color(1);
                set_text_color(bright ? 11 : 3);
            }
        }
        ++index;
    check_row:
        row = (short)(index + 6 - first);
        if (index >= end)
            break;
    }
    print_video_text_at(47, row, video_resolution_footer);
}
