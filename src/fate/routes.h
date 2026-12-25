/* Board route data shared by the exact routine and its typed control. */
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
/* One-based board numbers select the initializers in reverse order. */
#define ROUTE_BOARDS(X) \
    X( 1, _25) \
    X( 2, _24) \
    X( 3, _23) \
    X( 4, _22) \
    X( 5, _21) \
    X( 6, _20) \
    X( 7, _19) \
    X( 8, _18) \
    X( 9, _17) \
    X(10, _16) \
    X(11, _15) \
    X(12, _14) \
    X(13, _13) \
    X(14, _12) \
    X(15, _11) \
    X(16, _10) \
    X(17, _09) \
    X(18, _08) \
    X(19, _07) \
    X(20, _06) \
    X(21, _05) \
    X(22, _04) \
    X(23, _03) \
    X(24, _02) \
    X(25, _01)

#define DECLARE_BOARD(number, suffix) \
    extern void initialize_sprite_path_board##suffix(short *, Hop **, Bounds **, RouteRecord *);
ROUTE_BOARDS(DECLARE_BOARD)
#undef DECLARE_BOARD

#define INIT_BOARD(number, suffix) \
    case number: \
        initialize_sprite_path_board##suffix(&route_last_zone, &route_zone_routes, \
                                             &route_zone_bounds, route_records); \
        break;

extern long waypoint_index(long);
#pragma aux waypoint_index = "" parm [ebx] value [ebx] modify exact [];
extern short *sector_list(short *);
#pragma aux sector_list = "" parm [esi] value [esi] modify exact [];
