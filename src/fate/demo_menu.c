#include "menuinit.h"

extern MenuRecord demo_records[];
extern MenuRecord *demo_entries[];

void initialize_demo_menu(void)
{
    int index;
    INIT_ENTRIES(index, demo_entries, demo_records, 3);
}

int new_game_disabled(void) { return 0; }
