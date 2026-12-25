/* Link-only storage and services outside the board navigation group.
 * The dispatcher must pull in every board from the archive on its own. */
#include "routes.h"
#include "bsprite.h"

unsigned char board_path_sectors[0x10c2 + 24 * sizeof(short)];
short route_last_zone, route_actor_sprite[500], route_loaded_board;
signed char route_current_board;
unsigned char route_actor_sequence[500];
Bounds *route_zone_bounds;
Hop *route_zone_routes;
RouteRecord route_records[50];
Point actor_route_cache[500];
spritetype sprite[4096];
long route_sector_floor_z[1024 * 10];
char route_error_buffer[256];
/* The demo's messages live in DATA. Watcom places const arrays in CODE. */
char route_bad_waypoint[] = "waypoint";
char route_missing_terminator[] = "terminator";

void updatesector(long x, long y, short *sector) {}
void changespritesect(int index, int sector) {}
void format_route_error(char *buffer, const char *format, ...) {}
void report_route_error(const char *message) {}
long absolute_long(long value) { return value < 0 ? -value : value; }
void select_sprite_path_target(void) {}
int main(void) { return 0; }
