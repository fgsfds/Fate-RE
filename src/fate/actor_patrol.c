/* Shared actor patrol for seven profile/mode pairs. Modes 3 and 6 follow
 * waypoints. Modes 4 and 5 use a fixed destination with movement parameters.
 * Once engaged, modes 3 and 4 call mode two, the others call mode one. */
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
typedef struct {
    long x, y, parameter_one, parameter_two;
} Destination;
typedef struct { long x, y; } Waypoint;
typedef struct { short first, next; } ActorWaypoints;
typedef short ModeTiles[9];
typedef char check_strides[sizeof(Sprite) == 44 && sizeof(Destination) == 16 &&
                           sizeof(Waypoint) == 8 && sizeof(ActorWaypoints) == 4 ? 1 : -1];

extern Sprite sprite[];
extern Destination actor_destinations[];
extern ActorWaypoints startup_actor_waypoints[];
extern Waypoint patrol_points[];
extern ModeTiles actor_tiles[501];
extern short actor_sprite_index[], actor_sector[];
extern unsigned char actor_engaged[], actor_kind[], actor_sequence_initial[];
extern unsigned char actor_visibility_timer[], actor_has_fired[];
extern short advance_clock, player_sector, player_action;
extern long actor_x[], actor_y[], player_x, player_y, player_z;

#if PROFILE == 1
#define ENGAGED_SEQUENCE 16
#define PATROL_SEQUENCE 6
#define RANGED profile_one_mode_two
#define APPROACH profile_one_mode_one
#if MODE == 3
#define PATROL profile_one_mode_three
#define REACTION_TILE 95
#elif MODE == 4
#define PATROL profile_one_mode_four
#define REACTION_TILE 95
#elif MODE == 5
#define PATROL profile_one_mode_five
#define REACTION_TILE 64
#elif MODE == 6
#define PATROL profile_one_mode_six
#define REACTION_TILE 64
#endif
#elif PROFILE == 2
#define ENGAGED_SEQUENCE 8
#define PATROL_SEQUENCE 8
#define RANGED profile_two_mode_two
#define APPROACH profile_two_mode_one
#if MODE == 3
#define PATROL profile_two_mode_three
#define REACTION_TILE 59
#elif MODE == 4
#define PATROL profile_two_mode_four
#define REACTION_TILE 45
#elif MODE == 5
#define PATROL profile_two_mode_five
#define REACTION_TILE 95
#endif
#endif

#ifndef PATROL
#error Unknown actor profile or mode
#endif
#define FIXED_DESTINATION (MODE == 4 || MODE == 5)
#define RANGED_RESPONSE (MODE == 3 || MODE == 4)

extern void RANGED(short, short, long, long, long, short, short);
extern void APPROACH(short, short);
extern void updatesector(long, long, short *);
extern void move_actor(int, long, long, int, long, long);
extern short cansee(long, long, long, short, long, long, long, short);
extern short getangle(long, long);
extern int abs(int), rand(void);
extern long labs(long);
extern void play_sound(int, long, long, int);

#define DELTA(a, b) ((long)((U32)(a) - (U32)(b)))
#define PLAYER_VISIBLE() cansee(sprite[slot].x, sprite[slot].y, sprite[slot].z, \
                                sprite[slot].sectnum, player_x, player_y, player_z, player_sector)
#define CLOSE_TO_PLAYER(limit) (labs(DELTA(player_x, sprite[slot].x)) <= (limit) && \
                                labs(DELTA(player_y, sprite[slot].y)) <= (limit))
#define ALERT(base, count) play_sound((base) + rand() % (count), sprite[slot].x, sprite[slot].y, 4)
#define ENGAGE() do { \
    actor_engaged[actor] = 1; \
    actor_visibility_timer[actor] = 30; \
    switch (actor_tiles[actor][5]) { \
    case 2296: case 2406: ALERT(31, 5); break; \
    case 2488: ALERT(56, 2); break; \
    case 2562: ALERT(84, 3); break; \
    case 2672: ALERT(70, 3); break; \
    } \
} while (0)

#if RANGED_RESPONSE
#define REACT_TO_ACTION() do { actor_has_fired[actor] = 0; actor_kind[actor] = 2; } while (0)
#elif MODE == 5
#define REACT_TO_ACTION() do { actor_sector[actor] = -1; actor_kind[actor] = 0; } while (0)
#else
#define REACT_TO_ACTION() (actor_kind[actor] = 0)
#endif

/* 10.0a compiles the complete routine directly. For 10.5 the empty
 * register identities constrain promotions and emit no instructions. */
#if defined(PATROL_105) || defined(PATROL_TIMER)
#define BUNDLED_PATROL
#ifdef PATROL_TIMER
#undef PATROL
#if PROFILE == 1
#define PATROL profile_one_timer
#else
#define PATROL profile_two_timer
#endif
#endif
extern unsigned char in_al(unsigned char);
extern unsigned char in_bl(unsigned char);
extern short in_cx(short);
extern short in_dx(short);
extern long in_eax(long);
extern long in_ebx(long);
extern long in_ecx(long);
extern long in_edx(long);
#ifdef PATROL_TIMER
#pragma aux in_al = parm [al] value [al] modify exact [];
#pragma aux in_bl = parm [bl] value [bl] modify exact [];
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
#else
#pragma aux in_al = parm nomemory [al] value [al] modify exact nomemory [];
#pragma aux in_bl = parm nomemory [bl] value [bl] modify exact nomemory [];
#pragma aux in_cx = parm nomemory [cx] value [cx] modify exact nomemory [];
#pragma aux in_dx = parm nomemory [dx] value [dx] modify exact nomemory [];
#pragma aux in_eax = parm nomemory [eax] value [eax] modify exact nomemory [];
#pragma aux in_ebx = parm nomemory [ebx] value [ebx] modify exact nomemory [];
#pragma aux in_ecx = parm nomemory [ecx] value [ecx] modify exact nomemory [];
#pragma aux in_edx = parm nomemory [edx] value [edx] modify exact nomemory [];
#endif
#if FIXED_DESTINATION
#define AI_STATE in_edx
#else
#define AI_STATE in_eax
#endif
#define CURRENT_KIND kind
#define ACTION action
#else
#define AI_STATE(v) (v)
#define in_eax(v) (v)
#define in_ecx(v) (v)
#define CURRENT_KIND actor_kind[actor]
#define ACTION player_action
#endif

#if defined(BUNDLED_PATROL) && MODE == 4
#define ENGAGED_FRAME in_al(ENGAGED_SEQUENCE)
#define DISENGAGED in_bl(0)
#else
#define ENGAGED_FRAME ENGAGED_SEQUENCE
#define DISENGAGED 0
#endif

#if defined(BUNDLED_PATROL) && MODE == 5
#define USE_BASE_TILE (!(unsigned char)kind)
#define WIDE_ANGLE in_ebx
#define FACING in_dx(sprite[slot].ang)
#else
#define USE_BASE_TILE (!actor_kind[actor])
#define WIDE_ANGLE in_ecx
#define FACING sprite[slot].ang
#endif

void PATROL(short actor, short tile)
{
    short angle, visible, slot;
#ifdef BUNDLED_PATROL
#if MODE == 5
    long sprite_y;
#endif
#if FIXED_DESTINATION && !defined(PATROL_TIMER)
    long sector;
#endif
    long action, kind;
#endif
    /* The two fixed modes allocate these stack slots in opposite orders. */
#if (MODE == 4 && !defined(PATROL_105)) || (MODE == 5 && defined(PATROL_105))
    long arg1, arg2;
#elif FIXED_DESTINATION
    long arg2, arg1;
#else
    short waypoint;
#endif

    slot = actor_sprite_index[actor];
    if (AI_STATE(actor_engaged[actor]) == 1) {
        actor_sequence_initial[actor] = ENGAGED_FRAME;
#if RANGED_RESPONSE
        RANGED(actor, 0, player_x, player_y, player_z, player_sector, actor_tiles[actor][2]);
#elif MODE == 5
        APPROACH(actor, actor_tiles[actor][5]);
#else
        APPROACH(actor, actor_tiles[actor][1]);
#endif
        if (in_eax(PLAYER_VISIBLE()) == 1)
            actor_visibility_timer[actor] = 30;
        else if (advance_clock)
            actor_visibility_timer[actor]--;
        if (actor_visibility_timer[actor] <= 0)
            actor_engaged[actor] = DISENGAGED;
        return;
    }

    actor_sequence_initial[actor] = PATROL_SEQUENCE;
#ifdef BUNDLED_PATROL
#if MODE == 5
    kind = actor_kind[actor];
#else
    kind = AI_STATE(actor_kind[actor]);
#endif
#endif
    if (CURRENT_KIND == 3)
        return;
    if (CURRENT_KIND == 4 || CURRENT_KIND == 5) {
        sprite[slot].picnum = tile + REACTION_TILE;
    } else {
#if FIXED_DESTINATION
        if (USE_BASE_TILE)
            sprite[slot].picnum = tile;
        else
            sprite[slot].picnum = tile + 5;

        actor_x[actor] = actor_destinations[actor].x;
        actor_y[actor] = actor_destinations[actor].y;
        arg1 = actor_destinations[actor].parameter_one;
        arg2 = actor_destinations[actor].parameter_two;
        updatesector(actor_x[actor], actor_y[actor], &actor_sector[actor]);
#if defined(PATROL_105)
        sector = in_ecx(actor_sector[actor]);
        if (sector != -1 && in_eax(actor_kind[actor]) != 4)
            move_actor(actor, actor_x[actor], actor_y[actor], sector, arg1, arg2);
#else
        if (actor_sector[actor] != -1 && in_eax(actor_kind[actor]) != 4)
            move_actor(actor, actor_x[actor], actor_y[actor], actor_sector[actor], arg1, arg2);
#endif
#else
        sprite[slot].picnum = tile + 5;
        /* A terminator wraps back to the actor's first waypoint. */
        for (;;) {
            waypoint = startup_actor_waypoints[actor].next;
            actor_x[actor] = patrol_points[waypoint].x;
            if (actor_x[actor] != -1)
                break;
            startup_actor_waypoints[actor].next = startup_actor_waypoints[actor].first;
        }
        actor_y[actor] = patrol_points[waypoint].y;
        updatesector(actor_x[actor], actor_y[actor], &actor_sector[actor]);
        if (actor_sector[actor] != -1 && in_eax(actor_kind[actor]) != 4) {
            move_actor(actor, actor_x[actor], actor_y[actor], actor_sector[actor], 0, 0);
            if (!actor_kind[actor])
                startup_actor_waypoints[actor].next++;
        }
#endif
#if defined(BUNDLED_PATROL) && MODE == 5
        visible = in_cx(PLAYER_VISIBLE());
        sprite_y = sprite[slot].y;
        angle = getangle(DELTA(player_x, sprite[slot].x), DELTA(player_y, sprite_y));
#else
        visible = PLAYER_VISIBLE();
        angle = getangle(DELTA(player_x, sprite[slot].x),
                         DELTA(player_y, sprite[slot].y));
#endif
        {
            short facing = FACING;
#if MODE == 4
            /* Mode four promotes the stored angle before the subtraction. */
            int turn = facing;
            angle = abs(angle - turn);
#else
            angle = abs(angle - facing);
#endif
        }
        if (WIDE_ANGLE(angle) > 1024)
            angle = 2047 - angle;
        /* Waypoints include the boundary of the view cone. */
#if FIXED_DESTINATION
        if (in_eax(angle) < 682 && in_eax(visible) == 1) {
#else
        if (in_eax(angle) <= 682 && in_eax(visible) == 1) {
#endif
            ENGAGE();
#if RANGED_RESPONSE
#if MODE == 4
            actor_has_fired[actor] = 0;
#endif
            actor_x[actor] = sprite[slot].x;
            actor_y[actor] = sprite[slot].y;
            actor_sector[actor] = sprite[slot].sectnum;
#if MODE == 3
            actor_has_fired[actor] = 0;
#endif
            actor_kind[actor] = 2;
#elif MODE == 5
            actor_kind[actor] = 0;
#endif
        }
    }
#ifdef BUNDLED_PATROL
    action = in_eax(player_action);
#endif
    if (ACTION == 1) {
        if (CLOSE_TO_PLAYER(3000)) {
            ENGAGE();
            REACT_TO_ACTION();
        }
    } else if (ACTION == 2) {
        if (CLOSE_TO_PLAYER(4000)) {
            ENGAGE();
            REACT_TO_ACTION();
        }
    }
}
