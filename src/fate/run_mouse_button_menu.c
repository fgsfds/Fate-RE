#include "bindmenu.h"

extern const char mouse_row_format[], mouse_empty_format[], mouse_blank[];
extern const char mouse_menu_title[], mouse_menu_prompt[];
extern const char *mouse_action_labels[], *mouse_button_names[];
extern unsigned char mouse_bindings[];
extern MenuRecord *mouse_menu_entries[];
extern unsigned mouse_menu_selection;
extern char mouse_menu_rows[][30];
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
extern BindingEntry *binding_entry(MenuRecord *);
#pragma aux binding_entry = "" parm [eax] value [eax] modify exact [];

int run_mouse_button_menu(void)
{
    int i, button, running, active, pressed, owner;
    short buttons;
    BindingEntry *entry;
    const char *label;

    /* Show the first button mapped to each action. */
    for (i = 0; i < 25; ++i) {
        ((BindingEntry *)mouse_menu_entries[i])->value = -1;
        for (button = 0; button < 3; ++button) {
            if (mouse_bindings[button] == i) {
                format_menu_row(mouse_menu_rows[i], mouse_row_format,
                                mouse_action_labels[2 * i], mouse_button_names[button]);
                ((BindingEntry *)mouse_menu_entries[i])->value = button;
                break;
            }
        }
        if (((BindingEntry *)mouse_menu_entries[i])->value == -1) {
            active = in_eax(i);
            format_menu_row(mouse_menu_rows[active], mouse_empty_format,
                            (label = mouse_action_labels[2 * i], keep_action_label(), label),
                            mouse_blank);
        }
    }

    running = keep_running(1);
    while (running) {
        hold_menu_tile(0x83d);
        running = keep_running(run_menu_loop(
            &mouse_menu_selection, 25, menu_tile_number(), mouse_menu_title, mouse_menu_entries));
        if (!running)
            continue;
        active = in_eax(mouse_menu_selection);
        format_menu_row(mouse_menu_rows[active], mouse_empty_format,
                        name_in_edx(mouse_action_labels[2 * active]), mouse_blank);
        while (!presentation_input())
            draw_menu_frame(in_eax(mouse_menu_selection), 25, menu_tile_number(),
                            mouse_menu_prompt, mouse_menu_entries);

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
            entry = binding_entry(mouse_menu_entries[owner]);
            if (entry->value == pressed) {
                entry->value = -1;
                /* Each row spans 30 bytes. Keep the half-stride in EAX
                 * while Watcom pushes the action label from ESI. */
                format_menu_row(
                    (char *)mouse_menu_rows + 2 * ((owner << 4) - owner),
                    mouse_empty_format,
                    (label = name_in_esi(mouse_action_labels[2 * owner]),
                     in_eax((owner << 4) - owner), label), mouse_blank);
                break;
            }
        }
        label = mouse_button_names[pressed];
        keep_button_name();
        active = in_eax(mouse_menu_selection);
        format_menu_row(mouse_menu_rows[active], mouse_row_format,
                        name_in_edx(mouse_action_labels[2 * active]), label);
        ((BindingEntry *)mouse_menu_entries[mouse_menu_selection])->value = pressed;
    }

    /* Leave unassigned buttons unchanged and clear the temporary values. */
    for (i = 0; i < 25; ++i) {
        button = ((BindingEntry *)mouse_menu_entries[i])->value;
        if (button != -1)
            mouse_bindings[button] = i;
    }
    for (i = 0; i < 25; ++i)
        ((BindingEntry *)mouse_menu_entries[i])->value = 0;
    return running;
}
