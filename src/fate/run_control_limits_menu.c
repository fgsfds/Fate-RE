#include "menuinit.h"
#include "menucall.h"

extern MenuRecord limits_records[];
extern MenuRecord *limits_entries[];

void initialize_control_limits_menu(void)
{
    int index;
    INIT_ENTRIES(index, limits_entries, limits_records, 3);
}

extern unsigned control_limits_selection;
extern const char control_limits_title[];
extern volatile long strafe_limit;
extern long strafe_step;

/* Preserve the Watcom register assignments in the fixed-point conversions. */
extern int keep_control_running(int);
#pragma aux keep_control_running = "" parm [ebx] value [ebx] modify exact [];

extern long keep_control_value(long);
#pragma aux keep_control_value = "" parm [edx] value [edx] modify exact [];
extern long keep_strafe_limit(long);
#pragma aux keep_strafe_limit = "" parm [esi] value [esi] modify exact [];

int run_control_limits_menu(void)
{
    int running = keep_control_running(1);

    limits_entries[0]->detail.slider.value = keep_control_value((strafe_limit + 1) / 16);
    limits_entries[0]->detail.slider.limit = 16;
    limits_entries[1]->detail.slider.value = strafe_step;
    limits_entries[1]->detail.slider.limit = 16;

    while (running) {
        short tile = menu_background(0x821);
        if (!(running = keep_control_running(run_menu_loop(
                &control_limits_selection, 3,
                keep_menu_tile_after_arguments(tile, &control_limits_selection, 3, control_limits_title),
                control_limits_title, limits_entries))))
            continue;
        if (limits_entries[0]->detail.slider.value < 3)
            limits_entries[0]->detail.slider.value = 3;
        if (limits_entries[1]->detail.slider.value < 3)
            limits_entries[1]->detail.slider.value = 3;
        /* The original publishes the scaled limit before subtracting one. */
        strafe_limit = limits_entries[0]->detail.slider.value << 4;
        {
            long limit = keep_strafe_limit(strafe_limit - 1);
            MenuRecord *item = limits_entries[1];
            strafe_limit = limit;
            strafe_step = item->detail.slider.value;
        }
        switch (control_limits_selection) {
        case 0:
        case 1:
            break;
        case 2:
            running = keep_control_running(0);
            break;
        }
    }
    return running;
}
