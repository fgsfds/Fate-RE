extern const volatile unsigned char character_types[];
extern const long small_text_character_widths[];
extern long window_bottom, window_top, window_right, window_left;

extern unsigned status_strlen(const unsigned char *);
#pragma aux status_strlen "strlen_" modify exact [eax];
extern void rotatesprite(long, long, long, short, short, signed char, unsigned char,
                         unsigned char, long, long, long, long);
#pragma aux rotatesprite modify exact [eax ebx ecx edx];

/* Preserve the byte-sized alpha mask and the incoming text register. */
extern unsigned char keep_alpha_mask(unsigned char);
#pragma aux keep_alpha_mask = parm [cl] value [cl] modify exact [];

extern const unsigned char *keep_small_text(const unsigned char *);
#pragma aux keep_small_text = parm [ecx] value [ecx] modify exact [];

void draw_small_tile_text(long x, long y, long shade, const unsigned char *text, int spacing);
#pragma aux draw_small_tile_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void draw_small_tile_text(long x, long y, long shade, const unsigned char *text, int spacing)
{
    /* The text pointer is reloaded for each character. */
    struct {
        long y;
        long length;
        long shade;
    } saved;
    const unsigned char * volatile row_text;
    int index;

    saved.y = y;
    saved.shade = shade;
    row_text = text;
    saved.length = status_strlen(keep_small_text(text));

    for (index = 0; index < saved.length; ++index) {
        const unsigned char *character = row_text + index;
        unsigned long tile = 0;
        unsigned char type_index = *character + 1;
        unsigned alpha = keep_alpha_mask(character_types[type_index] & 0xc0);
        if (alpha) {
            tile = *character + 0x7c4;
        } else {
            unsigned digit = character_types[type_index] & 0x20;
            if (digit) {
                tile = *character + 0x7c9;
            } else {
                x += small_text_character_widths[spacing];
            }
        }

        if (tile != 0) {
            rotatesprite((unsigned long)x << 16, (unsigned long)saved.y << 16, 65536L,
                         0, tile, saved.shade, 0, 0x92,
                         window_left, window_top, window_right, window_bottom);
            x += small_text_character_widths[spacing];
        }
    }
}
