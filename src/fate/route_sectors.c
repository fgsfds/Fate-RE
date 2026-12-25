/* Route an actor toward a target. The board dispatch, waypoint scan and
 * two calls to the path selector share one Watcom stack frame. The typed
 * control in sprite_route_dispatch.c describes the same decisions without
 * the register constraints used for the original point and sector loads.
 */
#include "routes.h"

typedef char CheckPointStride[sizeof(Point) == 8 ? 1 : -1];

extern unsigned char route_sector_lists[];

typedef struct {
    long old_floor, zone_number, new_floor, actor_y, exit_index;
    long sector, actor_sprite, current, zone, destination, step;
} RouteLocals;
typedef char CheckRouteFrame[sizeof(RouteLocals) == 44 ? 1 : -1];

/* The path selector pops nine arguments. Each staged push moves ESP by
 * four bytes before Watcom reads the next field from the caller's frame. */
#define STAGED(type, field, pushes) (*(volatile type *)((char *)&(field) + 4 * (pushes)))
/* The four saved register arguments precede the locals. Use the same
 * base for all volatile aliases, even as Watcom stages the two calls. */
#define SLOT(type, field, pushes) \
    (*(volatile type *)((char *)&target_sector + (4 + (pushes)) * 4 + \
                       (unsigned)&((RouteLocals *)0)->field))
#define ROUTE_POINTS(offset) (*(long **)((char *)route_records + (offset)))

extern long get_eax(void);
#pragma aux get_eax = "" value [eax] modify exact [];
extern long put_eax(long);
#pragma aux put_eax = "" parm [eax] value [eax] modify exact [];
extern long get_ebx(void);
#pragma aux get_ebx = "" value [ebx] modify exact [];
extern long put_ebx(long);
#pragma aux put_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long get_ecx(void);
#pragma aux get_ecx = "" value [ecx] modify exact [];
extern long put_ecx(long);
#pragma aux put_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long get_edx(void);
#pragma aux get_edx = "" value [edx] modify exact [];
extern long put_edx(long);
#pragma aux put_edx = "" parm [edx] value [edx] modify exact [];
extern long get_esi(void);
#pragma aux get_esi = "" value [esi] modify exact [];
extern long put_esi(long);
#pragma aux put_esi = "" parm [esi] value [esi] modify exact [];
extern long get_edi(void);
#pragma aux get_edi = "" value [edi] modify exact [];
extern long put_edi(long);
#pragma aux put_edi = "" parm [edi] value [edi] modify exact [];
/* WCC386 does not accept EBP as an argument register. Keep these locals
 * live across an empty constraint so the compiler allocates EBP for them. */
extern void retain_frame_value(void);
#pragma aux retain_frame_value = "" modify exact [ebx ecx edx esi edi];
extern short get_cx(void);
#pragma aux get_cx = "" value [cx] modify exact [];
extern short get_ax(void);
#pragma aux get_ax = "" value [ax] modify exact [];

extern short route_sprite_extra[];

extern long route_sprite_x[], route_sprite_y[];
#define SPRITE_FIELD(field, offset) (*(field##_type *)((char *)route_sprite_##field + (offset)))
typedef long x_type;
typedef long y_type;
typedef short extra_type;
extern short put_ax(short);
#pragma aux put_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned char put_dl(unsigned char);
#pragma aux put_dl = "" parm [dl] value [dl] modify exact [];
extern unsigned char get_dl(void);
#pragma aux get_dl = "" value [dl] modify exact [];
extern short put_bx(short);
#pragma aux put_bx = "" parm [bx] value [bx] modify exact [];
extern short get_bx(void);
#pragma aux get_bx = "" value [bx] modify exact [];

extern unsigned char put_al(unsigned char);
#pragma aux put_al = "" parm [al] value [al] modify exact [];
extern unsigned char put_ah(unsigned char);
#pragma aux put_ah = "" parm [ah] value [ah] modify exact [];

extern unsigned char route_ceiling_offsets[], route_floor_offsets[], route_widths[], route_next_hops[];
#define ROUTE_VALUE(type, column, offset) (*(type *)((char *)route_##column + (offset)))
/* The path selector removes the nine arguments staged by either entry. */
extern void push_path_argument(long);
#pragma aux push_path_argument = "" parm routine [] modify exact [];
extern short route_sprite_sector[];
extern long route_sprite_z[];
#define SPRITE_AT(type, field, offset) (*(type *)((char *)route_sprite_##field + (offset)))
#define FLOOR_AT(offset) (*(long *)((char *)route_sector_floor_z + (offset)))
extern short get_dx(void);
#pragma aux get_dx = "" value [dx] modify exact [];

extern unsigned char put_bl(unsigned char);
#pragma aux put_bl = "" parm [bl] value [bl] modify exact [];
/* The same point selects a coordinate pair and a 16-bit sector.
 * Hold X in ESI until the sector change and keep the index in EDX. */
extern long hold_waypoint_x(long x, long index);
#pragma aux hold_waypoint_x = "" parm nomemory [esi] [edx] value [edx] modify exact [];
/* AX replaces only the low word of the saved sector-list address. */
extern void destination_sector(short);
#pragma aux destination_sector = "" parm nomemory [ax] modify exact [eax];
extern void select_sprite_path_target(void);
#pragma aux select_sprite_path_target modify exact [eax ebx ecx edx esi edi];

void route_actor_toward_target(short actor, long target_x, long target_y, short target_sector)
{
    short j;
    long x, y;
    unsigned char *row;
    long far_y, column, point, sector_index;
    long actor_x, last_zone, actor_y, sprite_index, floor_offset;
    Point *points;
    short *sectors;
    long first_x, second_x, min_x, max_x, left;
    long first_y, second_y, min_y, max_y, found_zone;

    RouteLocals path;

    if (route_loaded_board != route_current_board) {
        route_loaded_board = route_current_board;
        for (j = 0; (long)j < 500; ++j)
            actor_route_cache[j].x = -1;

        switch (route_current_board) {
        ROUTE_BOARDS(INIT_BOARD)
        }

        for (path.zone = put_ebx(0); (short)path.zone <= route_last_zone; ++path.zone) {
            /* X alone marks the end. Entry 50 is still a valid point. */
            for (j = 0; (long)j <= 50; ++j) {
                path.zone_number = (short)path.zone;
                x = route_records[path.zone_number].points[j].x;
                if (x == -1L)
                    goto found_end;
                y = route_records[path.zone_number].points[j].y;
                updatesector(x, y, (short *)&path.sector);
                if (*(short *)&path.sector < 0) {
                    format_route_error(route_error_buffer, route_bad_waypoint,
                                       path.zone_number, j, put_esi(x), y);
                    report_route_error(route_error_buffer);
                }

                {
                    long record, column;
                    short *entries;
                    /* Reload the zone after a possible error report. */
                    record = put_eax(put_eax((short)path.zone) * sizeof(RouteRecord));
                    column = waypoint_index(j);
                    entries = sector_list(((RouteRecord *)((char *)route_records + record))->sectors);
                    entries[column] = *(short *)&path.sector;
                }
            }
            format_route_error(route_error_buffer, route_missing_terminator, (short)path.zone);
            report_route_error(route_error_buffer);
        found_end:
            ;
        }
    }

    /* Scripted actors bypass both path-selection cases. */
    put_edx(actor);
    put_ax(route_actor_sprite[get_edx()]);
    SLOT(long, actor_sprite, 0) = get_eax();
    put_eax(get_ax());
    put_eax(get_eax() * 44);
    put_bx(SPRITE_FIELD(extra, get_eax()));
    put_ebx((short)(get_bx() & 0x4000));
    if (get_ebx() != 0)
        goto done;
    put_dl(route_actor_sequence[get_edx()]);
    SLOT(unsigned char, step, 0) = get_dl();
    put_edx(SPRITE_FIELD(x, get_eax()));
    put_eax(SPRITE_FIELD(y, get_eax()));
    put_ecx(0);
    SLOT(long, actor_y, 0) = get_eax();
    goto check_bounds;

read_bounds:
    put_eax(get_cx());
    put_ebx((long)route_zone_bounds);
    put_eax(get_eax() << 4);
    put_eax(get_eax() + get_ebx());
    first_x = ((long *)get_eax())[0];
    second_x = ((long *)get_eax())[2];
    /* Either corner may come first. The minimum and maximum share one
     * signed comparison on each axis. Keep the left edge for both tests. */
    if (first_x < second_x)
        min_x = first_x;
    else
        min_x = second_x;
    left = min_x;
    max_x = first_x > second_x ? first_x : second_x;
    put_ebx(first_x);
    put_esi(min_x);
    put_eax(max_x);
    put_edi(get_eax());
    put_eax(get_cx());
    put_ebx((long)route_zone_bounds);
    put_eax(get_eax() << 4);
    put_eax(get_eax() + get_ebx());

    first_y = ((long *)get_eax())[1];
    second_y = ((long *)get_eax())[3];
    if (first_y < second_y)
        min_y = first_y;
    else
        min_y = second_y;
    max_y = first_y > second_y ? first_y : second_y;
    /* Keep the first endpoint in EBX through both comparisons. */
    put_ebx(first_y);
    put_esi(min_y);
    put_eax(max_y);
    put_ebx(get_eax());

    far_y = get_eax();
    found_zone = get_ecx();
    if (left > target_x)
        goto check_actor;
    if (get_edi() < target_x)
        goto check_actor;
    if (get_esi() > target_y)
        goto check_actor;
    if (far_y < target_y)
        goto check_actor;
    SLOT(long, destination, 0) = found_zone;
check_actor:
    if (get_edx() < left || get_edx() > get_edi())
        goto advance;
    put_edi(SLOT(long, actor_y, 0));
    if (get_esi() > get_edi() || get_ebx() < get_edi())
        goto advance;
    SLOT(long, current, 0) = get_ecx();
advance:
    put_ecx(get_ecx() + 1);
check_bounds:
    put_bx(route_last_zone);
    if (get_cx() <= get_bx())
        goto read_bounds;

    /* The direct path can reuse EDX and BX. The other path needs both. */
    actor_x = get_edx();
    last_zone = get_ebx();
    put_eax(SLOT(long, current, 0));

    /* A shared zone takes the direct path to the target. */
    if (get_ax() == SLOT(short, destination, 0)) {
        put_eax(actor);
        put_eax(get_eax() << 3);
        put_eax(get_eax() + (long)actor_route_cache);
        push_path_argument(get_eax());
        put_eax(0);
        put_al(SLOT(unsigned char, step, 1));
        push_path_argument(get_eax());
        put_eax(SLOT(short, current, 2));
        put_eax(get_eax() * sizeof(RouteRecord));
        put_edi(ROUTE_VALUE(long, ceiling_offsets, get_eax()));
        push_path_argument(get_edi());
        floor_offset = ROUTE_VALUE(long, floor_offsets, get_eax());
        retain_frame_value();
        push_path_argument(floor_offset);
        put_edx(ROUTE_VALUE(short, widths, get_eax()));
        push_path_argument(get_edx());
        put_edx(ROUTE_VALUE(long, next_hops, get_eax()));
        push_path_argument(get_edx());
        put_ebx(ROUTE_VALUE(long, sector_lists, get_eax()));
        put_ecx(ROUTE_VALUE(long, records, get_eax()));
        push_path_argument(get_ebx());
        put_eax(SLOT(short, actor_sprite, 7));
        push_path_argument(get_ecx());
        put_edx(STAGED(long, target_x, 8));
        put_ebx(STAGED(long, target_y, 8));
        push_path_argument(-1);
        put_ecx(STAGED(short, target_sector, 9));
        goto select_target;
    }

    /* Each source/destination pair has a three-byte route record. */
    put_eax((short)last_zone);
    put_ebx(SLOT(short, current, 0));
    put_eax(get_eax() + 1);
    put_ecx(get_ebx());
    put_ecx(get_ecx() * get_eax());
    put_esi(get_ecx());
    put_esi(get_esi() << 2);
    put_eax((long)route_zone_routes);
    put_esi(get_esi() - get_ecx());
    put_ecx(SLOT(short, destination, 0));
    put_esi(get_esi() + get_eax());

    put_eax(get_ecx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() - get_ecx());
    put_ecx(get_eax());
    put_al(((unsigned char *)get_esi())[get_ecx()]);
    put_ah(0);
    put_eax(get_eax() - 1);
    SLOT(long, exit_index, 0) = get_eax();
    put_eax(get_ebx() * 22);
    put_esi(SLOT(short, exit_index, 0));
    put_esi(get_esi() << 3);
    put_edi((long)ROUTE_POINTS(get_eax()));
    put_edi(get_edi() + get_esi());
    put_eax(((long *)get_edi())[0]);
    put_eax(get_eax() - actor_x);
    put_edi(((long *)get_edi())[1]);
    /* Crossing requires both deltas to be strictly less than 256. */
    if (absolute_long(get_eax()) >= 256)
        goto move_to_exit;
    actor_y = SLOT(long, actor_y, 0);
    retain_frame_value();
    put_eax(get_edi());
    if (absolute_long(get_eax() - actor_y) >= 256)
        goto move_to_exit;

    put_edx(route_last_zone);
    put_edx(get_edx() + 1);
    put_edx(get_edx() * get_ebx());
    put_eax(get_edx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() - get_edx());
    put_edx(get_eax());
    put_eax((long)route_zone_routes);
    row = (unsigned char *)put_eax(get_eax() + get_edx());

    /* Each three-byte entry stores one-based zone and point indices. */
    column = get_ecx();
    put_edx(0);
    put_dl(row[column + 1]);
    put_ebx(0);
    put_edx(get_edx() - 1);
    put_bl(row[column + 2]);
    put_eax(get_dx());
    put_eax(get_eax() * sizeof(RouteRecord));
    put_ebx(get_ebx() - 1);
    put_edx(get_bx());
    point = put_ebx(get_edx());
    points = (Point *)put_edi((long)ROUTE_POINTS(get_eax()));
    sprite_index = SLOT(short, actor_sprite, 0);
    sector_index = hold_waypoint_x(points[point].x, point);
    put_edi(points[point].y);
    put_ebx(sprite_index * 44);
    sectors = (short *)put_eax((long)*(short **)(route_sector_lists + get_eax()));
    destination_sector(sectors[sector_index]);
    put_edx(SPRITE_AT(short, sector, get_ebx()));
    SLOT(long, sector, 0) = get_eax();

    /* Keep the sprite at the same height relative to the new sector floor. */
    put_eax(get_edx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() + get_edx());
    put_eax(get_eax() << 3);
    put_edx(SLOT(short, sector, 0));
    SLOT(long, old_floor, 0) = get_eax();
    put_eax(get_edx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() + get_edx());
    put_eax(route_sector_floor_z[get_eax()*2]);
    SLOT(long, new_floor, 0) = get_eax();
    put_eax(SLOT(long, old_floor, 0));
    put_ecx(SLOT(long, new_floor, 0));
    put_eax(FLOOR_AT(get_eax()));
    put_ecx(get_ecx() - get_eax());
    put_eax(get_ecx());
    put_ecx(SPRITE_AT(long, z, get_ebx()));
    put_ecx(get_ecx() + get_eax());
    put_eax(sprite_index);
    SPRITE_AT(long, z, get_ebx()) = get_ecx();
    changespritesect(get_eax(), get_edx());
    put_eax(actor);
    SPRITE_AT(long, x, get_ebx()) = get_esi();
    put_esi(-1);
    SPRITE_AT(long, y, get_ebx()) = get_edi();
    actor_route_cache[get_eax()].x = get_esi();
    goto done;

move_to_exit:
    put_eax(actor);
    put_eax(get_eax() << 3);
    put_eax(get_eax() + (long)actor_route_cache);
    push_path_argument(get_eax());
    put_eax(0);
    put_al(SLOT(unsigned char, step, 1));
    push_path_argument(get_eax());
    put_eax(SLOT(short, current, 2));
    put_eax(get_eax() * sizeof(RouteRecord));
    put_edx(ROUTE_VALUE(long, ceiling_offsets, get_eax()));
    push_path_argument(get_edx());
    put_ebx(ROUTE_VALUE(long, floor_offsets, get_eax()));
    push_path_argument(get_ebx());
    put_edx(ROUTE_VALUE(short, widths, get_eax()));
    put_ecx(ROUTE_VALUE(long, next_hops, get_eax()));
    push_path_argument(get_edx());
    put_esi(ROUTE_VALUE(long, sector_lists, get_eax()));
    put_edi(ROUTE_VALUE(long, records, get_eax()));
    push_path_argument(get_ecx());
    put_eax(SLOT(short, exit_index, 6));
    push_path_argument(get_esi());
    put_ebx(STAGED(long, target_y, 7));
    put_edx(STAGED(long, target_x, 7));
    push_path_argument(get_edi());
    put_ecx(STAGED(short, target_sector, 8));
    push_path_argument(get_eax());
    put_eax(SLOT(short, actor_sprite, 9));
select_target:
    select_sprite_path_target();
done:
    return;
}
