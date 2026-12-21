/* Continue the waypoint scan in sprite_route_dispatch.c. The actor and
 * destination share its 0x3c-byte frame. frame_slot names the word at ESP.
 */
typedef struct { long x, y; } RoutePoint;
typedef char CheckRoutePoint[sizeof(RoutePoint) == 8 ? 1 : -1];

extern short route_last_zone;
extern unsigned char route_records[], route_sector_lists[];
#define ROUTE_STACK(type, offset) (*(volatile type *)((char *)&frame_slot + (offset)))
#define ROUTE_POINTS(offset) (*(long **)(route_records + (offset)))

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

extern short route_actor_sprite[];
extern short route_sprite_extra[];
extern unsigned char route_actor_sequence[];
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
extern long *route_zone_bounds;

extern unsigned char *route_zone_routes;
extern long absolute_long(long);
#pragma aux absolute_long parm [eax] modify exact [eax];

extern unsigned char put_al(unsigned char);
#pragma aux put_al = "" parm [al] value [al] modify exact [];
extern unsigned char put_ah(unsigned char);
#pragma aux put_ah = "" parm [ah] value [ah] modify exact [];

typedef struct {
    long waypoint, next;
} RouteCacheEntry;
extern RouteCacheEntry actor_route_cache[];
extern unsigned char route_ceiling_offsets[], route_floor_offsets[], route_widths[], route_next_hops[];
#define ROUTE_VALUE(type, column, offset) (*(type *)(route_##column + (offset)))
/* The path selector removes the nine arguments staged by either entry. */
extern void push_path_argument(long);
#pragma aux push_path_argument = "" parm routine [] modify exact [];
extern short route_sprite_sector[];
extern long route_sprite_z[], route_sector_floor_z[];
#define SPRITE_AT(type, field, offset) (*(type *)((char *)route_sprite_##field + (offset)))
#define FLOOR_AT(offset) (*(long *)((char *)route_sector_floor_z + (offset)))
extern short get_dx(void);
#pragma aux get_dx = "" value [dx] modify exact [];
extern void changespritesect(int,int);
#pragma aux changespritesect parm [eax] [edx] modify exact [eax edx];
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
extern void restore_path_frame(void);
#pragma aux restore_path_frame = "add esp,3ch" "pop ebp" "pop edi" "pop esi" "ret" aborts modify exact [];

void route_find_actor_sprite(long frame_slot);
#pragma aux route_find_actor_sprite parm routine [] aborts modify exact [eax ebx ecx edx esi edi];
void route_find_actor_sprite(long frame_slot)
{
    unsigned char *row;
    long column, point, sector_index;
    long actor_x, last_zone, actor_y, sprite, floor_offset;
    RoutePoint *points;
    short *sectors;
    long first_x, second_x, min_x, max_x, left;
    long first_y, second_y, min_y, max_y, zone;

    put_edx(ROUTE_STACK(short, 0xc));
    put_ax(route_actor_sprite[get_edx()]);
    ROUTE_STACK(long, 0x28) = get_eax();
    put_eax(get_ax());
    put_eax(get_eax() * 44);
    put_bx(SPRITE_FIELD(extra, get_eax()));
    put_ebx((short)(get_bx() & 0x4000));
    /* Scripted actors bypass both path-selection cases. */
    if (get_ebx() != 0)
        goto done;
    put_dl(route_actor_sequence[get_edx()]);
    ROUTE_STACK(unsigned char, 0x38) = get_dl();
    put_edx(SPRITE_FIELD(x, get_eax()));
    put_eax(SPRITE_FIELD(y, get_eax()));
    put_ecx(0);
    ROUTE_STACK(long, 0x1c) = get_eax();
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

    zone = get_ecx();
    if (left > ROUTE_STACK(long, 8))
        goto check_actor;
    if (get_edi() < ROUTE_STACK(long, 8))
        goto check_actor;
    if (get_esi() > ROUTE_STACK(long, 4))
        goto check_actor;
    if (get_eax() < ROUTE_STACK(long, 4))
        goto check_actor;
    ROUTE_STACK(long, 0x34) = zone;
check_actor:
    if (get_edx() < left || get_edx() > get_edi())
        goto advance;
    put_edi(ROUTE_STACK(long, 0x1c));
    if (get_esi() > get_edi() || get_ebx() < get_edi())
        goto advance;
    ROUTE_STACK(long, 0x2c) = get_ecx();
advance:
    put_ecx(get_ecx() + 1);
check_bounds:
    put_bx(route_last_zone);
    if (get_cx() <= get_bx())
        goto read_bounds;

    /* The direct path can reuse EDX and BX. The other path needs both. */
    actor_x = get_edx();
    last_zone = get_ebx();
    put_eax(ROUTE_STACK(long, 0x2c));
    /* A shared zone takes the direct path to the target. */
    if (get_ax() == ROUTE_STACK(short, 0x34)) {
        put_eax(ROUTE_STACK(short, 0xc));
        put_eax(get_eax() << 3);
        put_eax(get_eax() + (long)actor_route_cache);
        push_path_argument(get_eax());
        put_eax(0);
        put_al(ROUTE_STACK(unsigned char, 0x3c));
        push_path_argument(get_eax());
        put_eax(ROUTE_STACK(short, 0x34));
        put_eax(get_eax() * 22);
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
        put_eax(ROUTE_STACK(short, 0x44));
        push_path_argument(get_ecx());
        put_edx(ROUTE_STACK(long, 0x28));
        put_ebx(ROUTE_STACK(long, 0x24));
        push_path_argument(-1);
        put_ecx(ROUTE_STACK(short, 0x24));
        goto select_target;
    }

    /* Each source/destination pair has a three-byte route record. */
    put_eax((short)last_zone);
    put_ebx(ROUTE_STACK(short, 0x2c));
    put_eax(get_eax() + 1);
    put_ecx(get_ebx());
    put_ecx(get_ecx() * get_eax());
    put_esi(get_ecx());
    put_esi(get_esi() << 2);
    put_eax((long)route_zone_routes);
    put_esi(get_esi() - get_ecx());
    put_ecx(ROUTE_STACK(short, 0x34));
    put_esi(get_esi() + get_eax());

    put_eax(get_ecx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() - get_ecx());
    put_ecx(get_eax());
    put_al(((unsigned char *)get_esi())[get_ecx()]);
    put_ah(0);
    put_eax(get_eax() - 1);
    ROUTE_STACK(long, 0x20) = get_eax();
    put_eax(get_ebx() * 22);
    put_esi(ROUTE_STACK(short, 0x20));
    put_esi(get_esi() << 3);
    put_edi((long)ROUTE_POINTS(get_eax()));
    put_edi(get_edi() + get_esi());
    put_eax(((long *)get_edi())[0]);
    put_eax(get_eax() - actor_x);
    put_edi(((long *)get_edi())[1]);
    /* Crossing requires both deltas to be strictly less than 256. */
    if (absolute_long(get_eax()) >= 256)
        goto move_to_exit;
    actor_y = ROUTE_STACK(long, 0x1c);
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
    put_eax(get_eax() * 22);
    put_ebx(get_ebx() - 1);
    put_edx(get_bx());
    point = put_ebx(get_edx());
    points = (RoutePoint *)put_edi((long)ROUTE_POINTS(get_eax()));
    sprite = ROUTE_STACK(short, 0x28);
    sector_index = hold_waypoint_x(points[point].x, point);
    put_edi(points[point].y);
    put_ebx(sprite * 44);
    sectors = (short *)put_eax((long)*(short **)(route_sector_lists + get_eax()));
    destination_sector(sectors[sector_index]);
    put_edx(SPRITE_AT(short, sector, get_ebx()));
    ROUTE_STACK(long, 0x24) = get_eax();

    /* Keep the sprite at the same height relative to the new sector floor. */
    put_eax(get_edx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() + get_edx());
    put_eax(get_eax() << 3);
    put_edx(ROUTE_STACK(short, 0x24));
    ROUTE_STACK(long, 0x10) = get_eax();
    put_eax(get_edx());
    put_eax(get_eax() << 2);
    put_eax(get_eax() + get_edx());
    put_eax(route_sector_floor_z[get_eax()*2]);
    ROUTE_STACK(long, 0x18) = get_eax();
    put_eax(ROUTE_STACK(long, 0x10));
    put_ecx(ROUTE_STACK(long, 0x18));
    put_eax(FLOOR_AT(get_eax()));
    put_ecx(get_ecx() - get_eax());
    put_eax(get_ecx());
    put_ecx(SPRITE_AT(long, z, get_ebx()));
    put_ecx(get_ecx() + get_eax());
    put_eax(sprite);
    SPRITE_AT(long, z, get_ebx()) = get_ecx();
    changespritesect(get_eax(), get_edx());
    put_eax(ROUTE_STACK(short, 0xc));
    SPRITE_AT(long, x, get_ebx()) = get_esi();
    put_esi(-1);
    SPRITE_AT(long, y, get_ebx()) = get_edi();
    actor_route_cache[get_eax()].waypoint = get_esi();
    goto done;

move_to_exit:
    put_eax(ROUTE_STACK(short, 0xc));
    put_eax(get_eax() << 3);
    put_eax(get_eax() + (long)actor_route_cache);
    push_path_argument(get_eax());
    put_eax(0);
    put_al(ROUTE_STACK(unsigned char, 0x3c));
    push_path_argument(get_eax());
    put_eax(ROUTE_STACK(short, 0x34));
    put_eax(get_eax() * 22);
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
    put_eax(ROUTE_STACK(short, 0x38));
    push_path_argument(get_esi());
    put_ebx(ROUTE_STACK(long, 0x20));
    put_edx(ROUTE_STACK(long, 0x24));
    push_path_argument(get_edi());
    put_ecx(ROUTE_STACK(short, 0x20));
    push_path_argument(get_eax());
    put_eax(ROUTE_STACK(short, 0x4c));
select_target:
    select_sprite_path_target();
done:
    restore_path_frame();
}
