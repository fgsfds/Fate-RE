#include "sprtmpl.h"

extern char record_icon_error[];
extern void report_game_error(const char *);

int lookup_record_value(short key)
{
    short i;
    long index;
    for (i = 0; (index = i) <= SPRITE_TEMPLATE_COUNT - 1; i++)
        if (sprite_templates[index].picnum == key)
            return sprite_templates[index].type;
    report_game_error(record_icon_error);
    return -1;
}
