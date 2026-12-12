/* The active path refreshes the visibility timer. The scanning path
 * keeps the visibility result live while computing the view angle.
 * Pass the player coordinates on the stack before the sprite registers.
 * Only the selected ranges are placed. In the EBP variants the caller
 * retains its own scratch loads in place of the private EDI operations. */
extern volatile long player_x, player_y, player_z;
extern volatile short player_sector, advance_clock;
extern volatile unsigned char actor_visibility_timer[];
extern volatile char sprite_x[], sprite_y[], sprite_z_base[], sprite_sector[], sprite_angle[];
extern void pass(long);
#pragma aux pass = "" parm routine [] modify exact [];
extern int cansee(long, long, long, int);
#pragma aux cansee parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx]
extern int getangle(long, long);
#pragma aux getangle parm [eax] [edx] modify exact [eax edx]
extern int absolute_int(int);
#pragma aux absolute_int modify exact [eax]

/* No-code bindings for the register values shared with the surrounding code. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long from_eax(void);
#pragma aux from_eax = value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern long from_edx(void);
#pragma aux from_edx = value [edx] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern long from_ebx(void);
#pragma aux from_ebx = value [ebx] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern long from_ecx(void);
#pragma aux from_ecx = value [ecx] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = parm [edi] value [edi] modify exact [];
extern long from_edi(void);
#pragma aux from_edi = value [edi] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];

#define FIELD(type, field) (*(volatile type *)(field + offset))
#if PATH == 0
#pragma aux check_sight "active_stack_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#elif PATH == 1
#pragma aux check_sight "active_stack_alt_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#elif PATH == 2
#pragma aux check_sight "active_late_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#elif PATH == 3
#pragma aux check_sight "active_early_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#elif PATH == 4
#pragma aux check_sight "scan_stack_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#elif PATH == 5
#pragma aux check_sight "scan_register_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#else
#pragma aux check_sight "scan_alternate_" parm [esi] [edi] modify exact [eax ebx ecx edx esi edi]
#endif
int check_sight(int actor, int index)
{
#if PATH < 2
    /* At the load, the caller has already pushed the destination sector.
     * The empty pass pragma does not move Watcom's private frame. */
    volatile struct { int sector, actor, sprite; } frame;
#elif PATH == 4
    volatile struct { int actor, sprite; } frame;
#endif
    int offset, visible;
#if PATH >= 4
    unsigned long x, y, sx, sy;
    int heading;
    short facing;
#if PATH == 6
    int magnitude, folded;
#endif
#endif

#if PATH < 2 || PATH == 4
    frame.sprite = index;
#endif
#if PATH == 3
    offset = in_edx((int)(short)index * 44);
#elif PATH == 4
    offset = in_esi((int)(short)frame.sprite * 44);
#endif
    pass(in_eax(player_sector));
#if PATH < 2
    offset = in_eax((int)(short)frame.sprite * 44);
#if PATH == 0
    pass(in_ebx(player_z));
    pass(in_ecx(player_y));
    pass(in_edi(player_x));
#else
    pass(in_edx(player_z));
    pass(in_ebx(player_y));
    pass(in_ecx(player_x));
#endif
#elif PATH == 2 || PATH == 4
    pass(in_eax(player_z));
    pass(in_edx(player_y));
#if PATH == 2
    offset = in_edx((int)(short)index * 44);
#endif
    pass(in_ebx(player_x));
#elif PATH == 3
    pass(in_ecx(player_z));
    pass(in_edi(player_y));
    pass(in_eax(player_x));
#else
    pass(in_ecx(player_z));
    pass(in_esi(player_y));
    offset = in_esi((int)(short)index * 44);
    pass(in_edi(player_x));
#endif

    in_ecx(FIELD(short, sprite_sector));
    in_ebx(FIELD(long, sprite_z_base));
#if PATH == 2 || PATH == 3
    in_eax(FIELD(long, sprite_y));
    in_edi(FIELD(long, sprite_x));
    in_edx(from_eax());
    in_eax(from_edi());
#else
    in_edx(FIELD(long, sprite_y));
    in_eax(FIELD(long, sprite_x));
#endif
    visible = cansee(from_eax(), from_edx(), from_ebx(), from_ecx());
#if PATH < 4
    if (in_eax((short)visible) == 1)
        actor_visibility_timer[actor] = 30;
    else if (advance_clock)
        --actor_visibility_timer[actor];
    return actor_visibility_timer[actor];
#else
#if PATH == 4
    y = in_edx(player_y);
    in_ebx(visible);
    sy = in_ecx(FIELD(long, sprite_y));
    sx = in_edi(FIELD(long, sprite_x));
    x = in_eax(player_x);
    y = in_edx(y - sy);
    x = in_eax(x - sx);
#else
#if PATH == 5
    in_ebx(visible);
#else
    in_ecx(visible);
#endif
    sy = in_edx(FIELD(long, sprite_y));
    y = in_eax(player_y);
    y = in_eax(y - sy);
#if PATH == 5
    sx = in_ecx(FIELD(long, sprite_x));
#else
    sx = in_ebx(FIELD(long, sprite_x));
#endif
    y = in_edx(y);
    x = in_eax(player_x);
    x = in_eax(x - sx);
#endif
    heading = getangle(x, y);
    facing = in_dx(FIELD(short, sprite_angle));
#if PATH == 5
    return in_eax((short)heading) - in_edx(facing);
#elif PATH == 6
    heading = in_ebx((short)heading);
    heading = absolute_int(in_ebx(heading - in_eax(facing)));
    magnitude = in_ebx((short)heading);
    folded = in_edx(heading);
    if (magnitude > 1024)
        folded = 2047 - heading;
    return (short)in_edx(folded);
#else
    return (short)heading - facing;
#endif
#endif
}
