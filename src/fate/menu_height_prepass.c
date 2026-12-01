/* A private compiler context for the menu height prepass.
 * Watcom 386 uses flat, 32-bit pointer representations. The addressed
 * row slots belong to the caller's row array. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value;
    long limit;
    short x;
    short y;
    short font;
} MenuEntry;
#pragma pack(pop)

typedef struct HeightFrame {
    short count;
    unsigned char reserved_before_index[26];
    long index;
    unsigned char reserved_before_rows[16];
    MenuEntry **rows;
} HeightFrame;

extern long menu_row_height[3];

/* These are register identities. They emit no instructions of their own. */
extern unsigned long height_esi(unsigned long);
#pragma aux height_esi = "" parm [esi] value [esi] modify exact [];
extern long count_eax(long);
#pragma aux count_eax = "" parm [eax] value [eax] modify exact [];
extern long index_edi(long);
#pragma aux index_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long index_eax(unsigned long);
#pragma aux index_eax = "" parm [eax] value [eax] modify exact [];
extern MenuEntry **rows_edi(MenuEntry **);
#pragma aux rows_edi = "" parm [edi] value [edi] modify exact [];
extern MenuEntry **slot_eax(MenuEntry **);
#pragma aux slot_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned short type_dx(unsigned short);
#pragma aux type_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned long height_eax(unsigned long);
#pragma aux height_eax = "" parm [eax] value [eax] modify exact [];
extern void finish_height(unsigned long, long, long);
#pragma aux finish_height = "" parm [esi] [eax] [edi] modify exact [];

unsigned long menu_height_prepass(short count, MenuEntry **rows);
#pragma aux menu_height_prepass parm routine [eax] [edx] value [esi] modify exact [eax edx esi edi];

unsigned long menu_height_prepass(short count, MenuEntry **rows)
{
    volatile HeightFrame frame;
    unsigned long total, offset, doubled;
    long index, limit;
    MenuEntry **base;
    MenuEntry *entry;

    frame.count = count;
    frame.rows = rows;

    total = height_esi(0UL);
    frame.index = (long)total;
    goto test;

row:
    offset = index_eax((unsigned long)index);
    base = rows_edi(frame.rows);
    offset = index_eax(offset * sizeof(*base));
    entry = *slot_eax((MenuEntry **)((unsigned long)base + offset));
    if (entry->flags == 0)
        goto advance;
    if (type_dx(entry->type) != 2)
        goto single_height;
    doubled = height_eax(2UL * (unsigned long)menu_row_height[entry->font]);
    total += doubled;
    goto advance;

single_height:
    total += (unsigned long)menu_row_height[entry->font];
advance:
    ++frame.index;
test:
    limit = count_eax((long)frame.count);
    index = index_edi(frame.index);
    if (limit > index)
        goto row;
    finish_height(total, limit, index);
    return total;
}
