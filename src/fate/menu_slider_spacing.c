/* Slider spacing: the owning menu supplies EBP=entry and ESI=track x.
 * Only the registered calculation slices are linked; RET remains private. */
#pragma pack(push, 1)
typedef struct MenuEntry {
    unsigned char flags;
    unsigned short type;
    const unsigned char *caption;
    long value, limit;
    short x, y, font;
} MenuEntry;
#pragma pack(pop)


extern short tilesizx[];
extern MenuEntry *slider_entry_in_ebp(void);
#pragma aux slider_entry_in_ebp = "" value [ebp] modify exact [];
extern long numerator_in_edx(long);
#pragma aux numerator_in_edx = "" parm [edx] value [edx] modify exact [];
extern long divisor_in_ebx(long);
#pragma aux divisor_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long delta_in_eax(unsigned long);
#pragma aux delta_in_eax = "" parm [eax] value [eax] modify exact [];

long slider_spacing(long);
#pragma aux slider_spacing parm [esi] value [esi] modify exact [eax ebx edx esi];
long slider_spacing(long x)
{
    MenuEntry *entry = slider_entry_in_ebp();
    if (entry->limit != 0) {
        long numerator = numerator_in_edx((long)tilesizx[0x876] - 8);
        long limit = divisor_in_ebx(entry->limit);
        unsigned long delta = delta_in_eax(
            (unsigned long)(numerator / limit) * (unsigned long)entry->value);
        x = (long)((unsigned long)x + delta);
    }
    return x;
}
