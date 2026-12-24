#include "menucall.h"
#include "saverow.h"

extern unsigned *menu_selection_storage;
extern unsigned menu_selection;
extern long menu_entry_count;
extern unsigned long enabled_menu_entries;
extern MenuRecord *active_menu_entries[];
extern MenuRecord *demo_entries[];
extern long menu_loop_state;
extern unsigned char save_slot_preview_enabled;

extern void presentation_reset(void);
#pragma aux presentation_reset modify exact [eax];
extern void draw_menu_frame(unsigned, long, short, const char *, MenuRecord **);
#pragma aux draw_menu_frame parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern unsigned update_menu_selection(void);
#pragma aux update_menu_selection modify exact [eax];
extern void read_save_slot_preview(int);
#pragma aux read_save_slot_preview modify exact [eax];

/* The original epilogue is shared with the preceding menu routines. */
extern void release_menu_loop_frame(void);
#pragma aux release_menu_loop_frame = "add esp,8" modify exact [];
extern int menu_loop_return(int);
#pragma aux menu_loop_return "small_text_return_" parm [eax] aborts modify exact [];

/* Keep the input key live in EAX through the selection comparison.
 * Promote the preview flag before the comparison on both Watcom versions.
 * These register bindings do not emit instructions. */
extern void keep_menu_key(unsigned);
#pragma aux keep_menu_key = "" parm [eax] modify exact [];
extern unsigned preview_enabled_in_eax(unsigned);
#pragma aux preview_enabled_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned row_index(unsigned);
#pragma aux row_index = "" parm [ebx] value [ebx] modify exact [];
extern long loop_state_in_ecx(long);
#pragma aux loop_state_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long cancel_state_in_edi(long);
#pragma aux cancel_state_in_edi = "" parm [edi] value [edi] modify exact [];

int run_menu_loop(unsigned *selection, int count, short background, const char *title, MenuRecord **rows)
{
    unsigned previous_selection;
    long state, result;
    unsigned i, key;

    previous_selection = (unsigned)-1;  /* Force the first save preview. */
    menu_loop_state = 1;
    menu_selection_storage = selection;
    menu_selection = *selection;
    enabled_menu_entries = 0;
    menu_entry_count = count;

    for (i = 0; (int)i < count; ++i) {
        MenuRecord *entry = rows[row_index(i)];
        active_menu_entries[i] = entry;
        if (entry->enabled)
            enabled_menu_entries |= 1UL << i;
    }

    presentation_reset();
    while ((state = loop_state_in_ecx(menu_loop_state)) == 1) {
        if (rows == demo_entries) {
            unsigned current = menu_selection;
            if (current <= 0)
                goto first_demo;
            if (current == (unsigned)state)
                goto second_demo;
            goto draw;
        first_demo:
            background = 0x874;
            goto draw;
        second_demo:
            background = 0x875;
        }
    draw:
        draw_menu_frame(menu_selection, menu_entry_count, background, title, rows);
        key = update_menu_selection();
        if (rows == save_slot_menu_rows &&
            previous_selection != menu_selection) {
            keep_menu_key(key);
            if (preview_enabled_in_eax(save_slot_preview_enabled) == 1)
                read_save_slot_preview(menu_selection);
        }
        previous_selection = menu_selection;
    }

    if (state == -1) {
        long stopped = cancel_state_in_edi(0);
        result = 0;
        menu_loop_state = stopped;
    } else {
        result = 1;
    }
    release_menu_loop_frame();
    return menu_loop_return(result);
}
