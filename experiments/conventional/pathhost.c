/* Link harness for the board route initializers. The last sector list
 * starts at offset 0x10c2 and holds 24 two-byte sector numbers. */
#include "navdata.h"

unsigned char board_path_sectors[0x10c2 + 24 * sizeof(short)];

#define BOARDS(X) \
    X(_01) X(_02) X(_03) X(_04) X(_05) X(_06) X(_07) X(_08) X(_09) X(_10) \
    X(_11) X(_12) X(_13) X(_14) X(_15) X(_16) X(_17) X(_18) X(_19) X(_20) \
    X(_21) X(_22) X(_23) X(_24) X(_25)

typedef void BoardInitializer(short *, unsigned char **, unsigned char **, RouteRecord *);
#define DECLARE(n) extern BoardInitializer initialize_sprite_path_board##n;
BOARDS(DECLARE)
#define ADDRESS(n) initialize_sprite_path_board##n,
static BoardInitializer *boards[] = { BOARDS(ADDRESS) };

int main(void)
{
    RouteRecord routes[24];
    unsigned char *descriptors, *waypoints;
    short limit;
    unsigned i;

    for (i = 0; i < sizeof(boards) / sizeof(boards[0]); ++i) {
        boards[i](&limit, &descriptors, &waypoints, routes);
        if (limit < 0 || limit >= 24 || routes[limit].width < 1)
            return 1;
    }
    return 0;
}
