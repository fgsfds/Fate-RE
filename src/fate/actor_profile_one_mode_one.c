/* Movement and close-range actions for profile one, mode one. */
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
extern short actor_sprite_index[], actor_action[];
extern unsigned char actor_kind[], actor_recovery_counter[], actor_sequence_initial[];
extern short defer_mode_change, advance_clock, force_attack_frame, actor_target;
extern long actor_clock, actor_last_frame_clock[], actor_z_offset[], ticks_per_step;
extern long actor_frame_counter[], target_distance;
extern long player_x, player_y, player_z, player_horizon, player_hit_x, player_hit_y;
extern short player_angle, player_sector, player_hit_timer;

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
#define ELAPSED DELTA(actor_clock, actor_last_frame_clock[actor])
#define FRAME sprite[slot].picnum
#define POSITION() \
    x = sprite[slot].x; \
    y = sprite[slot].y; \
    z = sprite[slot].z; \
    dest = sprite[slot].sectnum
#define CAN_STEP() \
    (DELTA(sector[dest].floorz, sector[sprite[slot].sectnum].floorz) < 3072 && \
     dest >= 0 && !(sector[dest].hitag & 0x8000))
#define PLACE_ACTOR() \
    sprite[slot].x = x; \
    sprite[slot].y = y; \
    sprite[slot].z = (long)((U32)sector[dest].floorz + actor_z_offset[actor] - \
                            sprite[slot].yrepeat * tilesizy[FRAME] * 2); \
    if (dest != sprite[slot].sectnum) \
        changespritesect(slot, dest)

/* Empty Watcom identities select the live register widths used by the
 * original comparisons and stores. They emit no inline instructions. */
extern int in_eax(int);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern unsigned char range_in_ch(unsigned char);
#pragma aux range_in_ch = parm [ch] value [ch] modify exact [];
extern unsigned char range_in_cl(unsigned char);
#pragma aux range_in_cl = parm [cl] value [cl] modify exact [];

/* Each pass compiles this entire function, including both clipmove calls.
 * Keep the default public for the independent historical link. The other
 * passes expose the same logic with different register lifetimes. */
#if defined(PROFILE_TURN)
#define profile_one_mode_one profile_one_turn
#elif defined(PROFILE_TIMING)
#define profile_one_mode_one profile_one_timing
#elif defined(PROFILE_TILES)
#define profile_one_mode_one profile_one_tiles
#elif defined(PROFILE_STRAFE)
#define profile_one_mode_one profile_one_strafe
#endif

#if defined(PROFILE_TURN) || defined(PROFILE_TIMING) || defined(PROFILE_TILES) || defined(PROFILE_STRAFE)
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
#define TURN_ANGLE ((long)angle)
#else
#define in_dx(v) (v)
#define TURN_ANGLE angle
#endif

#if defined(PROFILE_TIMING) || defined(PROFILE_TILES) || defined(PROFILE_STRAFE)
#define CACHE_HEADING
#define HIT_ANGLE ((long)angle)
#define STEP_ANGLE heading
#else
#define HIT_ANGLE angle
#define STEP_ANGLE sprite[slot].ang
#endif

#if defined(PROFILE_STRAFE)
extern int in_esi(int);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern long step_x(long);
#pragma aux step_x = parm [edx] value [edx] modify exact [edx];
#define WALK_AGE DELTA((long)in_eax(actor_clock), actor_last_frame_clock[actor])
#define WALK_CLOCK in_esi(actor_clock)
#else
#define step_x(v) (v)
#if defined(PROFILE_TIMING) || defined(PROFILE_TILES)
#define WALK_AGE in_eax(ELAPSED)
#else
#define WALK_AGE ELAPSED
#endif
#define WALK_CLOCK actor_clock
#endif

#if defined(PROFILE_TIMING) || defined(PROFILE_STRAFE)
#define action_eax(v) (v)
#define action_ebx(v) (v)
#define range_in_ch(v) (v)
#define range_in_cl(v) (v)
#else
#define action_eax in_eax
#define action_ebx in_ebx
#endif

#if defined(PROFILE_TIMING)
#define step_y in_ebx
#else
#define step_y(v) (v)
#endif

void profile_one_mode_one(short actor, short base)
{
    short angle, slot, dest, roll, tile;
    long x, y, z, dy, dx;

    /* A reaction frame locks the actor until its mode changes. */
    slot = actor_sprite_index[actor];
    if (in_edx(actor_kind[actor]) == 3)
        return;

    if (FRAME == base + 64) {
        if (actor_kind[actor] != 0)
            return;
        FRAME = base + 55;
    }

    {
        int kind = in_eax(actor_kind[actor]);
        if (kind == 4 || kind == 5) {
            if (defer_mode_change) {
                actor_recovery_counter[actor] = actor_kind[actor] = 0;
            } else {
                roll = rand() & 3;
                if (in_eax(roll) < 3 || in_eax(actor_kind[actor]) == 4) {
                    FRAME = base + 64;
                    play_sound(36 + rand() % 4, sprite[slot].x, sprite[slot].y, 0);
                    return;
                }
                FRAME = base + 65;
                actor_kind[actor] = 0;
                play_sound(36 + rand() % 4, sprite[slot].x, sprite[slot].y, 0);
            }
        }
    }

    dx = DELTA(sprite[slot].x, player_x);
    dy = DELTA(sprite[slot].y, player_y);
    target_distance = ksqrt((long)(SQUARE(dx) + SQUARE(dy)));
    angle = abs(getangle(dx, dy) - in_dx(player_angle));
    if (TURN_ANGLE > 1024)
        angle = 2047 - angle;

    tile = FRAME;
    if (tile >= base + 69 && tile <= base + 70) {
        if ((ELAPSED > 200 || force_attack_frame) && tile == base + 70) {
            FRAME = base + 55;
            return;
        }
        if (ELAPSED > 60 && player_horizon == 100) {
            if (tile != base + 70) {
                FRAME = base + 70;
                actor_last_frame_clock[actor] = DELTA(actor_clock, 61);
                player_hit_x = (long)(-(U32)dx << 13);
                player_hit_y = (long)(-(U32)dy << 13);
                adjust_status_value(-100);
                play_sound(15 + rand() % 2, 0, 0, 0);
            }
        } else if (player_horizon > 100) {
            if (player_horizon - 100 <= ticks_per_step * 4)
                player_horizon = 100;
            else
                player_horizon -= ticks_per_step * 3;
        } else if (player_horizon < 100) {
            if (100 - player_horizon <= ticks_per_step * 4)
                player_horizon = 100;
            else
                player_horizon += ticks_per_step * 3;
        }
        return;
    }

    /* One frame of the walk cycle lasts twice as long as the others. */
    if (tile >= base + 65 && tile <= base + 68) {
        if (tile == base + 67) {
            if (WALK_AGE > 20) {
                actor_last_frame_clock[actor] = WALK_CLOCK;
                ++FRAME;
                if (FRAME > base + 68)
                    FRAME = base + 55;
            }
        } else if (WALK_AGE > 10) {
            actor_last_frame_clock[actor] = WALK_CLOCK;
            ++FRAME;
            if (FRAME > base + 68)
                FRAME = base + 55;
        }
        POSITION();
        clipmove(&x, &y, &z, &dest, (long)((U32)dx * ticks_per_step << 10),
                 (long)((U32)dy * ticks_per_step << 10), sprite[slot].clipdist << 2,
                 7296, 3648, 0);
        if (CAN_STEP()) {
            PLACE_ACTOR();
        }
        return;
    }

    if (tile >= base + 59 && tile <= base + 60) {
        if (ELAPSED > 10) {
            actor_last_frame_clock[actor] = actor_clock;
            ++FRAME;
            if (FRAME > base + 60)
                FRAME = base + 55;
        }
        return;
    }

    if (tile >= base + 61 && tile <= base + 63) {
        if (ELAPSED > 10) {
            actor_last_frame_clock[actor] = actor_clock;
            ++FRAME;
            if (FRAME > base + 63)
                FRAME = base + 55;
        }
        return;
    }

    if (actor_action[actor] > 0) {
        FRAME = base + 55;
    } else {
        FRAME = base + 35;
        if ((long)((U32)target_distance + actor_frame_counter[actor]) >= 850) {
            actor_frame_counter[actor] = action_ebx(200);
            actor_sequence_initial[actor] = range_in_ch(16);
        } else {
            actor_frame_counter[actor] = -200;
            actor_sequence_initial[actor] = range_in_cl(4);
            if ((long)((U32)target_distance + actor_frame_counter[actor]) <= 400)
                FRAME = base + 55;
        }
    }

    if (advance_clock && actor_action[actor] == 0 && target_distance <= 400) {
        roll = rand() & 63;
        if (action_ebx(roll) < 16) {
            if (action_eax((short)(roll & 1)) == 1)
                actor_action[actor] = 1;
            else
                actor_action[actor] = 2;
            actor_last_frame_clock[actor] = actor_clock;
        }
    }

    /* The two sidesteps use opposite signs of the same direction. */
    if (actor_action[actor] > 0) {
        if (ELAPSED < 50) {
#ifdef CACHE_HEADING
            int heading = in_ebx(sprite[slot].ang);
#endif
            dx = step_x((long)((U32)sintable[(STEP_ANGLE + 1024) & 2047] * ticks_per_step << 3));
            dy = step_y((long)((U32)sintable[(STEP_ANGLE + 512) & 2047] * ticks_per_step << 3));
            if (action_eax(actor_action[actor]) == 2) {
                dx = -(U32)dx;
                dy = -(U32)dy;
            }
#ifdef PROFILE_STRAFE
            dx = step_x(dx);
            dy = in_ebx(dy);
#endif
            POSITION();
            clipmove(&x, &y, &z, &dest,
#ifdef PROFILE_TILES
                     in_edx(dx), in_ebx(dy),
#else
                     dx, dy,
#endif
                     sprite[slot].clipdist << 2, 7296, 3648, 0);
            if (CAN_STEP()) {
                PLACE_ACTOR();
            }
        } else {
            actor_action[actor] = 0;
        }
    } else if (target_distance > 285) {
        if (target_distance < 385)
            actor_target = 1;
        route_actor_toward_target(actor, player_x, player_y, player_sector);
        actor_target = 0;
    }

    /* A front-facing grab competes with two short attack animations. */
    if (advance_clock && target_distance <= 285 &&
        labs(DELTA(sprite[slot].z, player_z)) < 5000) {
        int attack;
        roll = rand() & 31;
        attack = action_eax(roll);
        if (attack == 31) {
            if (HIT_ANGLE < 60 && player_hit_timer == 0) {
                defer_mode_change = action_eax(1);
                player_hit_timer = action_ebx(-15);
                FRAME = base + 69;
                player_hit_x = 0;
                player_hit_y = 0;
                actor_last_frame_clock[actor] = actor_clock;
            }
        } else if (attack < 16) {
            actor_action[actor] = 0;
            roll = rand() & 1;
            if (roll == 0) {
                actor_last_frame_clock[actor] = actor_clock;
                FRAME = base + 59;
                adjust_status_value(-50);
                play_sound(23 + rand() % 4, 0, 0, 0);
            } else {
                actor_last_frame_clock[actor] = actor_clock;
                FRAME = base + 61;
                adjust_status_value(-50);
                play_sound(23 + rand() % 4, 0, 0, 0);
            }
        }
    }
}
