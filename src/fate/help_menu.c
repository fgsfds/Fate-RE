#include "menuinit.h"
#include "menucall.h"

extern MenuRecord help_records[];
extern MenuRecord *help_entries[];
extern MenuRecord help_extra_records[];
extern MenuRecord *help_extra_entries[];
extern MenuRecord help_back_records[];
extern MenuRecord *help_back_entries[];

void initialize_help_menus(void)
{
    int index;
    INIT_ENTRIES(index, help_entries, help_records, 4);
    INIT_ENTRIES(index, help_extra_entries, help_extra_records, 3);
    INIT_ENTRIES(index, help_back_entries, help_back_records, 1);
}

/* The first byte of each record enables its navigation entry. */
extern unsigned help_page_selection;
extern int run_help_page_menu(int);
#pragma aux run_help_page_menu modify exact [eax];

extern char help_page_title[];

int run_help_page_menu(int tile)
{
    int running = 1;
    while (running == 1) {
        if (!(running = run_menu_loop(&help_page_selection, 3, (short)tile, help_page_title, help_extra_entries)))
            continue;
        switch (help_page_selection) {
        case 0: running = -1; break;
        case 1: running = -2; break;
        case 2: running = 0; break;
        }
    }
    return running;
}

int run_first_help_pages(void)
{
    int page = 0;
    for (;;) {
        help_extra_entries[0]->enabled = 1;
        help_extra_entries[1]->enabled = 1;
        if (!page) {
            help_extra_entries[1]->enabled = 0;
            help_page_selection = 0;
        }
        switch (run_help_page_menu(0x834 + page)) {
        case -1:
            if (page < 0)
                ++page;
            break;
        case -2:
            if (page > 0)
                --page;
            break;
        default:
            return 0;
        }
    }
}

int run_second_help_pages(void)
{
    int page = 0;
    for (;;) {
        help_extra_entries[0]->enabled = 1;
        help_extra_entries[1]->enabled = 1;
        switch ((unsigned)page) {
        case 0:
            help_extra_entries[1]->enabled = 0;
            help_page_selection = 0;
            break;
        case 2:
            help_extra_entries[0]->enabled = 0;
            help_page_selection = 1;
            break;
        }
        switch (run_help_page_menu(0x835 + page)) {
        case -1:
            if (page < 2)
                ++page;
            break;
        case -2:
            if (page > 0)
                --page;
            break;
        default:
            return 0;
        }
    }
}

extern unsigned back_selection;
extern const char help_back_title[];

int run_help_submenu(void)
{
    int running = 1;

    while (running == 1) {
        if (!(running = run_menu_loop(&back_selection, running, 0x83e, help_back_title,
                                       help_back_entries)))
            continue;
        switch (back_selection) {
        case 0: running = 0; break;
        }
    }
    return running;
}

extern unsigned help_selection;
extern const char help_menu_title[];

extern int run_first_help_pages(void);
#pragma aux run_first_help_pages modify exact [eax];
extern int run_second_help_pages(void);
#pragma aux run_second_help_pages modify exact [eax];
extern int run_help_submenu(void);
#pragma aux run_help_submenu modify exact [eax];

int run_help_menu(void)
{
    int running = keep_menu_running(1);

    while (running) {
        short tile = menu_background(0x820);
        if (!(running = keep_menu_running(run_menu_loop(
                &help_selection, 4,
                keep_menu_tile_after_arguments(tile, &help_selection, 4, help_menu_title),
                help_menu_title, help_entries))))
            continue;
        switch (help_selection) {
        case 1:
            run_first_help_pages();
            break;
        case 0:
            run_second_help_pages();
            break;
        case 2:
            run_help_submenu();
            break;
        case 3:
            running = keep_menu_running(0);
            break;
        }
    }
    return running;
}
