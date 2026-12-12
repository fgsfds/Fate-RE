/* Moving sprites, floor response and impact events. The two fixed-point
 * intrinsics follow PRAGMAS.H, Build Engine & Tools, copyright (c)
 * 1993-1997 Ken Silverman. See ../engine/BUILDLIC.TXT. */
typedef unsigned long U32;

#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, tile;
    signed char shade;
    unsigned char pal, clip_distance, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag;
    union { short value; struct { unsigned char low, high; } byte; } extra;
} Sprite;

typedef struct {
    long x, y;
    short point2;
    unsigned char rest[22];
} Wall;
#pragma pack()
typedef char check_strides[sizeof(Sprite) == 44 && sizeof(Wall) == 32 ? 1 : -1];
extern Sprite sprite[4096];
extern Wall wall[8192];

/* Empty constraints select registers without contributing instructions. */
extern long use_edi(long);
#pragma aux use_edi = parm [edi] value [edi] modify exact [];
extern long use_eax(long);
#pragma aux use_eax = parm [eax] value [eax] modify exact [];
extern long use_ebx(long);
#pragma aux use_ebx = parm [ebx] value [ebx] modify exact [];
extern long use_ecx(long);
#pragma aux use_ecx = parm [ecx] value [ecx] modify exact [];
extern long use_edx(long);
#pragma aux use_edx = parm [edx] value [edx] modify exact [];
extern long use_esi(long);
#pragma aux use_esi = parm [esi] value [esi] modify exact [];
extern short use_ax(short);
#pragma aux use_ax = parm [ax] value [ax] modify exact [];
extern short use_cx(short);
#pragma aux use_cx = parm [cx] value [cx] modify exact [];
extern short use_dx(short);
#pragma aux use_dx = parm [dx] value [dx] modify exact [];
extern short use_si(short);
#pragma aux use_si = parm [si] value [si] modify exact [];

extern long mulscale13(long, long);
#pragma aux mulscale13 = "imul ebx" "shrd eax, edx, 13" \
    parm nomemory [eax] [ebx] value [eax] modify exact [eax edx];
extern long dmulscale14(long, long, long, long);
#pragma aux dmulscale14 = "imul ebx" "xchg esi, eax" "mov ebx, edx" "imul edi" \
    "add eax, esi" "adc edx, ebx" "shrd eax, edx, 14" \
    parm nomemory [eax] [ebx] [esi] [edi] value [eax] modify exact [eax ebx edx esi];

extern volatile short listed_sprite_count;
extern short listed_sprites[1024];
extern short tilesizy[4096], sintable[2048];
extern long ticks_per_step;

extern int clipmove(long *, long *, long *, short *,
                    long, long, long, long, long, unsigned long);
#pragma aux clipmove parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern int getangle(long, long);
#pragma aux getangle parm [eax] [edx] value [eax] modify exact [eax edx];
extern int changespritesect(short, short);
#pragma aux changespritesect parm [eax] [edx] modify exact [eax ebx ecx edx];
extern void getzrange(long, long, long, short,
                      long *, long *, long *, long *,
                      long, unsigned long);
#pragma aux getzrange parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern int rand(void);
#pragma aux rand parm [] value [eax] modify exact [eax];
extern int abs(int);
#pragma aux abs parm [eax] value [eax] modify exact [eax];
extern void remove_listed_sprite(long);
#pragma aux remove_listed_sprite parm [eax] modify exact [eax];
extern void start_sequence(short);
#pragma aux start_sequence parm [eax] modify exact [eax];
extern void append_sprite_event(short, unsigned short);
#pragma aux append_sprite_event parm [eax] [edx] modify exact [eax edx];
extern void apply_sprite_blast(long);
#pragma aux apply_sprite_blast parm [eax] modify exact [eax];

#define WRAP_ADD(a, b) ((long)((U32)(a) + (U32)(b)))
#define WRAP_SUB(a, b) ((long)((U32)(a) - (U32)(b)))
#define WRAP_MUL(a, b) ((long)((U32)(a) * (U32)(b)))
#define IMPACT_TILE(tile) ((tile) == 0x23e || (tile) == 0x262 || (tile) == 0x353)

/* These builds vary scratch storage, register choices and evaluation order.
 * Each one compiles the full loop with the same globals and callees. */
#if defined(MOTION_KICK)
# define update_moving_sprite_physics motion_kick
#elif defined(MOTION_FALL)
# define update_moving_sprite_physics motion_fall
#elif defined(MOTION_WALL)
# define update_moving_sprite_physics motion_wall
#elif defined(MOTION_LOOP)
# define update_moving_sprite_physics motion_loop
#elif defined(MOTION_FLOOR)
# define update_moving_sprite_physics motion_floor
#endif

#if !defined(MOTION_LOOP) && !defined(MOTION_FLOOR)
# define GROUP_SCRATCH
#endif

void update_moving_sprite_physics(void);
#pragma aux update_moving_sprite_physics modify exact [eax];

void update_moving_sprite_physics(void)
{
#ifdef MOTION_LOOP
    int position;
#else
    short position;
#endif
#ifdef GROUP_SCRATCH
    struct {
        long vy, vx, floor_hit, floor_z, ceiling_hit, ceiling_z;
        long sin2, height_offset;
        unsigned long collision;
    } step;
# define vy step.vy
# define vx step.vx
# define floor_hit step.floor_hit
# define floor_z step.floor_z
# define ceiling_hit step.ceiling_hit
# define ceiling_z step.ceiling_z
# define sin2 step.sin2
# define height_offset step.height_offset
# define collision step.collision
#endif

    /* The list is one-based. Removal swaps in the tail and iteration still
     * advances, so the replacement waits until the next update. */
    for (position = 1; (short)position <= listed_sprite_count; ++position) {
#ifdef MOTION_LOOP
        short sector;
        short index = listed_sprites[(short)position];
        long height_offset, tick;
        long *coordinates;
        long ceiling_z, floor_z;
        long ceiling_hit = 0, floor_hit = 0;
        unsigned long collision = 0;
        short clip_result;
#else
        short index = listed_sprites[position];
# ifdef GROUP_SCRATCH
        long tick;
        long *coordinates;
# else
        long floor_z, ceiling_z, height_offset, tick;
        long *coordinates;
        long ceiling_hit = 0, floor_hit = 0;
        unsigned long collision = 0;
# endif
        short sector;
        unsigned short clip_result;
#endif
        long tile;
#ifdef GROUP_SCRATCH
        collision = 0;
        floor_hit = 0;
        ceiling_hit = 0;
#endif

#ifdef MOTION_LOOP
        if (use_dx(sprite[index].cstat & 0x80))
#else
        if (use_edx((short)(sprite[index].cstat & 0x80)))
#endif
            height_offset = (long)tilesizy[sprite[index].tile] * sprite[index].yrepeat * 2;
        else
            height_offset = 0;

#ifdef GROUP_SCRATCH
        tick = use_edi(ticks_per_step);
        sprite[index].z = use_edx(WRAP_ADD(sprite[index].z, WRAP_MUL(sprite[index].zvel, tick)));
# if defined(MOTION_FALL) || defined(MOTION_WALL)
        sprite[index].zvel = use_esi(use_si(sprite[index].zvel) + (U32)ticks_per_step * 100);
# else
        sprite[index].zvel = use_si((unsigned short)sprite[index].zvel + (U32)ticks_per_step * 100);
# endif
#else
        tick = ticks_per_step;
        sprite[index].z = WRAP_ADD(sprite[index].z, WRAP_MUL(sprite[index].zvel, tick));
        sprite[index].zvel = (short)((unsigned short)sprite[index].zvel + (U32)ticks_per_step * 100);
#endif
        sector = sprite[index].sector;
        coordinates = &sprite[index].x;
        clip_result = (unsigned short)clipmove(coordinates, &sprite[index].y, &sprite[index].z, &sector,
                             WRAP_MUL((U32)sprite[index].xvel << 9, tick),
                             WRAP_MUL((U32)sprite[index].yvel << 9, tick),
#ifdef GROUP_SCRATCH
                             use_eax(sprite[index].clip_distance * 2),
#else
                             sprite[index].clip_distance * 2,
#endif
                             height_offset, height_offset, 0);

        if (clip_result) {
#ifndef GROUP_SCRATCH
            long vx, vy;
#endif
#if defined(GROUP_SCRATCH) && !defined(MOTION_FALL) && !defined(MOTION_WALL)
            collision = use_edx((unsigned short)clip_result);
            vx = use_edx(sprite[index].xvel);
            vy = use_edx(sprite[index].yvel);
#else
            collision = (unsigned short)clip_result;
            vx = sprite[index].xvel;
            vy = sprite[index].yvel;
#endif
            if (WRAP_ADD(WRAP_MUL(vx, vx), WRAP_MUL(vy, vy)) >= 512) {
#if defined(GROUP_SCRATCH) && !defined(MOTION_FALL)
                unsigned int hit_wall = (unsigned short)use_ax(clip_result & 4095);
                long next = wall[hit_wall].point2;
#else
                unsigned int hit_wall = (unsigned int)clip_result & 4095;
                short next = wall[hit_wall].point2;
#endif
                unsigned long angle = (U32)getangle(WRAP_SUB(wall[next].x, wall[hit_wall].x),
                                                   WRAP_SUB(wall[next].y, wall[hit_wall].y)) + 512;
                /* Reflect in the wall normal, retaining one quarter speed. */
#ifdef GROUP_SCRATCH
                long cos2;
# ifdef MOTION_WALL
                sin2 = mulscale13(use_ax(sintable[(angle + 512) & 2047]), use_dx(sintable[angle & 2047]));
# else
                sin2 = mulscale13(sintable[(angle + 512) & 2047], sintable[angle & 2047]);
# endif
#else
                volatile long sin2 = mulscale13(sintable[(angle + 512) & 2047], sintable[angle & 2047]);
                long cos2;
#endif
#if defined(MOTION_KICK) || defined(MOTION_FALL)
                cos2 = use_edi(sintable[(angle * 2 + 512) & 2047]);
                vy = sprite[index].yvel;
                vx = sprite[index].xvel;
#elif defined(MOTION_WALL)
                cos2 = sintable[(angle * 2 + 512) & 2047];
                vx = use_eax(sprite[index].xvel);
                vy = use_edx(sprite[index].yvel);
#else
                cos2 = sintable[(angle * 2 + 512) & 2047];
                vx = sprite[index].xvel;
                vy = sprite[index].yvel;
#endif
                vx = -vx;
                vy = -vy;
                sprite[index].xvel = (short)(dmulscale14(vy, sin2, vx, cos2) >> 2);
                sprite[index].yvel = (short)(dmulscale14(vx, sin2, -vy, cos2) >> 2);
            }
        }

        if (sector >= 0 && sector != sprite[index].sector)
            changespritesect(index, sector);

        if (sprite[index].zvel >= 0) {
            /* Hide our own blocking bit only during the height query. */
            unsigned short cstat = sprite[index].cstat;
            sprite[index].cstat = cstat & 0xfffeU;
            getzrange(sprite[index].x, sprite[index].y, sprite[index].z, sprite[index].sector,
                        &ceiling_z, &ceiling_hit, &floor_z, &floor_hit,
                        sprite[index].clip_distance * 2, 0);
            sprite[index].cstat = cstat;

            if (WRAP_MUL(sprite[index].zvel, ticks_per_step) >
                WRAP_SUB(WRAP_SUB(floor_z, height_offset), sprite[index].z)) {
                /* A prior wall hit takes precedence over the floor event. */
                if (!collision)
                    collision = floor_hit;
                tile = sprite[index].tile;
                if (!IMPACT_TILE(tile)) {
                    if ((U32)floor_hit >= 0xc000UL) {
#ifdef MOTION_FALL
                        short angle = rand() & 2047;
                        sprite[index].xvel = (short)(sintable[(use_eax(angle) + 512) & 2047] >> 4);
                        sprite[index].zvel = use_ecx(-300);
                        sprite[index].yvel = (short)(sintable[(short)(angle & 2047)] >> 4);
#else
# if defined(MOTION_KICK) || defined(MOTION_FLOOR)
                        short angle = use_dx(rand() & 2047);
# else
                        short angle = rand() & 2047;
# endif
                        sprite[index].xvel = (short)(sintable[(angle + 512) & 2047] >> 4);
# ifdef MOTION_KICK
                        sprite[index].zvel = use_cx(-300);
# else
                        sprite[index].zvel = -300;
# endif
                        sprite[index].yvel = (short)(sintable[angle] >> 4);
#endif
                        sprite[index].z = WRAP_SUB(floor_z, height_offset);
                    } else {
                        sprite[index].zvel = (short)(-(sprite[index].zvel >> 1));
                        sprite[index].z = WRAP_SUB(floor_z, height_offset);
                        if ((sprite[index].lotag & 0xff00U) ||
#if defined(MOTION_FLOOR)
                            use_ebx(abs(sprite[index].zvel)) <= use_eax(WRAP_MUL(ticks_per_step, 65))) {
#elif defined(MOTION_WALL)
                            use_ebx(abs(sprite[index].zvel)) <= WRAP_MUL(use_edx(ticks_per_step), 65)) {
#elif defined(MOTION_LOOP)
                            abs(sprite[index].zvel) <= WRAP_MUL(ticks_per_step, 65)) {
#else
                            abs(sprite[index].zvel) <= WRAP_MUL(use_edx(ticks_per_step), 65)) {
#endif
                            if (sprite[index].extra.value & 0x8000U) {
#ifdef MOTION_WALL
                                remove_listed_sprite(use_eax(index));
#else
                                remove_listed_sprite(index);
#endif
                            } else {
                                short last_position, tail;
                                sprite[index].xvel = 0;
                                sprite[index].yvel = 0;
                                sprite[index].z = WRAP_SUB(floor_z, height_offset);
                                sprite[index].zvel = 0;
                                sprite[index].extra.byte.high &= 0xbf;
                                last_position = listed_sprite_count;
                                tail = listed_sprites[listed_sprite_count];
                                listed_sprite_count = (short)(last_position - 1);
#ifdef MOTION_FLOOR
                                listed_sprites[use_ecx(position)] = tail;
#else
                                listed_sprites[(short)position] = tail;
#endif
                                start_sequence(index);
                            }
                        }
                    }
                }
            }
        }

        if (collision) {
#ifdef MOTION_LOOP
            if (use_dx(sprite[index].hitag & 0x200))
#else
            if (use_edx((short)(sprite[index].hitag & 0x200)))
#endif
                append_sprite_event(index, (unsigned short)collision);
            tile = sprite[index].tile;
            if (IMPACT_TILE(tile)) {
                short last_position, tail;
                if (collision < 0x8000UL)
                    sprite[index].extra.byte.high |= 0x20;
                start_sequence(index);
                apply_sprite_blast(index);
#if defined(MOTION_FALL)
                last_position = use_si(listed_sprite_count);
                tail = listed_sprites[listed_sprite_count];
#elif defined(GROUP_SCRATCH)
                last_position = listed_sprite_count;
                tail = use_ax(listed_sprites[listed_sprite_count]);
#else
                last_position = listed_sprite_count;
                tail = listed_sprites[listed_sprite_count];
#endif
                listed_sprite_count = (short)(last_position - 1);
#ifdef GROUP_SCRATCH
                listed_sprites[use_edx(position)] = tail;
#else
                listed_sprites[(short)position] = tail;
#endif
                sprite[index].extra.byte.high &= 0xbf;
            }
        }
    }
}
