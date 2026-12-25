/* Typed control for route_sectors.c. Watcom matches the board setup and
 * waypoint scan here. The complete function also runs in the route fixture.
 */
typedef unsigned long U32;
#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
#pragma pack()
typedef char CheckSpriteStride[sizeof(Sprite) == 44 ? 1 : -1];

extern Sprite sprite[];
#include "routes.h"

extern void select_sprite_path_target(int, long, long, short, int, const Point *,
                                      const short *, const unsigned char *, short,
                                      long, long, unsigned char, Point *);
#pragma aux select_sprite_path_target parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

extern long exit_index(long);
#pragma aux exit_index = "" parm [esi] value [esi] modify exact [];

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define ROUTE(a, b) (route_zone_routes + (a) * (route_last_zone + 1))[b]
#define MOVE(index) \
    select_sprite_path_target(spr, target_x, target_y, target_sector, (index), \
        route_records[current].points, route_records[current].sectors, \
        route_records[current].next_hops, route_records[current].width, \
        route_records[current].floor_delta, route_records[current].ceiling_delta, \
        step, &actor_route_cache[actor])

void route_actor_toward_target(short actor, long target_x, long target_y, short target_sector)
{
    short i, j, zone, spr, current, destination, sector, exit, next, point;
    long left, right, top, bottom, x, y, player_x, player_y;
    unsigned char step;

    if (route_loaded_board != route_current_board) {
        route_loaded_board = route_current_board;
        for (j = 0; (long)j < 500; ++j)
            actor_route_cache[j].x = -1;

        switch (route_current_board) {
        ROUTE_BOARDS(INIT_BOARD)
        }

        for (zone = 0; zone <= route_last_zone; ++zone) {
            /* X alone marks the end. Entry 50 is still a valid point. */
            for (j = 0; (long)j <= 50; ++j) {
                x = route_records[zone].points[j].x;
                if (x == -1L)
                    goto found_end;
                y = route_records[zone].points[j].y;
                updatesector(x, y, &sector);
                if (sector < 0) {
                    format_route_error(route_error_buffer, route_bad_waypoint, zone, j, x, y);
                    report_route_error(route_error_buffer);
                }
                sector_list(route_records[zone].sectors)[waypoint_index(j)] = sector;
            }
            format_route_error(route_error_buffer, route_missing_terminator, zone);
            report_route_error(route_error_buffer);
        found_end:
            ;
        }
    }

    /* The original assumes both points lie inside a zone.
     * The last matching rectangle wins on overlaps. */
    spr = route_actor_sprite[actor];
    if ((long)(short)(sprite[spr].extra & 0x4000))
        return;
    step = route_actor_sequence[actor];
    player_x = sprite[spr].x;
    player_y = sprite[spr].y;
    for (i = 0; i <= route_last_zone; ++i) {
        long x1, x2, y1, y2;
        x1 = route_zone_bounds[i].x1;
        x2 = route_zone_bounds[i].x2;
        left = MIN(x1, x2);
        right = MAX(x1, x2);
        y1 = route_zone_bounds[i].y1;
        y2 = route_zone_bounds[i].y2;
        top = MIN(y1, y2);
        bottom = MAX(y1, y2);
        if (left <= target_x && right >= target_x && top <= target_y && bottom >= target_y)
            destination = i;
        if (player_x >= left && player_x <= right && player_y >= top && player_y <= bottom)
            current = i;
    }

    if (current == destination) {
        MOVE(-1);
        return;
    }
    exit = ROUTE(current, destination).exit_index - 1;
    {
        Point *p = route_records[current].points + exit_index(exit);
        x = p->x;
        y = p->y;
    }
    if (absolute_long((long)((U32)x - (U32)player_x)) < 256 &&
        absolute_long((long)((U32)y - (U32)player_y)) < 256) {
        next = ROUTE(current, destination).dest_zone - 1;
        point = ROUTE(current, destination).dest_index - 1;
        x = route_records[next].points[point].x;
        y = route_records[next].points[point].y;
        sector = route_records[next].sectors[point];
        sprite[spr].z += (U32)route_sector_floor_z[10 * sector] -
                         route_sector_floor_z[10 * sprite[spr].sectnum];
        changespritesect(spr, sector);
        sprite[spr].x = x;
        sprite[spr].y = y;
        actor_route_cache[actor].x = -1;
    } else {
        MOVE(exit);
    }
}
