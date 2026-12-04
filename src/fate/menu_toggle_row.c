/* Compiler context for the toggle row in draw_menu_entries. The original
 * dispatcher supplies the entry in EAX, caption in EBP, and y in EDI.
 * The private formal has an extra word and a compiler EBP save; its frame
 * accesses and exit are excluded. Only verified slices use the original frame. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)

typedef struct MenuToggleFrame {
    long selected;
    long reserved;
    MenuEntry **right_slot;
    long right_margin;
    MenuEntry **plain_slot;
    long shade;
    MenuEntry **dispatch_slot;
    long index;
    long saved_registers[3];
    unsigned long return_address;
    MenuEntry **rows;
} MenuToggleFrame;

extern long small_text_character_widths[3], menu_row_height[3];
extern const unsigned char menu_on_caption[], menu_off_caption[];

extern const unsigned char *caption_in_ebp(void);
#pragma aux caption_in_ebp = "" value [ebp] modify exact [];
extern long y_in_edi(void);
#pragma aux y_in_edi = "" value [edi] modify exact [];
extern MenuEntry *entry_in_eax(MenuEntry *);
#pragma aux entry_in_eax = "" parm [eax] value [eax] modify exact [];
extern MenuEntry **rows_in_edx(MenuEntry **);
#pragma aux rows_in_edx = "" parm [edx] value [edx] modify exact [];
extern MenuEntry **slot_in_edx(MenuEntry **);
#pragma aux slot_in_edx = "" parm [edx] value [edx] modify exact [];
extern long index_in_eax(long);
#pragma aux index_in_eax = "" parm [eax] value [eax] modify exact [];
extern long font_in_edx(long);
#pragma aux font_in_edx = "" parm [edx] value [edx] modify exact [];
extern int font_in_eax(int);
#pragma aux font_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long product_in_edx(unsigned long);
#pragma aux product_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long last_width_in_ecx(unsigned long);
#pragma aux last_width_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long position_in_esi(long);
#pragma aux position_in_esi = "" parm [esi] value [esi] modify exact [];

extern unsigned caption_length(const unsigned char *);
#pragma aux caption_length "strlen_" parm [eax] value [eax] modify exact [eax];
extern void draw_menu_text(long, long, long, const unsigned char *, int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void menu_toggle_continue(long);
#pragma aux menu_toggle_continue parm [edi] aborts modify exact [eax ebx ecx edx];

void menu_toggle_context(MenuEntry *, MenuToggleFrame);
#pragma aux menu_toggle_context parm routine [eax] [] modify exact [eax ebx ecx edx esi edi];

void menu_toggle_context(MenuEntry *entry, MenuToggleFrame frame)
{
    const unsigned char *caption = caption_in_ebp();
    long y = y_in_edi();
    MenuEntry **rows, **slot;
    unsigned length;
    unsigned long product, width;
    long x;
    int font;

    frame.right_margin = 128;
    width = (unsigned long)small_text_character_widths[font_in_edx(entry->font)];
    x = position_in_esi((long)(width + 32));
    entry->x = (short)x;
    entry = entry_in_eax(*frame.dispatch_slot);
    draw_menu_text(x, y, frame.shade, caption, font_in_eax(entry->font));

    entry = entry_in_eax(*frame.dispatch_slot);
    if (entry->value)
        caption = menu_on_caption;
    else
        caption = menu_off_caption;

    rows = rows_in_edx(frame.rows);
    slot = slot_in_edx(&rows[index_in_eax(frame.index)]);
    entry = entry_in_eax(*slot);
    frame.right_slot = slot;
    font = font_in_edx(entry->font);
    length = caption_length(caption);
    product = product_in_edx(length * (unsigned long)small_text_character_widths[font]);
    x = position_in_esi(frame.right_margin);
    entry = entry_in_eax(*frame.right_slot);
    font = font_in_eax(entry->font);
    width = last_width_in_ecx((unsigned long)small_text_character_widths[font]);
    x = position_in_esi((long)((unsigned long)x + 160 - product - width));
    draw_menu_text(x, y, frame.shade, caption, font);

    entry = entry_in_eax(*frame.right_slot);
    font = font_in_eax(entry->font);
    menu_toggle_continue((long)((unsigned long)y + (unsigned long)menu_row_height[font]));
}
