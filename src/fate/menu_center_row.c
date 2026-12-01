/* Compiler context for the centered plain-row draw. At the live entry the row
 * slot is in EDX, caption length is in ESI, y is in EDI, and caption is in EBP.
 * The frame argument describes the owning draw_menu_entries stack words.
 * Only verified instruction selections may be placed in the menu body. */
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

extern long small_text_character_widths[3];
extern MenuEntry *pause_entries[];

extern const unsigned char *menu_caption_in_ebp(void);
#pragma aux menu_caption_in_ebp = "" value [ebp] modify exact [];
extern long menu_y_in_edi(void);
#pragma aux menu_y_in_edi = "" value [edi] modify exact [];
extern MenuEntry *entry_in_eax(MenuEntry *);
#pragma aux entry_in_eax = "" parm [eax] value [eax] modify exact [];
extern long x_in_eax(long);
#pragma aux x_in_eax = "" parm [eax] value [eax] modify exact [];
extern long half_width_in_esi(long);
#pragma aux half_width_in_esi = "" parm [esi] value [esi] modify exact [];
extern int font_in_ebx(int);
#pragma aux font_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long width_bits_in_esi(unsigned long);
#pragma aux width_bits_in_esi = "" parm [esi] value [esi] modify exact [];
extern MenuEntry **rows_in_esi(MenuEntry **);
#pragma aux rows_in_esi = "" parm [esi] value [esi] modify exact [];

extern void draw_menu_text(long, long, long, const unsigned char *, int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

int menu_center_context(MenuEntry **, unsigned long, PlainMenuFrame);
#pragma aux menu_center_context parm routine [edx] [esi] [] modify exact [eax ebx ecx edx esi];

int menu_center_context(MenuEntry **slot, unsigned long length, PlainMenuFrame frame)
{
    MenuEntry *entry = entry_in_eax(*slot);
    int font = font_in_ebx(entry->font);
    unsigned long width_bits =
        width_bits_in_esi(length * (unsigned long)small_text_character_widths[font]);
    /* Watcom sign-interprets the low product and arithmetically halves it. */
    long midpoint = x_in_eax(160);
    long half_width = half_width_in_esi((long)width_bits >> 1);
    long x = midpoint - half_width;
    MenuEntry **rows = rows_in_esi(frame.rows);
    draw_menu_text(x, menu_y_in_edi(), frame.shade, menu_caption_in_ebp(), font);
    return rows == pause_entries;
}
