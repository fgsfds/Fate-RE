/* Compiler context for a slider row inside draw_menu_entries. The owning
 * stack frame is borrowed and the entry supplies caption in EBP and y in EDI.
 * The aborting continuation consumes the recomputed slot in EAX and y in EDI.
 * Place only verified instruction slices in the original menu body. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)

typedef struct MenuSliderFrame {
    long selected;
    long reserved[2];
    MenuEntry **plain_slot;
    long shade;
    MenuEntry **dispatch_slot;
    long index;
    long saved_registers[3];
    unsigned long return_address;
    MenuEntry **rows;
} MenuSliderFrame;

extern long small_text_character_widths[3], menu_row_height[3];
extern short tilesizx[];
extern long presentation_width, presentation_height;

extern const unsigned char *caption_in_ebp(void);
#pragma aux caption_in_ebp = "" value [ebp] modify exact [];
extern long y_in_edi(void);
#pragma aux y_in_edi = "" value [edi] modify exact [];
extern long hold_y_in_edi(long);
#pragma aux hold_y_in_edi = "" parm [edi] value [edi] modify exact [];
extern MenuEntry *entry_in_eax(MenuEntry *);
#pragma aux entry_in_eax = "" parm [eax] value [eax] modify exact [];
extern MenuEntry **rows_in_esi(MenuEntry **);
#pragma aux rows_in_esi = "" parm [esi] value [esi] modify exact [];
extern long font_in_esi(long);
#pragma aux font_in_esi = "" parm [esi] value [esi] modify exact [];
extern int font_in_eax(int);
#pragma aux font_in_eax = "" parm [eax] value [eax] modify exact [];
extern long position_in_esi(long);
#pragma aux position_in_esi = "" parm [esi] value [esi] modify exact [];
extern long midpoint_in_esi(long);
#pragma aux midpoint_in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long length_in_edx(unsigned long);
#pragma aux length_in_edx = "" parm [edx] value [edx] modify exact [];
extern long half_width_in_edx(long);
#pragma aux half_width_in_edx = "" parm [edx] value [edx] modify exact [];
extern long track_width_in_eax(long);
#pragma aux track_width_in_eax = "" parm [eax] value [eax] modify exact [];
extern long height_in_ecx(long);
#pragma aux height_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long numerator_in_edx(long);
#pragma aux numerator_in_edx = "" parm [edx] value [edx] modify exact [];
extern long limit_in_ebx(long);
#pragma aux limit_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long offset_in_eax(unsigned long);
#pragma aux offset_in_eax = "" parm [eax] value [eax] modify exact [];
extern long index_in_eax(long);
#pragma aux index_in_eax = "" parm [eax] value [eax] modify exact [];

extern unsigned caption_length(const unsigned char *);
#pragma aux caption_length "strlen_" parm [eax] value [eax] modify exact [eax];
extern void draw_menu_text(long, long, long, const unsigned char *, int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void rotatesprite(long, long, long, short, short, signed char, unsigned char,
                         unsigned char, long, long, long, long);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void menu_slider_continue(MenuEntry **, long);
#pragma aux menu_slider_continue parm [eax] [edi] aborts modify exact [eax ebx ecx edx];

#define FIXED(coordinate) ((long)((unsigned long)(coordinate) << 16))
#define DRAW_SLIDER_TILE(x, y, tile) \
    rotatesprite(FIXED(x), FIXED(y), 65536L, 0, tile, 0, 0, 0x12, 0, 0, \
                 (long)((unsigned long)presentation_width - 1), \
                 (long)((unsigned long)presentation_height - 1))

void menu_slider_context(MenuSliderFrame);
#pragma aux menu_slider_context parm routine [] modify exact [eax ebx ecx edx esi edi];

void menu_slider_context(MenuSliderFrame frame)
{
    unsigned long length, product;
    const unsigned char *caption = caption_in_ebp();
    long y = y_in_edi();
    long font, height, midpoint, half_width, x;
    MenuEntry *entry;
    MenuEntry **slot, **rows;

    length = length_in_edx(caption_length(caption));
    entry = entry_in_eax(*frame.dispatch_slot);
    font = font_in_esi(entry->font);
    product = length * (unsigned long)small_text_character_widths[font];
    midpoint = midpoint_in_esi(160);
    /* Watcom converts the low product word to signed long and uses SAR. */
    half_width = half_width_in_edx((long)product >> 1);
    x = position_in_esi(midpoint - half_width);
    entry->x = (short)x;
    entry = entry_in_eax(*frame.dispatch_slot);
    draw_menu_text(x, y, frame.shade, caption, font_in_eax(entry->font));

    entry = entry_in_eax(*frame.dispatch_slot);
    height = height_in_ecx(menu_row_height[font_in_eax(entry->font)]);
    half_width = track_width_in_eax((long)tilesizx[0x876]) >> 1;
    midpoint = midpoint_in_esi(160);
    x = position_in_esi(midpoint - half_width);
    y = hold_y_in_edi((long)((unsigned long)y + (unsigned long)height));
    slot = frame.dispatch_slot;
    DRAW_SLIDER_TILE(x, y, 0x876);

    entry = *slot;
    if (entry->limit != 0) {
        /* The signed-16-bit tile width minus eight cannot be LONG_MIN. */
        long numerator = numerator_in_edx((long)tilesizx[0x876] - 8);
        long limit = limit_in_ebx(entry->limit);
        unsigned long delta = offset_in_eax(
            (unsigned long)(numerator / limit) * (unsigned long)entry->value);
        x = position_in_esi((long)((unsigned long)x + delta));
    }
    DRAW_SLIDER_TILE((unsigned long)x + 3, (unsigned long)y + 1, 0x877);
    rows = rows_in_esi(frame.rows);
    menu_slider_continue(&rows[index_in_eax(frame.index)], y);
}
