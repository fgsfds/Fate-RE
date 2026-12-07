#pragma pack(push, 1)
typedef struct {
    long x, y, z;
    unsigned short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} ActorProjectileSprite;
#pragma pack(pop)

typedef char actor_projectile_sprite_size_check[
    sizeof(ActorProjectileSprite) == 44 ? 1 : -1];

#define INITIALIZE_PROJECTILE_SPRITE_BASE(sprite, repeat_value) \
    sprite->cstat = 0x80; \
    sprite->shade = (signed char)0xc0; \
    sprite->pal = 0; \
    sprite->clipdist = 0; \
    sprite->xrepeat = (repeat_value); \
    sprite->yrepeat = (repeat_value)

#if defined(ACTOR_PROJECTILE_COMMON)
void actor_projectile_sprite_common(volatile ActorProjectileSprite *sprite);
#pragma aux actor_projectile_sprite_common "actor_projectile_sprite_common" \
    parm [esi] modify exact [];
void actor_projectile_sprite_common(volatile ActorProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE_BASE(sprite, 8);
}
#elif defined(ACTOR_PROJECTILE_ONE)
void actor_projectile_sprite_type_one(volatile ActorProjectileSprite *sprite);
#pragma aux actor_projectile_sprite_type_one "actor_projectile_sprite_type_one" \
    parm [esi] modify exact [];
void actor_projectile_sprite_type_one(volatile ActorProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE_BASE(sprite, 6);
    sprite->xoffset = 0;
    sprite->yoffset = 0;
    sprite->picnum = 0x30b;
    sprite->ang = 0;
    sprite->owner = 2;
}
#elif defined(ACTOR_PROJECTILE_FOUR)
void actor_projectile_sprite_type_four(volatile ActorProjectileSprite *sprite);
#pragma aux actor_projectile_sprite_type_four "actor_projectile_sprite_type_four" \
    parm [esi] modify exact [];
void actor_projectile_sprite_type_four(volatile ActorProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE_BASE(sprite, 8);
    sprite->xoffset = 0;
    sprite->yoffset = 0;
    sprite->picnum = 0x30e;
    sprite->ang = 0;
    sprite->owner = 2;
}
#elif defined(ACTOR_PROJECTILE_FIVE)
void actor_projectile_sprite_type_five(volatile ActorProjectileSprite *sprite);
#pragma aux actor_projectile_sprite_type_five "actor_projectile_sprite_type_five" \
    parm [esi] modify exact [];
void actor_projectile_sprite_type_five(volatile ActorProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE_BASE(sprite, 18);
    sprite->xoffset = 0;
    sprite->yoffset = 0;
    sprite->picnum = 0x366;
    sprite->ang = 0;
    sprite->lotag = 0x4200;
    sprite->hitag = 0;
}
#else
#error Select one actor projectile sprite variant
#endif