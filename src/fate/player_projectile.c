/* Player sprite setup, immediate contact and position history.
 * The copybuf intrinsic follows Build Engine & Tools, PRAGMAS.H,
 * copyright (c) 1993-1997 Ken Silverman. See ../engine/BUILDLIC.TXT. */
typedef unsigned long U32;
#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, tile;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
typedef struct { long x, y, z; } Position;
#pragma pack()
typedef char check_stride[sizeof(Sprite) == 44 && sizeof(Position) == 12 ? 1 : -1];
extern Sprite sprite[4096];
extern Position sprite_old_positions[4096];
extern unsigned char sprite_visibility[512];
extern short projectile_count, projectile_list[];
extern long player_x, player_y, player_z;
extern short alternate_fire_requested, player_angle, player_sector, player_horizon;
extern short player_action, sintable[], projectile_selected_weapon, item_stock[];
extern char player_projectile_overflow[], error_buffer[];
extern long ksqrt(long);
#pragma aux ksqrt parm [eax] modify exact [eax];
extern void hitscan(long, long, long, short, long, long, long,
                    short *, short *, short *, long *, long *, long *);
#pragma aux hitscan parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
/* Both tags used here select their own damage in the callee. */
extern void apply_projectile_hit(int, int);
#pragma aux apply_projectile_hit parm [eax] [edx] modify exact [eax edx];
extern void start_sequence(short);
#pragma aux start_sequence parm [eax] modify exact [eax];
extern void updatesector(long, long, short *);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void play_sound(long, long, long, long);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern short insertsprite(short, short);
#pragma aux insertsprite parm [eax] [edx] modify exact [eax];
extern int sprintf(char *, const char *, ...);
#pragma aux sprintf parm caller [] value [eax] modify exact [eax edx];
extern void report_game_error(char *);
#pragma aux report_game_error parm [eax] modify exact [eax];
extern void copybuf(const void *, void *, int);
#pragma aux copybuf = "rep movsd" parm [esi] [edi] [ecx] modify exact [ecx esi edi];

/* These constraints emit no instructions. */
extern long use_eax(long);
#pragma aux use_eax = parm [eax] value [eax] modify exact [];
extern long use_edx(long);
#pragma aux use_edx = parm [edx] value [edx] modify exact [];
extern long use_ecx(long);
#pragma aux use_ecx = parm [ecx] value [ecx] modify exact [];
extern long use_esi(long);
#pragma aux use_esi = parm [esi] value [esi] modify exact [];
extern long use_edi(long);
#pragma aux use_edi = parm [edi] value [edi] modify exact [];

#define WRAP_ADD(a,b) ((long)((U32)(a) + (U32)(b)))
#define WRAP_SUB(a,b) ((long)((U32)(a) - (U32)(b)))

/* All six configurations compile the entire function. They change local
 * lifetimes and use empty register constraints for Watcom scheduling. */
#if defined(PLAYER_SHOT_STORE)
# define fire_player_projectile player_shot_store
#elif defined(PLAYER_SHOT_ORIGIN)
# define fire_player_projectile player_shot_origin
#elif defined(PLAYER_SHOT_TRACE)
# define fire_player_projectile player_shot_trace
#elif defined(PLAYER_SHOT_SECTOR)
# define fire_player_projectile player_shot_sector
#elif defined(PLAYER_SHOT_AIM)
# define fire_player_projectile player_shot_aim
#endif

#if defined(PLAYER_SHOT_TRACE) || defined(PLAYER_SHOT_AIM)
# define DELTA_X use_eax
# define DELTA_Y use_edx
#else
# define DELTA_X
# define DELTA_Y
#endif

#if defined(PLAYER_SHOT_STORE) || defined(PLAYER_SHOT_ORIGIN)
# define HEIGHT z
#elif defined(PLAYER_SHOT_AIM)
# define HEIGHT muzzle_z
#else
# define HEIGHT dx
#endif

#ifdef PLAYER_SHOT_AIM
# define VISIBILITY_INDEX use_esi(use_edx(index))
# define STEP use_eax
#else
# define VISIBILITY_INDEX use_edx(index)
# define STEP
#endif

#if defined(PLAYER_SHOT_TRACE) || defined(PLAYER_SHOT_SECTOR)
# define READ_X
# define READ_Y
# define ADJUST_X use_ecx
# define ADJUST_Y use_edi
#elif defined(PLAYER_SHOT_STORE)
# define READ_X
# define READ_Y
# define ADJUST_X
# define ADJUST_Y
#else
# define READ_X use_ecx
# define READ_Y use_edi
# define ADJUST_X
# define ADJUST_Y
#endif
#ifdef PLAYER_SHOT_STORE
# define STORE_X use_ecx
#else
# define STORE_X
#endif

/* Take the three coordinates before moving back one step. Each variant
 * reuses locals that have reached their last use along this path. */
#define STEP_BACK(X, Y, Z) \
    do { \
        X = READ_X(sprite[index].x); \
        Y = READ_Y(sprite[index].y); \
        Z = sprite[index].z; \
        sprite[index].x = STORE_X(WRAP_SUB(ADJUST_X(X), STEP(vx))); \
        sprite[index].y = WRAP_SUB(ADJUST_Y(Y), STEP(vy)); \
        sprite[index].z = WRAP_SUB(Z, STEP(vz)); \
    } while (0)

#define SPAWN(SOUND, TILE, TAG) \
    do { \
        play_sound(SOUND, 0, 0, 0); \
        index = insertsprite(sector, 0); \
        s = &sprite[index]; \
        s->cstat = 128; \
        s->shade = -64; \
        s->pal = 0; \
        s->clipdist = 0; \
        s->xrepeat = 8; \
        s->yrepeat = 8; \
        s->xoffset = 0; \
        s->yoffset = 0; \
        s->tile = TILE; \
        s->angle = 0; \
        s->owner = 1; \
        s->lotag = TAG; \
        s->hitag = 0; \
        s->extra = 0; \
        s->x = x; \
        s->y = y; \
        s->z = z; \
        s->xvel = vx; \
        s->yvel = vy; \
        s->zvel = vz; \
        copybuf(s, &sprite_old_positions[index], 3); \
        sprite_visibility[VISIBILITY_INDEX >> 3] &= ~(1 << (index & 7)); \
    } while (0)

void fire_player_projectile(short);
#pragma aux fire_player_projectile parm [eax] modify exact [eax];

void fire_player_projectile(short type)
{
    long x, y, z, z0, distance, hit_x, hit_y, hit_z;
    long dx, dy;
#if defined(PLAYER_SHOT_STORE)
    short sector, hit_sector, vx, hit_wall, immediate, aim_x, vy, vz, index, aim_y, hit_sprite;
#elif defined(PLAYER_SHOT_ORIGIN)
    short aim_y, sector, immediate, vz, vx, aim_x, hit_sprite, hit_sector, index, vy, hit_wall;
#elif defined(PLAYER_SHOT_TRACE)
    short hit_wall, hit_sector, vy, aim_y, vx, vz, aim_x, immediate, sector, hit_sprite, index;
#elif defined(PLAYER_SHOT_SECTOR)
    short sector, hit_sector, vx, index, aim_x, immediate, vy, aim_y, hit_sprite, hit_wall, vz;
#elif defined(PLAYER_SHOT_AIM)
    short vy, vx, aim_y, sector, immediate, hit_sprite, index, hit_wall, vz, aim_x, hit_sector;
#else
    short sector, aim_y, vz, hit_sector, hit_wall, hit_sprite, vx, immediate, index, aim_x, vy;
#endif
    Sprite *s;

    if (!type) {
        alternate_fire_requested = 1;
        return;
    }
    x = player_x;
    y = player_y;
    z0 = player_z;
    player_action = 2;
    vx = sintable[(player_angle + 512) & 2047] >> 5;
    vy = sintable[player_angle & 2047] >> 5;
    vz = (100 - player_horizon) * 64;
    /* The angle adjustment only affects the starting position. */
    if ((int)projectile_selected_weapon == 3) {
        aim_x = sintable[(player_angle + 527) & 2047] >> 5;
        aim_y = sintable[(player_angle + 15) & 2047] >> 5;
    } else {
        aim_x = vx;
        aim_y = vy;
    }
    /* The caller sign-extends the word. Compare its unsigned value in SI. */
    if ((unsigned short)type >= (unsigned short)1 &&
        (unsigned short)type <= (unsigned short)3)
        --item_stock[projectile_selected_weapon];
    hitscan(x, y, WRAP_ADD(z0, 2048), player_sector, vx, vy, vz,
            &hit_sector, &hit_wall, &hit_sprite, &hit_x, &hit_y, &hit_z);
    dx = DELTA_X(WRAP_SUB(hit_x, x));
    dy = DELTA_Y(WRAP_SUB(hit_y, y));
    distance = ksqrt((U32)dx * dx + (U32)dy * dy);
    if (distance < 1024 && (int)hit_sprite != -1) {
        immediate = 1;
        x = hit_x;
        y = hit_y;
        z = hit_z;
    } else {
#ifdef PLAYER_SHOT_AIM
        long muzzle_z;
#endif
        immediate = 0;
        HEIGHT = WRAP_ADD(z0, 2048);
        if (distance >= 512) {
            x = WRAP_ADD(x, aim_x);
            y = WRAP_ADD(y, aim_y);
        }
        z = WRAP_ADD(HEIGHT, vz);
        distance = ksqrt((U32)vx * vx + (U32)vy * vy);
    }
    updatesector(x, y, &sector);
    if (sector < 0)
        return;

    /* The caller supplies a type from 0 to 3. */
    switch (type) {
    case 1:
        SPAWN(27, 0x31d, 0x100);
        break;
    case 2:
        SPAWN(46, 0x30b, 0xa00);
        break;
    case 3:
        SPAWN(64, 0x302, 0x100);
        break;
    }

    if ((int)immediate == 1) {
        if (distance > 700) {
#if defined(PLAYER_SHOT_STORE)
            STEP_BACK(x, y, dx);
#elif defined(PLAYER_SHOT_TRACE)
            STEP_BACK(dx, x, y);
#elif defined(PLAYER_SHOT_SECTOR)
            STEP_BACK(dy, x, y);
#elif defined(PLAYER_SHOT_AIM)
            STEP_BACK(dx, dy, z0);
#else
            STEP_BACK(dx, x, dy);
#endif
        }
        apply_projectile_hit(hit_sprite, index);
        start_sequence(index);
    } else {
        if ((int)++projectile_count > 511) {
            sprintf(error_buffer, player_projectile_overflow);
            report_game_error(error_buffer);
        }
        projectile_list[projectile_count] = index;
    }
}
