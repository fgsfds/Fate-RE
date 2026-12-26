#include "bindmenu.h"

extern const char mouse_row_format[], mouse_empty_format[], mouse_blank[];
extern const char mouse_menu_title[], mouse_menu_prompt[];
extern const char *mouse_button_names[];
/* Keyboard and mouse binding dialogs edit the same 25 rows. */
extern unsigned mouse_menu_selection;
extern short mouse_buttons;

/* Empty auxiliaries retain the original register choices. */
extern void keep_action_label(void);
#pragma aux keep_action_label = "" modify exact [ecx edx esi edi];

extern short read_buttons(short);
#pragma aux read_buttons = "" parm [dx] value [dx] modify exact [];
extern short read_mask(short);
#pragma aux read_mask = "" parm [ax] value [ax] modify exact [];
extern void keep_button_name(void);
#pragma aux keep_button_name = "" modify exact [eax ecx edx esi];
extern int keep_running(int);
#pragma aux keep_running = "" parm [edi] value [edi] modify exact [];
extern MenuRecord *binding_entry(MenuRecord *);
#pragma aux binding_entry = "" parm [eax] value [eax] modify exact [];

int run_mouse_button_menu(void)
{
    int i, button, running, active, pressed, owner;
    short buttons;
    MenuRecord *entry;
    const char *label;

    /* Show the first button mapped to each action. */
    for (i = 0; i < 25; ++i) {
        key_entries[i]->detail.binding = -1;
        for (button = 0; button < 3; ++button) {
            if (mouse_button_bindings[button] == i) {
                format_menu_row(key_menu_rows[i], mouse_row_format,
                                key_actions[i].label, mouse_button_names[button]);
                key_entries[i]->detail.binding = button;
                break;
            }
        }
        if (key_entries[i]->detail.binding == -1) {
            active = in_eax(i);
            format_menu_row(key_menu_rows[active], mouse_empty_format,
                            (label = key_actions[i].label, keep_action_label(), label),
                            mouse_blank);
        }
    }

    running = keep_running(1);
    while (running) {
        hold_menu_tile(0x83d);
        running = keep_running(run_menu_loop(
            &mouse_menu_selection, 25, menu_tile_number(), mouse_menu_title, key_entries));
        if (!running)
            continue;
        active = in_eax(mouse_menu_selection);
        format_menu_row(key_menu_rows[active], mouse_empty_format,
                        name_in_edx(key_actions[active].label), mouse_blank);
        while (!presentation_input())
            draw_menu_frame(in_eax(mouse_menu_selection), 25, menu_tile_number(),
                            mouse_menu_prompt, key_entries);

        buttons = read_buttons(mouse_buttons);
        if (!buttons)
            continue;
        if (in_eax(read_mask(buttons & 1)))
            pressed = 0;
        else if (in_eax(read_mask(buttons & 2)))
            pressed = 2;
        else
            pressed = 1;

        /* Clear the old action before assigning this button to the selection. */
        for (owner = 0; owner < 25; ++owner) {
            entry = binding_entry(key_entries[owner]);
            if (entry->detail.binding == pressed) {
                entry->detail.binding = -1;
                /* Each row spans 30 bytes. Keep the half-stride in EAX
                 * while Watcom pushes the action label from ESI. */
                format_menu_row(
                    (char *)key_menu_rows + 2 * ((owner << 4) - owner),
                    mouse_empty_format,
                    (label = name_in_esi(key_actions[owner].label),
                     in_eax((owner << 4) - owner), label), mouse_blank);
                break;
            }
        }
        label = mouse_button_names[pressed];
        keep_button_name();
        active = in_eax(mouse_menu_selection);
        format_menu_row(key_menu_rows[active], mouse_row_format,
                        name_in_edx(key_actions[active].label), label);
        key_entries[mouse_menu_selection]->detail.binding = pressed;
    }

    /* Leave unassigned buttons unchanged and clear the temporary values. */
    for (i = 0; i < 25; ++i) {
        button = key_entries[i]->detail.binding;
        if (button != -1)
            mouse_button_bindings[button] = i;
    }
    for (i = 0; i < 25; ++i)
        key_entries[i]->detail.binding = 0;
    return running;
}
