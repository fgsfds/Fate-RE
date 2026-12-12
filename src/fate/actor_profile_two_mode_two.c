/* Movement and projectile selection for profile two, mode two.
 * Watcom's local allocation differs between the shot, height-check
 * and retry paths. Each build has the complete seven-argument ABI. */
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

/* A destination of -1 is possible before the final move check. Build
 * places its 768-byte palette directly before the sectors. Include its
 * last 40 bytes as entry zero to keep that floor read inside this
 * view of the original object. No sector is written through this view. */
typedef struct {
    unsigned char prefix[768 - sizeof(Sector)];
    Sector entries[1025];
} SectorView;
extern union { unsigned char colors[768]; SectorView world; } palette;
#define sector (&palette.world.entries[1])

extern short tilesizy[], actor_sprite_index[], actor_sector[], advance_clock;
extern unsigned char actor_kind[], actor_projectile_type[];
extern unsigned char actor_has_fired[], actor_recovery_counter[];
extern long actor_x[], actor_y[];

extern int rand(void);
extern int ksqrt(long);
extern long player_x, player_y;
extern void activate_sprite_at_position(int, long, long, long, int, int);
extern int cansee(long, long, long, short, long, long, long, short);
extern void getzrange(long, long, long, short, long *, long *, long *, long *, long, unsigned long);
extern void updatesector(long, long, short *);
extern void move_actor(int, long, long, int, long, long);

#define SQUARE(a) ((U32)(a) * (U32)(a))
#define FRAME sprite[slot].picnum
#define FLOOR(sector_id) sector[sector_id].floorz
#define PLACE_FRAME() sprite[slot].z = (long)((U32)FLOOR(sprite[slot].sectnum) - \
                                       tilesizy[FRAME] * sprite[slot].yrepeat * 2L)
#define SAMPLE(shift) ((short)(((short)(rand() * 2UL) >> (shift)) & 0xf880U))

/* Parameter and return constraints only. These identities emit no opcodes. */
extern short in_bx(short);
#pragma aux in_bx = parm [bx] value [bx] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [];
extern short in_di(short);
#pragma aux in_di = parm [di] value [di] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern int in_eax(int);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];

#if defined(PROFILE_SAMPLE)
#define profile_two_mode_two profile_two_sample
#elif defined(PROFILE_HEIGHT)
#define profile_two_mode_two profile_two_height
#endif

void profile_two_mode_two(short actor, short target, long target_x, long target_y,
                          long target_z, short target_sector, short base)
{
#if defined(PROFILE_SAMPLE)
    short slot, visible, dx, saved_cstat, retarget, other, attempt, dy, dest;
    int kind, index;
    long x, y, z, current_distance, ceiling_z, ceiling_hit, floor_z, floor_hit;
    unsigned char state;
    long delta_x, delta_y;
#elif defined(PROFILE_HEIGHT)
    int kind, index;
    unsigned char state;
    short attempt, retarget, dx, dy, visible, other, dest, saved_cstat, slot;
    long x, y, z, current_distance, ceiling_z, ceiling_hit, floor_z, floor_hit;
    long delta_x, delta_y;
#else
    long x, y, z, current_distance, ceiling_z, ceiling_hit, floor_z, floor_hit;
    long delta_x, delta_y;
    int kind, index;
    short slot, visible, dx, saved_cstat, retarget, other, attempt, dy, dest;
    unsigned char state;
#endif

    retarget = 0;
    slot = actor_sprite_index[actor];
    kind = in_eax(actor_kind[actor]);
    if (kind == 3)
        return;
    if (kind == 4 || kind == 5) {
        FRAME = base + 59;
        actor_x[actor] = sprite[slot].x;
        actor_y[actor] = sprite[slot].y;
        actor_sector[actor] = sprite[slot].sectnum;
        return;
    }

    if (target) {
        other = actor_sprite_index[target];
        target_x = sprite[other].x;
        target_y = sprite[other].y;
        target_z = (long)((U32)sprite[other].z - tilesizy[sprite[other].picnum] * sprite[other].yrepeat);
        target_sector = sprite[other].sectnum;
    }

    if (FRAME >= base + 30 && FRAME <= base + 40) {
        if (advance_clock) {
            FRAME += 5;
            if (FRAME == base + 40) {
                activate_sprite_at_position(actor_sprite_index[actor], target_x, target_y,
                                            target_z, 512, actor_projectile_type[actor]);
                actor_has_fired[actor] = 1;
            }
            if (FRAME > base + 40)
                FRAME = base + 25;
        }
        return;
    }

    if (!actor_kind[actor]) {
        if (advance_clock) {
            visible = in_di(cansee(sprite[slot].x, sprite[slot].y, sprite[slot].z, sprite[slot].sectnum,
                                   target_x, target_y, target_z, target_sector));
            if ((in_eax(in_dx(rand() & 15)) == 7 && in_eax(actor_has_fired[actor]) == 1) ||
                in_eax(visible) != 1)
                retarget = 1;
            else if (actor_sector[actor] == -1)
                retarget = 1;
            else
                retarget = 0;

            if (FRAME == in_edx(base + 25) && in_eax((short)(rand() & 255)) < 80 && in_eax(visible) == 1) {
                FRAME = base + 30;
                actor_recovery_counter[actor] = 1;
            }
        }
    } else {
        z = (long)((U32)FLOOR(actor_sector[actor]) - 3000);
        if (in_eax((short)cansee(actor_x[actor], actor_y[actor], z, actor_sector[actor],
                          target_x, target_y, target_z, target_sector)) == 1) {
            saved_cstat = sprite[slot].cstat;
            sprite[slot].cstat &= ~1;
            getzrange(actor_x[actor], actor_y[actor], z, actor_sector[actor],
                      &ceiling_z, &ceiling_hit, &floor_z, &floor_hit,
                      sprite[slot].clipdist * 2L, 0);
            sprite[slot].cstat = saved_cstat;
            if ((U32)floor_hit < 0xc000UL || (U32)floor_hit - 0xc000UL == (U32)slot)
                retarget = 0;
            else
                retarget = 1;
        } else
            retarget = 1;
    }

    /* Try at most two offsets. A candidate must be no farther from
     * the player than the current sprite, including at equality. */
    if (in_eax(in_bx(retarget)) == 1) {
        for (attempt = 0; in_eax(attempt) <= 1; attempt++) {
#if defined(PROFILE_HEIGHT)
            dx = (short)((in_dx(rand() * 2UL) >> 3) & 0xf880U);
#else
            dx = (short)((in_eax(in_dx(rand() * 2UL)) >> 3) & 0xf880U);
#endif
            dy = SAMPLE(3);
            if (dx == 0 && dy == 0)
                continue;
            x = (long)((U32)sprite[slot].x + dx);
            y = (long)((U32)sprite[slot].y + dy);
            /* First hint is the word left at entry ESP-28. A failed
             * candidate leaves the lookup result for the next try. */
            updatesector(x, y, &dest);
            if (dest < 0 || (sector[dest].hitag & 0x8000))
                continue;
            delta_x = (long)((U32)sprite[slot].x - player_x);
            delta_y = in_ecx((long)((U32)sprite[slot].y - player_y));
            current_distance = ksqrt((long)(SQUARE(delta_x) + SQUARE(delta_y)));
            delta_x = (long)((U32)x - player_x);
            delta_y = (long)((U32)y - player_y);
            if (ksqrt((long)((U32)in_ebx(delta_x) * (U32)delta_x +
                             (U32)in_eax(delta_y) * (U32)delta_y)) > current_distance)
                continue;
#if defined(PROFILE_SAMPLE) || defined(PROFILE_HEIGHT)
            actor_has_fired[actor] = 0;
            actor_x[actor] = x;
            actor_y[actor] = y;
            actor_sector[actor] = dest;
#else
            index = in_edx(actor);
            actor_has_fired[index] = 0;
            actor_x[index] = x;
            actor_y[index] = y;
            actor_sector[index] = dest;
#endif
            break;
        }
    }

    if ((index = actor_sector[actor]) != -1 &&
        (kind = in_eax(actor_kind[actor])) != 4 && kind != 5) {
        move_actor(actor, actor_x[actor], actor_y[actor], index, target_x, target_y);
        if (in_eax(actor_kind[actor]) == 1)
            FRAME = base + 5;
    }

    if (!actor_recovery_counter[actor]) {
        if ((state = in_cl(actor_kind[actor])) == 0) {
            if (FRAME != base + 25) {
                FRAME = base + 25;
                PLACE_FRAME();
            }
        } else if (in_eax(in_cl(state)) == 1) {
            FRAME = base + 5;
        } else if (FRAME != base) {
            actor_recovery_counter[actor] = 1;
            FRAME = base;
            PLACE_FRAME();
        }
    }
}
