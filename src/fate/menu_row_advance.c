/* Advance a menu row using its current font height. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)



extern long menu_row_height[3];
long menu_row_advance(MenuEntry **slot, long y);
#pragma aux menu_row_advance parm [eax] [edi] value [edi] modify exact [eax edi];
long menu_row_advance(MenuEntry **slot, long y)
{
    return (long)((unsigned long)y + (unsigned long)menu_row_height[(*slot)->font]);
}
