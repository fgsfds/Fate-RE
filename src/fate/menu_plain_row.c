/* Compiler context for plain/default menu rows. Only registered instruction
 * slices are linked into draw_menu_entries, using its original live frame.
 * The private stack allocation and unbalanced nonreturning exits are excluded;
 * this context must never be called as a standalone function. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)

typedef struct PlainMenuFrame {
    long selected;
    long reserved[2];
    MenuEntry **plain_slot;
    long shade;
    MenuEntry **dispatch_slot;
    long index;
    long saved_registers[3];
    unsigned long return_address;
    MenuEntry **rows;
} PlainMenuFrame;

extern long small_text_character_widths[3], menu_plain_row_height[3];
extern MenuEntry *pause_entries[];

extern const unsigned char *menu_caption_in_ebp(void);
#pragma aux menu_caption_in_ebp = "" value [ebp] modify exact [];
extern long menu_y_in_edi(void);
#pragma aux menu_y_in_edi = "" value [edi] modify exact [];
extern short font_in_cx(short);
#pragma aux font_in_cx = "" parm [cx] value [cx] modify exact [];

/* These identities keep real row and arithmetic values in their live registers. */
extern long index_in_eax(long);
#pragma aux index_in_eax = "" parm [eax] value [eax] modify exact [];
extern MenuEntry **slot_in_edx(MenuEntry **);
#pragma aux slot_in_edx = "" parm [edx] value [edx] modify exact [];
extern MenuEntry **rows_in_esi(MenuEntry **);
#pragma aux rows_in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned length_in_esi(unsigned);
#pragma aux length_in_esi = "" parm [esi] value [esi] modify exact [];
extern int font_in_ebx(int);
#pragma aux font_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long height_in_edx(long);
#pragma aux height_in_edx = "" parm [edx] value [edx] modify exact [];
extern long hold_y_in_edi(long);
#pragma aux hold_y_in_edi = "" parm [edi] value [edi] modify exact [];

/* Continue at the owning menu loop's index increment with the updated EDI. */
extern void menu_plain_next_row(long);
#pragma aux menu_plain_next_row parm [edi] aborts modify exact [eax ebx ecx edx];

extern unsigned caption_length(const unsigned char *);
#pragma aux caption_length "strlen_" parm [eax] value [eax] modify exact [eax];
extern void draw_menu_text(long, long, long, const unsigned char *, int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void menu_plain_context(PlainMenuFrame);
#pragma aux menu_plain_context parm routine [] modify exact [eax ebx ecx edx esi edi];

void menu_plain_context(PlainMenuFrame frame)
{
    const unsigned char *caption = menu_caption_in_ebp();
    MenuEntry **slot = slot_in_edx(&frame.rows[index_in_eax(frame.index)]);
    MenuEntry **rows;
    MenuEntry *entry = *slot;
    short font = font_in_cx(entry->font);
    unsigned length;
    int draw_font;
    long x, step;

    frame.plain_slot = slot;
    if (font == 0) {
        draw_menu_text(entry->x, entry->y, frame.shade, caption, font);
        menu_plain_next_row(menu_y_in_edi());
        return;
    }

    length = length_in_esi(caption_length(caption));
    draw_font = font_in_ebx((*slot)->font);
    /* Signed right shift on the Watcom target rounds the wrapped product
     * down, as in the original centered-position calculation. */
    x = 160 - ((long)(length * (unsigned long)small_text_character_widths[draw_font]) >> 1);
    rows = rows_in_esi(frame.rows);
    draw_menu_text(x, menu_y_in_edi(), frame.shade, caption, draw_font);

    if (rows == pause_entries) {
        step = height_in_edx(menu_plain_row_height[(*frame.plain_slot)->font]);
        hold_y_in_edi((long)((unsigned long)menu_y_in_edi() + (unsigned long)step));
        menu_plain_next_row((long)((unsigned long)menu_y_in_edi() - (unsigned long)(step >> 3)));
    } else {
        step = menu_plain_row_height[(*frame.plain_slot)->font];
        menu_plain_next_row((long)((unsigned long)menu_y_in_edi() + (unsigned long)step));
    }
}
