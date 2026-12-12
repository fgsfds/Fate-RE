/* Movement and projectile selection for profile one, mode two.
 * PROFILE_STEP preserves the frame update registers. PROFILE_SAMPLE
 * preserves the local layout and index used by the destination search.
 * All three layouts implement the complete routine with the same ABI. */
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
extern void activate_sprite_at_position(int, long, long, long, int, int);
extern int cansee(long, long, long, short, long, long, long, short);
extern void getzrange(long, long, long, short, long *, long *, long *, long *,
                      long, unsigned long);
extern void updatesector(long, long, short *);
extern void move_actor(int, long, long, int, long, long);

#define FRAME sprite[slot].picnum
#define FLOOR(sector_id) sector[sector_id].floorz
#if defined(PROFILE_STEP) || defined(PROFILE_SAMPLE)
#define HEIGHT (sprite[slot].yrepeat * tilesizy[FRAME] * 2L)
#define SAMPLE_X() ((short)((in_dx(rand() * 2UL) >> 3) & 0xf880U))
#else
#define HEIGHT (tilesizy[FRAME] * sprite[slot].yrepeat * 2L)
#define SAMPLE_X() SAMPLE(3)
#endif
#define PLACE_FRAME() sprite[slot].z = (long)((U32)FLOOR(sprite[slot].sectnum) - HEIGHT)
#define SAMPLE(shift) ((short)(((short)(rand() * 2UL) >> (shift)) & 0xf880U))

/* These identities specify the original register widths without code. */
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
#if defined(PROFILE_SAMPLE)
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [];
#endif
extern int in_eax(int);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = parm [bl] value [bl] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];

#if defined(PROFILE_STEP)
#define profile_one_mode_two profile_one_step
#elif defined(PROFILE_SAMPLE)
#define profile_one_mode_two profile_one_sample
#endif

void profile_one_mode_two(short actor, short target, long target_x, long target_y,
                          long target_z, short target_sector, short base)
{
#if defined(PROFILE_SAMPLE)
    int kind, dest_move, index;
    short dx, saved_cstat, visible, dest, other, attempt, retarget, slot, dy;
#else
    int kind, dest_move;
    short slot, visible, dx, saved_cstat, retarget, other, attempt, dy, dest;
#endif
    long x, y, z, ceiling_z, ceiling_hit, floor_z, floor_hit;

    slot = actor_sprite_index[actor];
    retarget = 0;
    kind = in_eax(actor_kind[actor]);
    if (kind == 3)
        return;
    if (kind == 4 || kind == 5) {
        FRAME = base + 95;
        actor_x[actor] = sprite[slot].x;
        actor_y[actor] = sprite[slot].y;
        actor_sector[actor] = sprite[slot].sectnum;
        return;
    }

    /* Two strips advance by five tiles on each animation tick. */
    if (FRAME >= base + 60 && FRAME <= base + 70) {
        if (advance_clock) {
            FRAME += 5;
            if (FRAME > base + 70)
                FRAME = base + 55;
        }
        return;
    }
    if (FRAME >= base + 80 && FRAME <= base + 90) {
        if (advance_clock) {
            FRAME += 5;
            if (FRAME > base + 90)
                FRAME = base + 75;
        }
        return;
    }

    /* Zero selects the supplied position. Otherwise aim at sprite height. */
    if (target) {
        other = actor_sprite_index[target];
        target_x = sprite[other].x;
        target_y = sprite[other].y;
        target_z = (long)((U32)sprite[other].z -
                          sprite[other].yrepeat * tilesizy[sprite[other].picnum]);
        target_sector = sprite[other].sectnum;
    }

    if (!actor_kind[actor]) {
        if (advance_clock) {
            visible = cansee(sprite[slot].x, sprite[slot].y, sprite[slot].z, sprite[slot].sectnum,
                             target_x, target_y, target_z, target_sector);
            if ((in_eax(in_dx(rand() & 15)) == 7 && in_eax(actor_has_fired[actor]) == 1) ||
                in_eax(visible) != 1)
                retarget = 1;
            else if (actor_sector[actor] == -1)
                retarget = 1;
            else
                retarget = 0;

            if (FRAME == base + 55 && in_eax((short)(rand() & 255)) < 80 && in_eax(visible) == 1) {
                FRAME = base + 60;
                activate_sprite_at_position(actor_sprite_index[actor], target_x, target_y,
                                            target_z, 512, actor_projectile_type[actor]);
                actor_recovery_counter[actor] = in_dl(1);
                actor_has_fired[actor] = 1;
            }
            if (FRAME == base + 75 && in_eax((short)(rand() & 255)) < 80 && in_eax(visible) == 1) {
                FRAME = base + 80;
                activate_sprite_at_position(actor_sprite_index[actor], target_x, target_y,
                                            target_z, 512, actor_projectile_type[actor]);
                actor_recovery_counter[actor] = in_bl(1);
                actor_has_fired[actor] = 1;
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
                      sprite[slot].clipdist * 4L, 0);
            sprite[slot].cstat = saved_cstat;
            if ((U32)floor_hit >= 0xc000UL)
                retarget = 1;
            else
                retarget = 0;
        } else
            retarget = 1;
    }

    /* Try at most two new destinations around the target. */
    if (in_eax(retarget) == 1) {
        for (attempt = 0; in_eax(attempt) <= 1; attempt++) {
            dx = SAMPLE_X();
            dy = SAMPLE(4);
            if (dx == 0 && dy == 0)
                continue;
            x = (long)((U32)target_x + dx);
            y = (long)((U32)target_y + dy);
            /* The engine tests the word left at entry ESP-28 on the first
             * lookup. The second lookup gets the result of the first. */
            updatesector(x, y, &dest);
            if (dest < 0 || (sector[dest].hitag & 0x8000))
                continue;
            z = (long)((U32)FLOOR(dest) - 3000);
            if (in_eax((short)cansee(x, y, z, dest, target_x, target_y,
                                     target_z, target_sector)) == 1) {
#if defined(PROFILE_SAMPLE)
                index = in_eax(actor);
                actor_has_fired[index] = in_cl(0);
                actor_x[index] = x;
                actor_y[index] = y;
                actor_sector[index] = dest;
#else
                actor_has_fired[actor] = 0;
                actor_x[actor] = x;
                actor_y[actor] = y;
                actor_sector[actor] = dest;
#endif
                break;
            }
        }
    }

    if ((dest_move = actor_sector[actor]) != -1 &&
        (kind = in_eax(actor_kind[actor])) != 4 && kind != 5) {
        move_actor(actor, actor_x[actor], actor_y[actor], dest_move, target_x, target_y);
        if (in_eax(actor_kind[actor]) == 1)
            FRAME = base + 35;
    }

    if (!actor_recovery_counter[actor]) {
        /* Read the kind again for the moving-frame comparison. */
        if (!*(volatile unsigned char *)&actor_kind[actor]) {
            if (FRAME != base + 55 && FRAME != base + 75) {
                if (in_eax((short)(rand() & 255)) > 127)
                    FRAME = base + 55;
                else
                    FRAME = base + 75;
                PLACE_FRAME();
            }
        } else if (in_eax(actor_kind[actor]) == 1) {
            FRAME = base + 35;
        } else if (FRAME != base + 75) {
            FRAME = base;
            actor_recovery_counter[actor] = 1;
            PLACE_FRAME();
        }
    }
}
