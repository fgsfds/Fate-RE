/* Watcom shares the small-text epilogue with the menu renderer. */
#ifdef FATE_DOS_SHORT_NAMES
#include "drawsml.c"
#else
#include "draw_small_tile_text.c"
#endif

/* Draw menu text with either the palette-font renderer or a shadow pass. */
extern long menu_font_zoom[];
extern long presentation_height, presentation_width;

extern unsigned menu_strlen(const unsigned char *);
#pragma aux menu_strlen "strlen_" modify exact [eax esi];
extern int menu_glyph_tile(unsigned char);
#pragma aux menu_glyph_tile modify exact [eax];
extern int draw_screen_text(long, long, long, long, const unsigned char *, long);
#pragma aux draw_screen_text modify exact [eax ebx ecx edx];

/* Watcom keeps the text in ECX on entry and uses ESI as the character index. */
extern int keep_index(int);
#pragma aux keep_index = parm [esi] value [esi] modify exact [];
extern long width_in_edx(long);
#pragma aux width_in_edx = parm [edx] value [edx] modify exact [];

/* Keep the byte mask in CL and test the zero-extended result. */
extern unsigned alpha_test(unsigned);
#pragma aux alpha_test = parm [ecx] value [ecx] modify exact [];
extern void used_digit(unsigned);
#pragma aux used_digit = parm [ebx] modify exact [];

void draw_menu_text(long x, long y, long shade, const unsigned char *text, int font);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void draw_menu_text(long x, long y, long shade, const unsigned char *text, int font)
{
    long length;
    volatile unsigned char alpha;
    int index;
    const unsigned char *label = text;

    if (font == 2) {
        /* The foreground uses shade 0 for -1 and -1 for every other input. */
        shade = (shade == -1) - 1;
        draw_screen_text(x, y, 0x60, -1, label, 0);
        draw_screen_text(x - 1, y - 1, 0x70, shade, label, 0);
    } else {
        length = menu_strlen(keep_small_text(text));
        for (index = keep_index(0); index < length; index = keep_index(index + 1)) {
            const unsigned char *character = label;
            unsigned long tile = 0;
            character += index;
            if (font == 0) {
                tile = menu_glyph_tile(*character);
            } else {
                unsigned digit;
                unsigned char type_index = *character + 1;
                alpha = keep_alpha_mask(character_types[type_index] & 0xc0);
                if (alpha_test(alpha)) {
                    tile = *character + 0x7c4;
                } else if ((digit = character_types[type_index] & 0x20)) {
                    used_digit(digit);
                    tile = *character + 0x7c9;
                }
            }
            if (tile != 0) {
                rotatesprite((unsigned long)x << 16, (unsigned long)y << 16, menu_font_zoom[font],
                             0, tile, shade, 0, 0x12, 0, 0,
                             presentation_width - 1, presentation_height - 1);
            }
            x += width_in_edx(small_text_character_widths[font]);
        }
    }
}
