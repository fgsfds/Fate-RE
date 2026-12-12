/* Movement and close-range actions for profile two, mode one.
 * Each build implements the complete routine. The alternatives vary
 * Watcom register lifetimes and frame allocation for the matching link. */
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

typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    unsigned char surfaces[22];
    short lotag, hitag, extra;
} Sector;
#pragma pack()
typedef char check_strides[sizeof(Sprite) == 44 && sizeof(Sector) == 40 ? 1 : -1];

extern Sprite sprite[];

/* The floor comparison precedes the check for a -1 clip result. Build
 * places its 768-byte palette directly before the sectors. Include its
 * last 40 bytes as entry zero to keep that discarded read inside this
 * view of the original object. No sector is written through this view. */
typedef struct {
    unsigned char prefix[768 - sizeof(Sector)];
    Sector entries[1025];
} SectorView;
extern union { unsigned char colors[768]; SectorView world; } palette;
#define sector (&palette.world.entries[1])

extern short tilesizy[], sintable[];
extern short actor_sprite_index[];
/* Profile two keeps its own action and clock arrays. */
extern short profile_two_action[];
extern unsigned char actor_kind[], actor_recovery_counter[], actor_sequence_initial[];
extern short defer_mode_change, advance_clock, actor_target;
extern long actor_clock, actor_z_offset[], ticks_per_step;
extern long profile_two_last_frame_clock[], profile_two_frame_counter[];
extern long player_x, player_y, player_z;
extern short player_angle, player_sector;

extern int rand(void);
extern void play_sound(int, long, long, int);
extern int ksqrt(long);
extern short getangle(long, long);
extern int abs(int);
extern long labs(long);
extern void adjust_status_value(int);
extern int clipmove(long *, long *, long *, short *, long, long, long, long, long, unsigned long);
extern int changespritesect(short, short);
extern void route_actor_toward_target(int, long, long, int);

/* Use Watcom's low word conversions and unsigned wrap for movement deltas. */
#define DELTA(a, b) ((long)((U32)(a) - (U32)(b)))
#define SQUARE(a) ((U32)(a) * (U32)(a))
#define ELAPSED DELTA(actor_clock, profile_two_last_frame_clock[actor])
#define FRAME sprite[slot].picnum
#define POSITION() \
    x = sprite[slot].x; \
    y = sprite[slot].y; \
    z = sprite[slot].z; \
    dest = sprite[slot].sectnum
#define CAN_STEP() \
    (DELTA(sector[dest].floorz, sector[sprite[slot].sectnum].floorz) < 3072 && \
     dest >= 0 && !(sector[dest].hitag & 0x8000))
#if defined(PROFILE_SIDE) || defined(PROFILE_ANGLE) || defined(PROFILE_WALK)
#define SPRITE_HEIGHT (tilesizy[FRAME] * sprite[slot].yrepeat)
#else
#define SPRITE_HEIGHT (sprite[slot].yrepeat * tilesizy[FRAME])
#endif
#define PLACE_ACTOR() \
    sprite[slot].x = x; \
    sprite[slot].y = y; \
    sprite[slot].z = (long)((U32)sector[dest].floorz + actor_z_offset[actor] - \
                            SPRITE_HEIGHT * 2); \
    if (dest != sprite[slot].sectnum) \
        changespritesect(slot, dest)

/* Empty Watcom identities select the live register widths used by the
 * original comparisons and stores. They emit no inline instructions. */
extern short in_si(short);
#pragma aux in_si = parm [si] value [si] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = parm [ah] value [ah] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
extern int in_eax(int);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];

#if defined(PROFILE_SIDE)
#define MOVE_ACTOR profile_two_sidestep
#elif defined(PROFILE_CLOCK)
#define MOVE_ACTOR profile_two_clock
#elif defined(PROFILE_WALK)
#define MOVE_ACTOR profile_two_walk
#elif defined(PROFILE_ANGLE)
#define MOVE_ACTOR profile_two_angle
#else
#define MOVE_ACTOR profile_two_mode_one
#endif

#if defined(PROFILE_SIDE) || defined(PROFILE_ANGLE)
#define X_TICKS (*(volatile long *)&ticks_per_step)
#ifdef PROFILE_SIDE
#define ADVANCE_WALK() (FRAME = tile + 1)
#else
#define ADVANCE_WALK() (FRAME = ++tile)
#endif
#else
#define X_TICKS ticks_per_step
#define ADVANCE_WALK() (++FRAME)
#endif

#if defined(PROFILE_WALK) || defined(PROFILE_CLOCK) || defined(PROFILE_ANGLE)
void MOVE_ACTOR(short actor, short first)
{
    short base = in_dx(first);
#else
void MOVE_ACTOR(short actor, short base)
{
#endif
#if defined(PROFILE_CLOCK)
    short slot, dest, tile;
    unsigned char roll;
    long x, y, z, dy, dx, distance;
#elif defined(PROFILE_SIDE) || defined(PROFILE_ANGLE) || defined(PROFILE_WALK)
    short slot, dest, roll, tile;
    long x, y, z, dy, dx, distance;
#else
    short tile, dest, slot, roll;
    long x, y, dy, z, dx, distance;
#endif

    /* A reaction frame locks the actor until its mode changes. */
    slot = actor_sprite_index[actor];
    if (in_edx(actor_kind[actor]) == 3)
        return;

    if (FRAME == base + 59) {
        if (actor_kind[actor] != 0)
            return;
        FRAME = base + 50;
    }

    {
        int kind = in_eax(actor_kind[actor]);
        if (kind == 4 || kind == 5) {
            if (defer_mode_change) {
#if defined(PROFILE_SIDE) || defined(PROFILE_ANGLE)
                actor_kind[actor] = 0;
                actor_recovery_counter[actor] = 0;
#else
                actor_recovery_counter[actor] = actor_kind[actor] = 0;
#endif
            } else {
                roll = rand() & 3;
                if (in_eax(roll) < 3 || in_eax(actor_kind[actor]) == 4) {
                    FRAME = base + 59;
                    play_sound(58 + rand() % 2, sprite[slot].x, sprite[slot].y, 0);
                    return;
                }
                FRAME = base + 60;
                actor_kind[actor] = 0;
                play_sound(58 + rand() % 2, sprite[slot].x, sprite[slot].y, 0);
            }
        }
    }

    dx = in_eax(DELTA(sprite[slot].x, player_x));
#if defined(PROFILE_SIDE) || defined(PROFILE_ANGLE)
    dy = in_ecx(DELTA(sprite[slot].y, in_esi(player_y)));
#else
    dy = DELTA(sprite[slot].y, player_y);
#endif
    distance = ksqrt((long)(SQUARE(dx) + SQUARE(dy)));
    /* Keep the original angle calls even though the magnitude is unused. */
#if defined(PROFILE_SIDE) || defined(PROFILE_ANGLE)
    abs(getangle(in_eax(dx), dy) - in_si(player_angle));
    tile = in_dx(FRAME);
#elif defined(PROFILE_CLOCK)
    abs(getangle(in_eax(dx), dy) - in_si(player_angle));
    tile = FRAME;
#else
    abs(getangle(dx, dy) - in_si(player_angle));
    tile = FRAME;
#endif

    /* One frame of the walk cycle lasts twice as long as the others. */
    if (tile >= base + 60 && tile <= base + 63) {
        if (tile == base + 61) {
            if (ELAPSED > 20) {
                profile_two_last_frame_clock[actor] = actor_clock;
                ADVANCE_WALK();
                if (FRAME > base + 62)
                    FRAME = base + 50;
            }
        } else if (ELAPSED > 10) {
            profile_two_last_frame_clock[actor] = actor_clock;
            ADVANCE_WALK();
            if (FRAME > base + 62)
                FRAME = base + 50;
        }
        POSITION();
        clipmove(&x, &y, &z, &dest, (long)((U32)dx * X_TICKS << 10),
                 (long)((U32)dy * ticks_per_step << 10), sprite[slot].clipdist << 2,
                 7296, 3648, 0);
        if (CAN_STEP()) {
            PLACE_ACTOR();
        }
        return;
    }

#ifdef PROFILE_ANGLE
    if (tile == in_ebx(base) + 45) {
#else
    if (tile == base + 45) {
#endif
#if defined(PROFILE_CLOCK) || defined(PROFILE_SIDE)
        if (ELAPSED > 50) {
#else
        if (in_eax(ELAPSED) > 50) {
#endif
            FRAME = base + 50;
            actor_kind[actor] = in_ah(0);
        }
        return;
    }

    if (tile >= base + 54 && tile <= base + 55) {
        if (ELAPSED > 10) {
            profile_two_last_frame_clock[actor] = actor_clock;
            ++FRAME;
            if (FRAME > base + 55)
                FRAME = base + 50;
        }
        return;
    }

    if (tile >= base + 56 && tile <= base + 58) {
        if (ELAPSED > 10) {
            profile_two_last_frame_clock[actor] = actor_clock;
            ++FRAME;
            if (FRAME > base + 58)
                FRAME = base + 50;
        }
        return;
    }

    if (profile_two_action[actor] > 0) {
        FRAME = base + 50;
    } else {
        FRAME = base + 5;
        if ((long)((U32)distance + profile_two_frame_counter[actor]) >= 850) {
            profile_two_frame_counter[actor] = 200;
            actor_sequence_initial[actor] = 8;
        } else {
            profile_two_frame_counter[actor] = -200;
            actor_sequence_initial[actor] = 4;
            if ((long)((U32)distance + profile_two_frame_counter[actor]) <= 400)
                FRAME = base + 50;
        }
    }

    if (advance_clock && profile_two_action[actor] == 0 && distance <= 400) {
        roll = rand() & 63;
#ifdef PROFILE_WALK
        if (roll < 16) {
#else
        if (in_ebx(roll) < 16) {
#endif
#ifdef PROFILE_CLOCK
            if ((roll & 1) != 0)
#else
            if (in_eax((short)(roll & 1)) == 1)
#endif
                profile_two_action[actor] = 1;
            else
                profile_two_action[actor] = 2;
            profile_two_last_frame_clock[actor] = actor_clock;
        }
    }

    /* The two sidesteps use opposite signs of the same direction. */
    if (profile_two_action[actor] > 0) {
        if (ELAPSED < 50) {
#ifdef PROFILE_ANGLE
            int heading = in_ebx(sprite[slot].ang);
#else
            int heading = sprite[slot].ang;
#endif
#if defined(PROFILE_CLOCK) || defined(PROFILE_SIDE)
            long step = in_esi(ticks_per_step);
#else
            long step = ticks_per_step;
#endif
#if defined(PROFILE_SIDE) || defined(PROFILE_ANGLE)
            long dx, dy;
#endif
            dx = (long)((U32)sintable[(heading + 1024) & 2047] * step << 3);
            dy = (long)((U32)sintable[(heading + 512) & 2047] * step << 3);
            if (in_eax(profile_two_action[actor]) == 2) {
                dx = -(U32)dx;
                dy = -(U32)dy;
            }
            POSITION();
            clipmove(&x, &y, &z, &dest, dx, dy, sprite[slot].clipdist << 2,
                     7296, 3648, 0);
            if (CAN_STEP()) {
                PLACE_ACTOR();
            }
        } else {
            profile_two_action[actor] = 0;
        }
    } else if (distance > 285) {
        if (distance < 385)
            actor_target = 1;
        route_actor_toward_target(actor, player_x, player_y, player_sector);
        actor_target = 0;
    }

    if (advance_clock && distance <= 285 &&
        labs(DELTA(sprite[slot].z, player_z)) < 5000) {
        roll = rand() & 31;
        if (in_eax(roll) < 16) {
            profile_two_action[actor] = 0;
            roll = rand() & 1;
            if (roll == 0) {
                FRAME = base + 54;
                profile_two_last_frame_clock[actor] = actor_clock;
                adjust_status_value(-50);
                play_sound(50 + rand() % 3, sprite[slot].x, sprite[slot].y, 0);
            } else {
                FRAME = base + 56;
                profile_two_last_frame_clock[actor] = actor_clock;
                adjust_status_value(-50);
                play_sound(53 + rand() % 3, sprite[slot].x, sprite[slot].y, 0);
            }
        }
    }
}
