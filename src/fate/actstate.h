#ifndef ACTSTATE_H
#define ACTSTATE_H
#include "acttempl.h"

/* Fixed GAMEDATA fields shared by the startup defaults and both transfers. */
extern short effect_count, effect_speed, status_flag, status_left_tenths, toggled_mode;
extern short item_enabled[8], item_stock[8], item_alternate_stock[8];
extern short player_action, loop_toggle_b, advance_clock;
typedef struct { long x, y; } Waypoint;
extern Waypoint patrol_points[256];
#endif
