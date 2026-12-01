/* Compiler context for select_sprite_path_target slices, loaded 0x19c7d.
 * Watcom 10.5 32-bit C: int/long/pointer 32 bits, short 16 bits.
 * The registry links verified slices from this context into the original routine.
 * No instructions are supplied by this source.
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
typedef struct PathFrame {
    volatile long target_y, target_x;
    long origin_y, origin_x;
    int sprite, destination_index, sprite_waypoint;
} PathFrame;
void select_sprite_path_target(int sprite_raw, long target_x, long target_y,
                              short target_sector_raw, volatile int destination_waypoint,
                              const PathPoint *points, const short *point_sectors,
                              const unsigned char *next_hops, short route_width,
                              long floor_offset, long ceiling_offset,
                              unsigned char move_scale, PathPoint *cached_target);
#pragma aux select_sprite_path_target parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];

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
    short origin_sector;
    short ceiling_visible, floor_visible;
    int visible;
    long radius, best_distance, distance, dx, dy;
    long floor_trace_offset, cache_x;
    int floor_destination_sector;
    unsigned index;
    short selected_waypoint;
    int scan;
    short selected_sector;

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
            (int)origin_sector, frame.target_x, frame.target_y,
            PATH_ADD(PATH_FLOOR(floor_destination_sector), floor_trace_offset),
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
    frame.target_x = points[selected_waypoint].x;
    frame.target_y = points[selected_waypoint].y;
    selected_sector = point_sectors[selected_waypoint];
    if ((short)cansee(frame.origin_x, frame.origin_y,
               PATH_ADD(PATH_FLOOR(origin_sector), floor_offset),
               (int)origin_sector, frame.target_x, frame.target_y,
               PATH_ADD(PATH_FLOOR(selected_sector), floor_offset),
               (int)selected_sector) != 1)
        selected_waypoint = (short)frame.sprite_waypoint;

    /* Reload even a successfully traced waypoint after the external call. */
    frame.target_x = points[selected_waypoint].x;
    frame.target_y = points[selected_waypoint].y;

check_cache_distance:
    cache_x = frame.target_x;
    dx = PATH_SUB(frame.origin_x, cache_x);
    dy = PATH_SUB(frame.origin_y, frame.target_y);
    distance = integer_square_root(PATH_SQUARED_DISTANCE(dx, dy));
    if (distance > 2400 || distance < 128) {
        cached_target->x = -1;
    } else {
        cached_target->x = cache_x;
        cached_target->y = frame.target_y;
    }
move_sprite:
    move_sprite_toward_target((int)(short)frame.sprite,
                             frame.target_x, frame.target_y, (unsigned int)move_scale);
}
