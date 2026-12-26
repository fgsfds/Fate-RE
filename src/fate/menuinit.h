#ifndef FATE_MENU_INIT_H
#define FATE_MENU_INIT_H

#include "menurec.h"

#define INIT_ENTRIES(index, entries, records, count) \
    index = 0; \
    do { \
        MenuRecord *record = &records[index]; \
        ++index; \
        entries[index - 1] = record; \
    } while (index < count)

#endif
