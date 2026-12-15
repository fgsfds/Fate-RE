/* Actor destination selection and movement. The placing caller supplies
 * the stack frame and continues at the visibility check. Empty bindings
 * describe registers shared across the original calls. */
extern volatile char actor_x[], actor_y[], actor_sector[];
/* Actor waypoint records contain first and next. Path points are long x/y pairs. */
extern volatile char startup_actor_waypoints[], patrol_points[];
extern volatile unsigned char actor_kind[];
extern void updatesector(long, long, short *);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax ebx edx]
extern void move_actor(int, long, long);
#pragma aux move_actor parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx]
extern void pass(int);
#pragma aux pass = "" parm routine [] modify exact [];
#define WORD(name, i) (*(volatile short *)(name + (i)))
#define LONG(name, i) (*(volatile long *)(name + (i)))
extern int in_eax(int);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern int in_ecx(int);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern int in_esi(int);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern int in_edi(int);
#pragma aux in_edi = parm [edi] value [edi] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [];

extern unsigned char in_al(unsigned char);
#pragma aux in_al = parm [al] value [al] modify exact [];
extern int from_eax(void);
#pragma aux from_eax = value [eax] modify exact [];
extern volatile char sprite_tile[];

#if PATH == 0
#pragma aux follow_route parm [edx] modify exact [eax ebx ecx edx esi edi]
void follow_route(int tile)
{
    int slot, point, sector, x, y;
    char *base;
    /* Both fields refer to the existing caller frame. */
    volatile struct { int actor, sprite; } frame;
    int actor;
    x = in_eax((short)frame.sprite * 44);
    y = in_edx(tile + 5);
    actor = in_edi((short)frame.actor);
    WORD(sprite_tile, x) = (short)y;
    do {
        slot = in_esi(actor);
        slot = in_esi(slot * 4);
        point = in_eax(in_ax(WORD(startup_actor_waypoints, slot + 2)));
        point = in_eax(point * 8);
        x = in_edx(LONG(patrol_points, point));
        LONG(actor_x, slot) = x;
        if (x != -1)
            break;
        WORD(startup_actor_waypoints, slot + 2) = in_ax(WORD(startup_actor_waypoints, slot));
    } while (1);
    base = (char *)in_ebx((int)actor_sector);
    y = in_eax(LONG(patrol_points, point + 4));
    sector = in_ecx(actor * 2);
    in_edx(y);
    base = (char *)in_ebx((int)base + sector);
    LONG(actor_y, slot) = y;
    updatesector(LONG(actor_x, slot), y, (short *)base);
    if (in_ecx(WORD(actor_sector, sector)) != -1 && (in_eax(0), in_al(actor_kind[actor]), from_eax()) != 4) {
        pass(0);
        in_eax(actor);
        pass(0);
        y = in_ebx(LONG(actor_y, slot));
        move_actor(actor, LONG(actor_x, slot), y);
        if (!actor_kind[actor])
            ++WORD(startup_actor_waypoints, slot + 2);
    }
}
#else
/* Four longs per actor, in x, y, first and second parameter order. */
extern volatile char actor_destinations[];
extern int from_ebp(void);
#pragma aux from_ebp = value [ebp] modify exact [];
extern int from_edx(void);
#pragma aux from_edx = value [edx] modify exact [];
extern int from_ebx(void);
#pragma aux from_ebx = value [ebx] modify exact [];

#if PATH == 1
#pragma aux direct_goal "direct_goal_" parm [eax] [edi] [edx] modify exact [eax ebx ecx edx esi edi]
#else
#pragma aux direct_goal "reversed_goal_" parm [eax] [edi] [edx] modify exact [eax ebx ecx edx esi edi]
#endif
void direct_goal(int tile, int sprite, int kind)
{
    /* The first push changes ESP by four before the second argument load.
     * These two frame layouts describe the same caller slots at each load. */
#if PATH == 1
    volatile struct { int actor, first, second, spare; } frame;
#define PUSHED_FIRST frame.second
#else
    volatile struct { int actor, second, first, shifted; } frame;
#define PUSHED_FIRST frame.shifted
#endif
    int slot, point, sector, x, y, arg;
    char *base;
    if (!(unsigned char)kind) {
        x = in_edx((short)sprite * 44);
        WORD(sprite_tile, x) = (short)tile;
    } else {
        y = in_edx(tile);
        x = in_eax((short)sprite * 44);
        WORD(sprite_tile, x) = (short)in_edx(y + 5);
    }
    /* Retain the caller instruction that sets EBP from the actor slot. */
    point = in_edx(from_ebp());
    slot = in_esi(from_ebp());
    point = in_edx(point * 16);
    slot = in_esi(slot * 4);
    LONG(actor_x, slot) = in_eax(LONG(actor_destinations, point));
    y = in_eax(LONG(actor_destinations, point + 4));
    base = (char *)in_ebx((int)actor_sector);
    LONG(actor_y, slot) = y;
    arg = in_eax(LONG(actor_destinations, point + 8));
    sector = in_ecx(from_ebp() * 2);
    frame.first = arg;
    arg = in_eax(LONG(actor_destinations, point + 12));
    base = (char *)in_ebx((int)base + sector);
    frame.second = arg;
    y = in_edx(LONG(actor_y, slot));
    updatesector(LONG(actor_x, slot), y, (short *)base);
    if (in_ecx(WORD(actor_sector, sector)) != -1 &&
        (in_eax(0), in_al(actor_kind[from_ebp()]), from_eax()) != 4) {
        pass(in_edx(frame.second));
        in_ebx(PUSHED_FIRST);
        in_eax(from_ebp());
        pass(from_ebx());
        in_edx(LONG(actor_x, slot));
        in_ebx(LONG(actor_y, slot));
        move_actor(from_eax(), from_edx(), from_ebx());
    }
}
#endif
