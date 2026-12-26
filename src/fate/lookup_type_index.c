#include "sprtmpl.h"

extern char record_type_error[];
extern void report_game_error(const char *);

int lookup_type_index(short type)
{
    long index;
    short i;
    for (i = 0; (index = i) <= SPRITE_TEMPLATE_COUNT - 1; i++)
        if (sprite_templates[index].type == type)
            return index;
    report_game_error(record_type_error);
    return -1;
}
