/* Watcom emits the 25-entry jump table, cache reset, board initialization
 * and waypoint scan together. The exact build places this through the start
 * of the actor lookup. The rest of this function supplies compiler context.
 * route_sectors.c still owns those instructions in the linked image.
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
typedef struct { long x, y; } Point;
typedef struct { unsigned char exit_index, dest_zone, dest_index; } Hop;
typedef struct { long x1, y1, x2, y2; } Bounds;
#pragma pack(1)
typedef struct {
    Point *points;
    short *sectors;
    unsigned char *next_hops;
    short width;
    long floor_delta, ceiling_delta;
} RouteRecord;
#pragma pack()
typedef char CheckRouteStride[sizeof(RouteRecord) == 22 ? 1 : -1];
extern short route_last_zone, route_actor_sprite[], route_loaded_board;
extern signed char route_current_board;
extern unsigned char route_actor_sequence[];
extern Bounds *route_zone_bounds;
extern Hop *route_zone_routes;
extern RouteRecord route_records[];
extern Point actor_route_cache[];
extern long route_sector_floor_z[];
extern void updatesector(long, long, short *);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void changespritesect(int, int);
#pragma aux changespritesect parm [eax] [edx] modify exact [eax edx];
extern char route_error_buffer[];
extern const char route_bad_waypoint[], route_missing_terminator[];
extern void format_route_error(char *, const char *, ...);
#pragma aux format_route_error parm caller [] modify exact [eax];
extern void report_route_error(const char *);
#pragma aux report_route_error parm [eax] modify exact [eax];
extern long absolute_long(long);
#pragma aux absolute_long parm [eax] modify exact [eax];
extern void select_sprite_path_target(int, long, long, short, int, const Point *,
                                      const short *, const unsigned char *, short,
                                      long, long, unsigned char, Point *);
#pragma aux select_sprite_path_target parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

/* The recovered board symbols run in reverse order. */
#define BOARD(n) \
    extern void initialize_sprite_path_board##n(short *, Hop **, Bounds **, RouteRecord *);
BOARD(_01)
BOARD(_02)
BOARD(_03)
BOARD(_04)
BOARD(_05)
BOARD(_06)
BOARD(_07)
BOARD(_08)
BOARD(_09)
BOARD(_10)
BOARD(_11)
BOARD(_12)
BOARD(_13)
BOARD(_14)
BOARD(_15)
BOARD(_16)
BOARD(_17)
BOARD(_18)
BOARD(_19)
BOARD(_20)
BOARD(_21)
BOARD(_22)
BOARD(_23)
BOARD(_24)
BOARD(_25)
#define INIT(n) \
    initialize_sprite_path_board##n(&route_last_zone, &route_zone_routes, \
                                    &route_zone_bounds, route_records)

/* Empty constraints pin the sector store and the exit index. */
extern long waypoint_index(long);
#pragma aux waypoint_index = "" parm [ebx] value [ebx] modify exact [];
extern short *sector_list(short *);
#pragma aux sector_list = "" parm [esi] value [esi] modify exact [];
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
        case 1: INIT(_25); break;
        case 2: INIT(_24); break;
        case 3: INIT(_23); break;
        case 4: INIT(_22); break;
        case 5: INIT(_21); break;
        case 6: INIT(_20); break;
        case 7: INIT(_19); break;
        case 8: INIT(_18); break;
        case 9: INIT(_17); break;
        case 10: INIT(_16); break;
        case 11: INIT(_15); break;
        case 12: INIT(_14); break;
        case 13: INIT(_13); break;
        case 14: INIT(_12); break;
        case 15: INIT(_11); break;
        case 16: INIT(_10); break;
        case 17: INIT(_09); break;
        case 18: INIT(_08); break;
        case 19: INIT(_07); break;
        case 20: INIT(_06); break;
        case 21: INIT(_05); break;
        case 22: INIT(_04); break;
        case 23: INIT(_03); break;
        case 24: INIT(_02); break;
        case 25: INIT(_01); break;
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

    /* Context only from this point. The original assumes that both points
     * lie inside a zone. The last matching rectangle wins on overlaps. */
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
