/* Compiler context for a right-aligned row inside draw_menu_entries.
 * The original frame owns the dispatch slot and the caption is live in EBP.
 * The aborting continuation consumes the slot in EAX and the x in ESI. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)

typedef struct MenuRightFrame {
    long selected;
    long reserved[2];
    MenuEntry **plain_slot;
    long shade;
    MenuEntry **dispatch_slot;
    long index;
    long saved_registers[3];
    unsigned long return_address;
    MenuEntry **rows;
} MenuRightFrame;

extern long small_text_character_widths[3];

extern const unsigned char *caption_in_ebp(void);
#pragma aux caption_in_ebp = "" value [ebp] modify exact [];
extern const unsigned char *caption_in_eax(const unsigned char *);
#pragma aux caption_in_eax = "" parm [eax] value [eax] modify exact [];
extern MenuEntry **slot_in_edx(MenuEntry **);
#pragma aux slot_in_edx = "" parm [edx] value [edx] modify exact [];
extern MenuEntry **slot_in_eax(MenuEntry **);
#pragma aux slot_in_eax = "" parm [eax] value [eax] modify exact [];
extern MenuEntry *entry_in_edx(MenuEntry *);
#pragma aux entry_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long width_in_esi(unsigned long);
#pragma aux width_in_esi = "" parm [esi] value [esi] modify exact [];
extern long font_in_eax(long);
#pragma aux font_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long bound_in_ebx(unsigned long);
#pragma aux bound_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long width_in_ecx(unsigned long);
#pragma aux width_in_ecx = "" parm [ecx] value [ecx] modify exact [];

extern unsigned long caption_length(const unsigned char *);
#pragma aux caption_length "strlen_" parm [eax] value [eax] modify exact [eax];
extern void menu_right_continue(MenuEntry **, unsigned long);
#pragma aux menu_right_continue parm [eax] [esi] aborts modify exact [eax ebx ecx edx esi];

void menu_right_context(MenuRightFrame);
#pragma aux menu_right_context parm routine [] modify exact [eax ebx ecx edx esi];

void menu_right_context(MenuRightFrame frame)
{
    const unsigned char *caption = caption_in_eax(caption_in_ebp());
    MenuEntry **slot = slot_in_edx(frame.dispatch_slot);
    unsigned long length = caption_length(caption);
    MenuEntry *entry = entry_in_edx(*slot);
    unsigned long product, right, width, x;
    long font;

    length = width_in_esi(length);
    font = font_in_eax(entry->font);
    product = width_in_esi(length * (unsigned long)small_text_character_widths[font]);
    right = bound_in_ebx(bound_in_ebx(320UL) - product);
    width = width_in_ecx((unsigned long)small_text_character_widths[font]);
    x = width_in_esi(width_in_esi(right) - width);
    slot = slot_in_eax(frame.dispatch_slot);
    /* Watcom stores the low 16 bits and the continuation reads the full x. */
    entry->x = (short)x;
    menu_right_continue(slot, x);
}
