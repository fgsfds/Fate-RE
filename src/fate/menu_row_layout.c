/* Row origin for menus whose first record uses a nonzero font.
 * The original caller already has the row-array address in EBP. */
typedef struct MenuEntry MenuEntry;

extern MenuEntry *audio_entries[], *limits_entries[];
extern MenuEntry *help_extra_entries[], *key_confirm_entries[];
extern long menu_row_height[3];

extern MenuEntry **rows_in_ebp(void);
#pragma aux rows_in_ebp = "" value [ebp] modify exact [];

extern long value_in_edi(long);
#pragma aux value_in_edi = "" parm [edi] value [edi] modify exact [];

/* Preserve the original scratch register while calculating the offset. */
extern unsigned long value_in_edx(unsigned long);
#pragma aux value_in_edx = "" parm [edx] value [edx] modify exact [];

extern long result_in_eax(long);
#pragma aux result_in_eax = "" parm [eax] value [eax] modify exact [];

long menu_row_initial_y(void);
#pragma aux menu_row_initial_y value [edi] modify exact [eax edx edi];

long menu_row_initial_y(void)
{
    MenuEntry **rows = rows_in_ebp();
    long quarter, y;
    unsigned long scaled_height, bottom;

    if (rows != audio_entries)
        goto check_limits;

compact_menu:
    y = value_in_edi(16);
    goto done;

check_limits:
    if (rows == limits_entries)
        goto compact_menu;

    /* Watcom's signed right shift is arithmetic. Unsigned arithmetic
     * preserves the reference's low 32 bits in the scaled height and y. */
    quarter = value_in_edi(menu_row_height[1] >> 2);
    if (rows == help_extra_entries) {
        scaled_height = 3UL * value_in_edx((unsigned long)menu_row_height[1]);
        bottom = value_in_edx(200UL);
        y = result_in_eax((long)((bottom - scaled_height) - (unsigned long)quarter));
    } else if (rows == key_confirm_entries) {
        scaled_height = 2UL * (unsigned long)menu_row_height[1];
        bottom = value_in_edx(200UL);
        y = result_in_eax((long)((bottom - scaled_height) - (unsigned long)quarter));
    } else {
        y = value_in_edi(100);
    }

done:
    return y;
}
