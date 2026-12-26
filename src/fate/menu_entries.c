#include "menuinit.h"

extern MenuRecord demo_records[], difficulty_records[], audio_records[], limits_records[];
extern MenuRecord help_records[], help_extra_records[], help_back_records[];
extern MenuRecord mouse_records[], mouse_button_records[];

extern MenuRecord *demo_entries[], *difficulty_entries[], *audio_entries[], *limits_entries[];
extern MenuRecord *help_entries[], *help_extra_entries[], *help_back_entries[];
extern MenuRecord *mouse_entries[], *mouse_button_entries[];

void initialize_demo_menu(void)
{
    int index;
    INIT_ENTRIES(index, demo_entries, demo_records, 3);
}

void initialize_difficulty_menu(void)
{
    int index;
    INIT_ENTRIES(index, difficulty_entries, difficulty_records, 4);
}

void initialize_audio_menu(void)
{
    int index;
    INIT_ENTRIES(index, audio_entries, audio_records, 5);
}

void initialize_control_limits_menu(void)
{
    int index;
    INIT_ENTRIES(index, limits_entries, limits_records, 3);
}

void initialize_help_menus(void)
{
    int index;
    INIT_ENTRIES(index, help_entries, help_records, 4);
    INIT_ENTRIES(index, help_extra_entries, help_extra_records, 3);
    INIT_ENTRIES(index, help_back_entries, help_back_records, 1);
}

void initialize_mouse_menus(void)
{
    int index;
    INIT_ENTRIES(index, mouse_entries, mouse_records, 3);
    INIT_ENTRIES(index, mouse_button_entries, mouse_button_records, 3);
}
