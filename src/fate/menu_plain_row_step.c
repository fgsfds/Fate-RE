/* Resolve the pause-row height from the live EAX row slot. The original
 * owning routine retains control flow; only the lookup before RET is linked. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)


extern long menu_plain_row_height[3];
extern long font_index_in_eax(long);
#pragma aux font_index_in_eax = "" parm [eax] value [eax] modify exact [];
long menu_plain_row_step(MenuEntry **slot);
#pragma aux menu_plain_row_step parm [eax] value [edx] modify exact [eax edx];
long menu_plain_row_step(MenuEntry **slot)
{
    return menu_plain_row_height[font_index_in_eax((*slot)->font)];
}
