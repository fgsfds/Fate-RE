/* Watcom places five switch tables in this unit and shares the menu
 * epilogue with the command-line parser. Keep the functions in this order. */
#include "viddefs.h"

enum { VIDEO_WIDTH = 320, VIDEO_HEIGHT = 200 };
union DefaultResolution {
    unsigned long mode_index;
    struct ResolutionIndices indices;
};

extern short chain_mode_widths[3], chain_mode_heights[3];
extern struct ResolutionIndices chain_resolution_indices[3];
extern short vesa_mode_widths[2], vesa_mode_heights[2];
extern struct ResolutionIndices vesa_resolution_indices[2];
extern const char *video_mode_names[6];
extern long text_mode, text_width, text_height;
extern short selected_resolution, resolution_count;
extern const char video_settings_border[], video_settings_mode_format[], video_settings_separator[];
extern const char video_resolution_header[], video_resolution_blank[];
extern const char video_resolution_row[], video_resolution_footer[];
extern const char video_mode_format[], video_size_format[], video_settings_instructions[];
extern const char video_newline[];
extern const char video_switch_hint[], video_enter_hint[], video_escape_hint[];
extern const char video_default_format[], video_arrow_hint[];
extern const char video_mode_hint[], video_resolution_hint[];

extern short set_cursor_enabled(short);
#pragma aux set_cursor_enabled modify exact [eax];
extern short get_text_color(void);
#pragma aux get_text_color modify exact [eax];
extern int getch(void);
#pragma aux getch modify exact [eax];

#ifdef FATE_DOS_SHORT_NAMES
#include "vidtext.c"
#include "vidparse.c"
#include "vidprmpt.c"
#include "applyvid.c"
#else
#include "video_text.c"
#include "parse_video_mode.c"
#include "prompt_video_mode.c"
#include "apply_video_mode.c"
#endif
