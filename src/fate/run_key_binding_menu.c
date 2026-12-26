#include "bindmenu.h"
#include "keydata.h"

extern const char key_menu_row_format[], key_menu_title[];
extern const char key_menu_prompt[], key_menu_rejected[];
extern unsigned key_menu_selection;
extern void play_sound(int, long, long, int);
#pragma aux play_sound modify exact [eax ebx ecx edx];
extern int validate_key_binding(int, int);
#pragma aux validate_key_binding modify exact [eax edx];

/* Empty auxiliaries retain the original register choices. */
extern int keep_row(int);
#pragma aux keep_row = "" parm [ebx] value [ebx] modify exact [ecx edx];
extern void hold_offset(int);
#pragma aux hold_offset = "" parm [eax] modify exact [ecx edx esi];
extern const char *name_in_ecx(const char *);
#pragma aux name_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern int accepted_row(int);
#pragma aux accepted_row = "" parm [esi] value [esi] modify exact [edx];
extern const char *name_in_ebx(const char *);
#pragma aux name_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern int rejected_row(int);
#pragma aux rejected_row = "" parm [ebx] value [ebx] modify exact [edx];

int run_key_binding_menu(void)
{
    int i, scan, previous, running;
    const char *label, *name;

    for (i = 0; i < KEY_ACTION_COUNT; ++i) {
        format_menu_row(key_menu_rows[i], key_menu_row_format,
                        key_actions[i].label, key_scan_names[active_key_bindings[i]]);
        key_entries[i]->detail.binding = active_key_bindings[i];
    }

    running = 1;
    while (running) {
        hold_menu_tile(0x83d);
        running = run_menu_loop(&key_menu_selection, KEY_ACTION_COUNT, menu_tile_number(),
                                key_menu_title, key_entries);
        if (!running)
            continue;

        /* Show the action without a key while waiting for a new scan code. */
        i = keep_row(in_eax(key_menu_selection));
        label = key_actions[i].label;
        hold_offset(i);
        format_menu_row(key_menu_rows[i], key_menu_row_format, label, "");
        previous = key_entries[key_menu_selection]->detail.binding;
        while (!(scan = presentation_input()))
            draw_menu_frame(in_eax(key_menu_selection), KEY_ACTION_COUNT, menu_tile_number(),
                            key_menu_prompt, key_entries);

        if (validate_key_binding(scan, key_menu_selection) == 1) {
            name = name_in_ecx(key_scan_names[scan]);
            i = in_eax(key_menu_selection);
            format_menu_row(key_menu_rows[accepted_row(i)], key_menu_row_format,
                            name_in_esi(key_actions[i].label), name);
            key_entries[key_menu_selection]->detail.binding = scan;
        } else {
            /* Restore the last accepted name after showing the error. */
            play_sound(0x9d, 0, 0, 0);
            draw_menu_frame(in_eax(key_menu_selection), KEY_ACTION_COUNT, menu_tile_number(),
                            key_menu_rejected, key_entries);
            name = name_in_edx(key_scan_names[previous]);
            i = in_eax(key_menu_selection);
            format_menu_row(key_menu_rows[rejected_row(i)], key_menu_row_format,
                            name_in_ebx(key_actions[i].label), name);
        }
    }

    for (i = 0; i < KEY_ACTION_COUNT; ++i)
        active_key_bindings[i] = key_entries[i]->detail.binding;
    return running;
}
