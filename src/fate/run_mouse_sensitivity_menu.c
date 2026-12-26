#include "menucall.h"

extern MenuRecord *mouse_button_entries[];
extern unsigned mouse_sensitivity_selection;
extern const char mouse_sensitivity_title[];
extern float mouse_x_scale, mouse_y_scale;
extern const float mouse_sensitivity_multiplier;
extern const double mouse_sensitivity_divisor;

extern MenuRecord *keep_sensitivity_item(MenuRecord *);
#pragma aux keep_sensitivity_item = "" parm [ebx] value [ebx] modify exact [];

int run_mouse_sensitivity_menu(void)
{
    int running;
    float scale;
    MenuRecord *second;

    keep_sensitivity_item(mouse_button_entries[0])->detail.slider.value =
        (long)(mouse_x_scale * mouse_sensitivity_multiplier);
    mouse_button_entries[0]->detail.slider.limit = 16;
    keep_sensitivity_item(mouse_button_entries[1])->detail.slider.value =
        (long)(mouse_y_scale * mouse_sensitivity_multiplier);
    second = second_slider(mouse_button_entries[1]);
    running = keep_menu_running(1);
    second->detail.slider.limit = 16;

    while (running) {
        short tile = menu_background(0x820);
        if (!(running = keep_menu_running(run_menu_loop(
                &mouse_sensitivity_selection, 3,
                keep_menu_tile_after_arguments(tile, &mouse_sensitivity_selection, 3, mouse_sensitivity_title),
                mouse_sensitivity_title, mouse_button_entries))))
            continue;

        if (mouse_button_entries[0]->detail.slider.value < 1)
            mouse_button_entries[0]->detail.slider.value = 1;
        if (mouse_button_entries[1]->detail.slider.value < 1)
            mouse_button_entries[1]->detail.slider.value = 1;
        scale = mouse_button_entries[0]->detail.slider.value / mouse_sensitivity_divisor;
        mouse_x_scale = scale;
        scale = mouse_button_entries[1]->detail.slider.value / mouse_sensitivity_divisor;
        mouse_y_scale = scale;
        switch (mouse_sensitivity_selection) {
        case 0:
        case 1:
            break;
        case 2:
            running = keep_menu_running(0);
            break;
        }
    }
    return running;
}
