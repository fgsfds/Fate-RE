/* Select a visible waypoint or reuse a cached position, loaded at 0x19c7d.
 * Watcom 10.5 uses 32-bit coordinates, 16-bit sectors and a 32-byte frame.
 * Each pass compiles the complete algorithm. The default pass keeps the
 * earlier placements. The trace passes expose two argument schedules.
 * The cache pass uses short waypoint indices and fewer register constraints.
 * See tools/sprite_path_layout.py for the exact contributions.
 *
 * Binding aliases (ASM equ -> loaded address):
 * integer_square_root_  0x4ca38 -> 0x4ca38 (relative CODE call)
 * absolute_int_         0x6032c -> 0x6032c (relative CODE call)
 * cansee_               0x50d33 -> 0x50d33 (relative CODE call)
 * report_error_         0x26a03 -> 0x26a03 (relative CODE call)
 * move_sprite_toward_target_ 0x197f8 -> 0x197f8 (relative CODE call)
 * sprite_x_             0x2040a0 -> 0x2840a0
 * sprite_y_             0x2040a4 -> 0x2840a4
 * sprite_sector_        0x2040b8 -> 0x2840b8
 * sector_ceiling_z_     0x27c3a4 -> 0x2fc3a4
 * sector_floor_z_       0x27c3a8 -> 0x2fc3a8
 * destination_scan_limit_message_   0x2d8 -> 0x802d8
 * destination_search_limit_message_ 0x2f9 -> 0x802f9
 * sprite_scan_limit_message_        0x325 -> 0x80325
 * sprite_search_limit_message_      0x347 -> 0x80347
 */
typedef struct PathPoint {
    long x, y;
} PathPoint;

/* Each named array is bound directly to the named field of record zero.
 * Sprite fields have a 44-byte record stride; sector fields, 40 bytes. */
extern unsigned char sprite_x[], sprite_y[], sprite_sector[];
extern long sector_ceiling_z[], sector_floor_z[];
extern const char destination_scan_limit_message[];
extern const char destination_search_limit_message[];
extern const char sprite_scan_limit_message[];
extern const char sprite_search_limit_message[];

extern long integer_square_root(long);
#pragma aux integer_square_root parm [eax] value [eax] modify exact [eax];
extern int absolute_int(int);
#pragma aux absolute_int parm [eax] value [eax] modify exact [eax];
extern int cansee(long, long, long, int, long, long, long, int);
#pragma aux cansee parm routine [eax] [edx] [ebx] [ecx] value [eax] \
    modify exact [eax ebx ecx edx];
extern void report_error(const char *);
#pragma aux report_error parm [eax] modify exact [eax];
extern void move_sprite_toward_target(int, long, long, unsigned int);
#pragma aux move_sprite_toward_target parm [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];

/* Unsigned operations model the low-32-bit x86 arithmetic. The casts back to
 * long use Watcom/x86's bit-preserving unsigned-to-signed conversion. */
#define PATH_SUB(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define PATH_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define PATH_SQUARED_DISTANCE(dx, dy) \
    ((long)((unsigned long)(dx) * (unsigned long)(dx) + \
            (unsigned long)(dy) * (unsigned long)(dy)))
#define PATH_CEILING(s) sector_ceiling_z[(long)(short)(s) * 10]
#define PATH_FLOOR(s) sector_floor_z[(long)(s) * 10]

extern int path_eax(int);
#pragma aux path_eax = "" parm nomemory [eax] value [eax] modify exact [];
extern short path_esi(unsigned);
#pragma aux path_esi = "" parm nomemory [esi] value [si] modify exact [];
extern int path_edx(int);
#pragma aux path_edx = "" parm nomemory [edx] value [edx] modify exact [];
extern long path_ebx(long);
#pragma aux path_ebx = "" parm nomemory [ebx] value [ebx] modify exact [];
extern PathPoint *path_pointer_eax(PathPoint *);
#pragma aux path_pointer_eax = "" parm nomemory [eax] value [eax] modify exact [];
extern long path_target_y_ecx(long);
#pragma aux path_target_y_ecx = "" parm nomemory [ecx] value [ecx] modify exact [];
extern long path_target_x_esi(long);
#pragma aux path_target_x_esi = "" parm nomemory [esi] value [esi] modify exact [];
extern const PathPoint *path_point_edx(const PathPoint *);
#pragma aux path_point_edx = "" parm nomemory [edx] value [edx] modify exact [];
extern const unsigned char *path_hops_ebx(const unsigned char *);
#pragma aux path_hops_ebx = "" parm nomemory [ebx] value [ebx] modify exact [];

#if defined(PATH_CACHE)
/* Leave the two distance searches to the allocator in the cache pass. */
#define path_eax(v) (v)
#define path_edx(v) (v)
#define path_esi(v) (v)
#define path_ebx(v) (v)
#define path_target_y_ecx(v) (v)
#define path_target_x_esi(v) (v)
#define path_point_edx(v) (v)
#define path_hops_ebx(v) (v)
#define select_sprite_path_target cache_sprite_target
#elif defined(PATH_TRACE)
/* These constraints keep the point index and sector address in separate
 * registers. No helper below supplies an instruction. */
extern long path_edi(long);
#pragma aux path_edi = "" parm nomemory [edi] value [edi] modify exact [];
extern PathPoint *path_cache_edx(PathPoint *);
#pragma aux path_cache_edx = "" parm nomemory [edx] value [edx] modify exact [];
extern const short *path_sectors_ecx(const short *);
#pragma aux path_sectors_ecx = "" parm nomemory [ecx] value [ecx] modify exact [];
extern const short *path_sector_edi(const short *);
#pragma aux path_sector_edi = "" parm nomemory [edi] value [edi] modify exact [];
extern short path_sector_di(short);
#pragma aux path_sector_di = "" parm nomemory [di] value [di] modify exact [];
#if PATH_TRACE == 2
#define select_sprite_path_target reload_trace_sector
#else
#define select_sprite_path_target trace_sprite_target
#endif
#endif

typedef struct PathFrame {
#ifdef PATH_CACHE
    long target_y, target_x;
    long origin_y, origin_x;
    int sprite;
    short destination_index, sprite_waypoint;
#else
    volatile long target_y, target_x;
    long origin_y, origin_x;
    int sprite, destination_index, sprite_waypoint;
#endif
} PathFrame;

void select_sprite_path_target(int sprite_raw, long target_x, long target_y,
                              short target_sector_raw, volatile int destination_waypoint,
                              const PathPoint *points, const short *point_sectors,
                              const unsigned char *next_hops, short route_width,
                              long floor_offset, long ceiling_offset,
                              unsigned char move_scale, PathPoint *cached_target);
#if defined(PATH_CACHE)
#pragma aux cache_sprite_target parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
#elif PATH_TRACE == 2
#pragma aux reload_trace_sector parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
#elif PATH_TRACE == 1
#pragma aux trace_sprite_target parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
#else
#pragma aux select_sprite_path_target parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
#endif

void select_sprite_path_target(int sprite_raw, long target_x, long target_y,
                              short target_sector_raw, volatile int destination_waypoint,
                              const PathPoint *points, const short *point_sectors,
                              const unsigned char *next_hops, short route_width,
                              long floor_offset, long ceiling_offset,
                              unsigned char move_scale, PathPoint *cached_target)
{
    long sprite_offset, origin_y_pending;
    const PathPoint *point;
    long point_x, point_y;
    long route_row;
    int route_column;
    const unsigned char *hops;
    PathFrame frame;
#if PATH_TRACE == 2
    volatile short origin_sector;
#else
    short origin_sector;
#endif
    short ceiling_visible, floor_visible;
    int visible;
    long radius, best_distance, distance, dx, dy;
    long floor_trace_offset, cache_x;
    int floor_destination_sector;
    unsigned index;
    short selected_waypoint;
    int scan;
#ifdef PATH_TRACE
    int selected_sector;
    long selected, displacement, selected_x, selected_y;
    const short *sectors, *sector_addr;
#else
    short selected_sector;
#endif

    frame.sprite = sprite_raw;
    frame.target_x = target_x;
    frame.target_y = target_y;
    ceiling_offset = path_ebx(ceiling_offset);
    sprite_offset = path_eax((long)(short)sprite_raw * 44);
    frame.origin_x = path_edx(*(long *)(sprite_x + sprite_offset));
    origin_y_pending = path_edx(*(long *)(sprite_y + sprite_offset));
    origin_sector = *(short *)(sprite_sector + sprite_offset);

    /* A populated cache takes priority over the route and direct visibility. */
    cached_target = path_pointer_eax(cached_target);
    frame.origin_y = origin_y_pending;
    dx = cached_target->x;
    if (dx != -1) {
        frame.target_x = dx;
        frame.target_y = cached_target->y;
        goto check_cache_distance;
    }
    if ((short)destination_waypoint != -1)
        goto supplied_destination;

    if (ceiling_offset != 0) {
        ceiling_visible = path_esi(cansee(frame.origin_x, frame.origin_y,
            PATH_ADD(ceiling_offset, path_edx(PATH_CEILING(origin_sector))),
            (int)origin_sector, path_target_x_esi(frame.target_x), path_target_y_ecx(frame.target_y),
            PATH_ADD(PATH_CEILING(target_sector_raw), ceiling_offset),
            (int)(short)target_sector_raw));
    } else {
        ceiling_visible = path_esi(1);
    }
    floor_trace_offset = path_ebx(floor_offset);
    if (floor_trace_offset != 0) {
        floor_destination_sector = path_edx(target_sector_raw);
        floor_visible = cansee(frame.origin_x, frame.origin_y,
            PATH_ADD(PATH_FLOOR(origin_sector), floor_offset),
#ifdef PATH_TRACE
            (int)origin_sector, frame.target_x, path_edi(frame.target_y),
            path_eax(PATH_ADD(PATH_FLOOR(floor_destination_sector), floor_trace_offset)),
#else
            (int)origin_sector, frame.target_x, frame.target_y,
            PATH_ADD(PATH_FLOOR(floor_destination_sector), floor_trace_offset),
#endif
            floor_destination_sector);
    } else {
        floor_visible = 1;
    }
    if ((visible = path_edx((short)ceiling_visible)) == 1 && path_eax(floor_visible) == visible)
        goto move_sprite;

    best_distance = 0x7fffffffL;
    radius = 2500;
restart_destination_scan:
    index = 0;
    goto check_destination_scan_limit;
measure_destination_waypoint:
    point = path_point_edx(points + scan);
    point_x = path_eax(point->x);
    if (point_x == -1)
        goto check_destination_search_result;
    point_y = path_ebx(point->y);
    dx = PATH_SUB(frame.target_x, point_x);
    dy = PATH_SUB(frame.target_y, point_y);
    if (absolute_int((int)dx) < radius && absolute_int((int)dy) < radius) {
        dx = (long)((unsigned long)dx * (unsigned long)dx);
        dy = path_eax(dy);
        distance = integer_square_root((long)((unsigned long)dx + (unsigned long)dy * (unsigned long)dy));
        if (distance < best_distance) {
            best_distance = distance;
            frame.destination_index = index;
        }
    }
    ++index;
check_destination_scan_limit:
    if ((scan = path_eax((short)index)) <= 50)
        goto measure_destination_waypoint;
    report_error(destination_scan_limit_message);
check_destination_search_result:
    if (best_distance != 0x7fffffffL)
        goto find_waypoint_near_sprite;
    if (radius >= 20000)
        report_error(destination_search_limit_message);
    radius = PATH_ADD(radius, radius);
    goto restart_destination_scan;

supplied_destination:
    frame.destination_index = destination_waypoint;
find_waypoint_near_sprite:
    best_distance = 0x7fffffffL;
    radius = 2500;
restart_sprite_scan:
    index = 0;
    goto check_sprite_scan_limit;
measure_sprite_waypoint:
    point = path_point_edx(points + scan);
    point_x = path_eax(point->x);
    if (point_x == -1)
        goto check_sprite_search_result;
    point_y = path_ebx(point->y);
    dx = PATH_SUB(frame.origin_x, point_x);
    dy = PATH_SUB(frame.origin_y, point_y);
    if (absolute_int((int)dx) < radius && absolute_int((int)dy) < radius) {
        dx = (long)((unsigned long)dx * (unsigned long)dx);
        dy = path_eax(dy);
        distance = integer_square_root((long)((unsigned long)dx + (unsigned long)dy * (unsigned long)dy));
        if (distance < best_distance) {
            best_distance = distance;
            frame.sprite_waypoint = index;
        }
    }
    ++index;
check_sprite_scan_limit:
    if ((scan = path_eax((short)index)) <= 50)
        goto measure_sprite_waypoint;
    report_error(sprite_scan_limit_message);
check_sprite_search_result:
    if (best_distance == 0x7fffffffL) {
        if (radius >= 20000)
            report_error(sprite_search_limit_message);
        radius = PATH_ADD(radius, radius);
        goto restart_sprite_scan;
    }

    route_row = path_eax((long)route_width * path_edx((short)frame.sprite_waypoint));
    hops = path_hops_ebx(next_hops);
    route_column = path_edx((short)frame.destination_index);
    selected_waypoint = (short)((int)(hops + route_row)[route_column] - 1);
#ifdef PATH_TRACE
    selected = path_eax(selected_waypoint);
    sectors = path_sectors_ecx(point_sectors);
    displacement = path_edi(selected * 2);
    selected_x = path_edx(points[selected].x);
    sector_addr = path_sector_edi((const short *)((const char *)sectors + displacement));
    frame.target_x = selected_x;
    selected_y = points[selected].y;
    selected_sector = path_edx(path_sector_di(*sector_addr));
    frame.target_y = selected_y;
    floor_trace_offset = path_edi(floor_offset);
    if ((int)(short)cansee(frame.origin_x, frame.origin_y,
               PATH_ADD(PATH_FLOOR(origin_sector), floor_trace_offset),
               (int)origin_sector, path_edx(frame.target_x), frame.target_y,
               PATH_ADD(PATH_FLOOR(selected_sector), floor_trace_offset),
#else
    frame.target_x = points[selected_waypoint].x;
    frame.target_y = points[selected_waypoint].y;
    selected_sector = point_sectors[selected_waypoint];
#ifdef PATH_CACHE
    if ((int)(short)cansee(frame.origin_x, frame.origin_y,
#else
    if ((short)cansee(frame.origin_x, frame.origin_y,
#endif
               PATH_ADD(PATH_FLOOR(origin_sector), floor_offset),
               (int)origin_sector, frame.target_x, frame.target_y,
               PATH_ADD(PATH_FLOOR(selected_sector), floor_offset),
#endif
               (int)selected_sector) != 1)
        selected_waypoint = (short)frame.sprite_waypoint;

    /* Reload even a successfully traced waypoint after the external call. */
    frame.target_x = points[selected_waypoint].x;
    frame.target_y = points[selected_waypoint].y;

check_cache_distance:
#ifdef PATH_TRACE
    dx = path_edx(frame.origin_x);
    cache_x = frame.target_x;
    dx = PATH_SUB(dx, cache_x);
    dy = path_ebx(frame.origin_y);
    dy = PATH_SUB(dy, path_eax(frame.target_y));
#else
    cache_x = frame.target_x;
    dx = PATH_SUB(frame.origin_x, cache_x);
    dy = PATH_SUB(frame.origin_y, frame.target_y);
#endif
    distance = integer_square_root(PATH_SQUARED_DISTANCE(dx, dy));
    if (distance > 2400 || distance < 128) {
        cached_target->x = -1;
    } else {
#ifdef PATH_TRACE
        cached_target = path_cache_edx(cached_target);
#endif
        cached_target->x = cache_x;
        cached_target->y = frame.target_y;
    }
move_sprite:
#ifdef PATH_TRACE
    sprite_raw = path_eax((short)frame.sprite);
    move_sprite_toward_target(sprite_raw,
#else
    move_sprite_toward_target((int)(short)frame.sprite,
#endif
                             frame.target_x, frame.target_y, (unsigned int)move_scale);
}
