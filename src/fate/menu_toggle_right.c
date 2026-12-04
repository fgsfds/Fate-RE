/* Post-selection toggle row inside draw_menu_entries.
 * The borrowed frame starts at ESP + 4. EBP carries the state caption
 * and EDI carries y through both calls. The continuation consumes the
 * reloaded right slot in EAX and uses the owning frame and live y. */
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
    MenuEntry ** volatile right_slot;
    long right_margin;
    MenuEntry **plain_slot;
    long shade;
    MenuEntry **dispatch_slot;
    long index;
    long saved_registers[3];
    unsigned long return_address;
    MenuEntry **rows;
} MenuToggleFrame;

extern long small_text_character_widths[3];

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
extern MenuEntry **slot_in_eax(MenuEntry **);
#pragma aux slot_in_eax = "" parm [eax] value [eax] modify exact [];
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
extern unsigned long position_in_esi(unsigned long);
#pragma aux position_in_esi = "" parm [esi] value [esi] modify exact [];
extern long shade_in_ebx(long);
#pragma aux shade_in_ebx = "" parm [ebx] value [ebx] modify exact [];

extern unsigned caption_length(const unsigned char *);
#pragma aux caption_length "strlen_" parm [eax] value [eax] modify exact [eax];
extern void draw_menu_text(long, long, long, const unsigned char *, int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void menu_toggle_right_continue(MenuEntry **);
#pragma aux menu_toggle_right_continue parm [eax] aborts modify exact [eax ebx ecx edx];

void menu_toggle_right_context(MenuToggleFrame);
#pragma aux menu_toggle_right_context parm routine [] modify exact [eax ebx ecx edx esi];

void menu_toggle_right_context(MenuToggleFrame frame)
{
    MenuEntry **rows, **slot;
    MenuEntry *entry;
    unsigned length;
    unsigned long product, width, x;
    long index, shade;
    int font;

    index = index_in_eax(frame.index);
    rows = rows_in_edx(frame.rows);
    slot = slot_in_edx(&rows[index]);
    entry = entry_in_eax(*slot);
    frame.right_slot = slot;
    font = font_in_edx(entry->font);
    length = caption_length(caption_in_ebp());
    /* strlen preserves EDX. Bind the unscaled font where it is consumed. */
    font = font_in_edx(font);
    product = product_in_edx(length * (unsigned long)small_text_character_widths[font]);

    x = position_in_esi((unsigned long)frame.right_margin);
    slot = slot_in_eax(frame.right_slot);
    x = position_in_esi(x + 160UL);
    entry = entry_in_eax(*slot);
    shade = shade_in_ebx(frame.shade);
    x = position_in_esi(x - product);
    font = font_in_eax(entry->font);
    width = last_width_in_ecx((unsigned long)small_text_character_widths[font]);
    x = position_in_esi(x - width);
    draw_menu_text((long)x, y_in_edi(), shade, caption_in_ebp(), font);

    menu_toggle_right_continue(slot_in_eax(frame.right_slot));
}
