/* Actor sprite setup and close player contact.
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
extern short tilesizy[], projectile_count, projectile_list[];
extern long player_x, player_y, player_z;
extern volatile unsigned char player_mode;
extern short player_action, projectile_close_hit_tile;
extern char actor_projectile_overflow[], error_buffer[];
extern long ksqrt(long);
#pragma aux ksqrt parm [eax] modify exact [eax];
extern void adjust_status_value(long);
#pragma aux adjust_status_value parm [eax] modify exact [eax];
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

/* Empty constraints influence Watcom's register allocation. The complete
 * routine and switch are emitted for each of the four builds. */
extern long use_eax(long);
#pragma aux use_eax = parm [eax] value [eax] modify exact [];
extern long use_edx(long);
#pragma aux use_edx = parm [edx] value [edx] modify exact [];
extern long use_ebx(long);
#pragma aux use_ebx = parm [ebx] value [ebx] modify exact [];
extern long use_ecx(long);
#pragma aux use_ecx = parm [ecx] value [ecx] modify exact [];
extern short use_ax(short);
#pragma aux use_ax = parm [ax] value [ax] modify exact [];

#if defined(ACTOR_AIM)
# define activate_sprite_at_position actor_aim
#elif defined(ACTOR_ORIGIN)
# define activate_sprite_at_position actor_origin
#elif defined(ACTOR_CALLS)
# define activate_sprite_at_position actor_calls
#endif

#define WRAP_ADD(a,b) ((long)((U32)(a) + (U32)(b)))
#define WRAP_SUB(a,b) ((long)((U32)(a) - (U32)(b)))

#if defined(ACTOR_ORIGIN) || defined(ACTOR_CALLS)
# define SOUND_Y(y) (y)
#else
# define SOUND_Y(y) use_eax(y)
#endif
#if defined(ACTOR_ORIGIN)
# define SOURCE_ANGLE (sprite[actor].angle)
# define SOUND_FOUR play_sound(155, sprite[actor].x, use_ebx(sprite[actor].y), 0)
#elif defined(ACTOR_AIM)
# define SOURCE_ANGLE use_ax(sprite[actor].angle)
# define SOUND_FOUR play_sound(155, sprite[actor].x, sprite[actor].y, use_ecx(0))
#else
# define SOURCE_ANGLE use_ax(sprite[actor].angle)
# define SOUND_FOUR play_sound(155, sprite[actor].x, sprite[actor].y, 0)
#endif
#ifdef ACTOR_CALLS
# define NEW_SPRITE (&sprite[use_edx(index)])
# define VISIBILITY_BYTE (index >> 3)
#else
# define NEW_SPRITE (&sprite[(short)index])
# define VISIBILITY_BYTE (use_edx(index) >> 3)
#endif
#ifdef ACTOR_AIM
# define VELOCITY_Z use_ax(vz)
#else
# define VELOCITY_Z vz
#endif

/* Keep the stores in each case. Watcom shares several of their tails. */
#define SPAWN(REPEAT, TILE, ANGLE, OWNER, TAG) \
    do { \
        index = insertsprite(sector, 0); \
        s = NEW_SPRITE; \
        s->cstat = 128; \
        s->shade = -64; \
        s->pal = 0; \
        s->clipdist = 0; \
        s->xrepeat = REPEAT; \
        s->yrepeat = REPEAT; \
        s->xoffset = 0; \
        s->yoffset = 0; \
        s->tile = TILE; \
        s->x = spawn_x; \
        s->y = spawn_y; \
        s->z = WRAP_ADD(z0, vz >> 1); \
        s->angle = ANGLE; \
        s->owner = OWNER; \
        s->lotag = TAG; \
        s->hitag = 0; \
        s->extra = 0; \
        s->xvel = vx; \
        s->yvel = vy; \
        s->zvel = VELOCITY_Z; \
        copybuf(s, &sprite_old_positions[index], 3); \
        sprite_visibility[VISIBILITY_BYTE] &= ~(1 << (index & 7)); \
    } while (0)

void activate_sprite_at_position(short, long, long, long, short, unsigned char);
#pragma aux activate_sprite_at_position parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void activate_sprite_at_position(short actor, long x, long y, long z, short speed, unsigned char type)
{
    long x0, y0, z0, dx, dy, dz;
    int distance;
    long spawn_x, spawn_y;
#if defined(ACTOR_AIM)
    short vx, sector, vy, index, vz;
#elif defined(ACTOR_CALLS)
    short vy, sector, vx, vz, index;
#else
    short sector, vy, index, vx, vz;
#endif
    float scale;
    Sprite *s;

    if (x == player_x && y == player_y)
        player_action = 2;
    x0 = sprite[actor].x;
    y0 = sprite[actor].y;
    z0 = WRAP_SUB(sprite[actor].z, (long)tilesizy[sprite[actor].tile] * sprite[actor].yrepeat);
    dx = WRAP_SUB(x, x0);
    dy = WRAP_SUB(y, y0);
    dz = WRAP_SUB(z, z0);
    distance = ksqrt((U32)dx * dx + (U32)dy * dy);
    /* Watcom keeps the ratio in the x87 stack. The original runs this
     * calculation even at zero distance, with masked FP exceptions. */
    scale = (float)speed / distance;
    vx = dx * scale;
    vy = dy * scale;
    vz = dz * scale;

    if (distance < 512 && x == player_x && y == player_y && z == player_z) {
        adjust_status_value(-50);
        if ((int)player_mode != 2) {
            if (!type)
                projectile_close_hit_tile = 0x327;
            else if ((int)type == 1)
                projectile_close_hit_tile = 0x323;
            else if ((int)type == 2)
                projectile_close_hit_tile = 0x327;
            else if ((int)type == 3)
                projectile_close_hit_tile = 0x362;
            else if ((int)type == 4)
                projectile_close_hit_tile = 0x303;
        }
        return;
    }
    spawn_x = WRAP_ADD(x0, vx >> 1);
    spawn_y = WRAP_ADD(y0, vy >> 1);
    updatesector(spawn_x, spawn_y, &sector);
    if (sector < 0)
        return;

    /* The original requires a type in [0, 5]. An out-of-range selector
     * reaches the append without an initialized index. */
    switch (type) {
    case 0:
        play_sound(64, sprite[actor].x, sprite[actor].y, 0);
        SPAWN(8, 0x2fe, SOURCE_ANGLE, 2, 0x100);
        break;
    case 1:
        play_sound(46, sprite[actor].x, SOUND_Y(sprite[actor].y), 0);
        SPAWN(6, 0x30b, 0, 2, 0xa00);
        break;
    case 2:
        play_sound(27, sprite[actor].x, sprite[actor].y, 0);
        SPAWN(8, 0x311, SOURCE_ANGLE, 2, 0x100);
        break;
    case 3:
        play_sound(79, sprite[actor].x, sprite[actor].y, 0);
        SPAWN(8, 0x366, SOURCE_ANGLE, 2, 0x3000);
        break;
    case 4:
        SOUND_FOUR;
        SPAWN(8, 0x30e, 0, 2, 0x100);
        break;
    case 5:
        play_sound(162, sprite[actor].x, SOUND_Y(sprite[actor].y), 0);
        SPAWN(18, 0x366, 0, actor, 0x4200);
        break;
    }

    if ((int)++projectile_count > 511) {
        sprintf(error_buffer, actor_projectile_overflow);
        report_game_error(error_buffer);
    }
#ifdef ACTOR_ORIGIN
    projectile_list[use_eax(projectile_count)] = index;
#else
    projectile_list[projectile_count] = index;
#endif
}
