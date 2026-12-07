#pragma pack(push, 1)
typedef struct {
    long x, y, z;
    unsigned short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} ProjectileSprite;
#pragma pack(pop)

typedef char projectile_sprite_size_check[sizeof(ProjectileSprite) == 44 ? 1 : -1];

#define INITIALIZE_PROJECTILE_SPRITE(tile_value, lotag_value) \
    sprite->cstat = 0x80; \
    sprite->shade = (signed char)0xc0; \
    sprite->pal = 0; \
    sprite->clipdist = 0; \
    sprite->xrepeat = 8; \
    sprite->yrepeat = 8; \
    sprite->xoffset = 0; \
    sprite->yoffset = 0; \
    sprite->picnum = (tile_value); \
    sprite->ang = 0; \
    sprite->owner = 1; \
    sprite->lotag = (lotag_value); \
    sprite->hitag = 0; \
    sprite->extra = 0

#if defined(PROJECTILE_BOLT)
void init_player_bolt_sprite(volatile ProjectileSprite *sprite);
#pragma aux init_player_bolt_sprite "init_player_bolt_sprite" parm [esi] modify exact [];
void init_player_bolt_sprite(volatile ProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE(0x31d, 0x100);
}
#elif defined(PROJECTILE_SPREAD)
void init_player_spread_sprite(volatile ProjectileSprite *sprite);
#pragma aux init_player_spread_sprite "init_player_spread_sprite" parm [esi] modify exact [];
void init_player_spread_sprite(volatile ProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE(0x30b, 0xa00);
}
#elif defined(PROJECTILE_HEAVY)
void init_player_heavy_sprite(volatile ProjectileSprite *sprite);
#pragma aux init_player_heavy_sprite "init_player_heavy_sprite" parm [esi] modify exact [];
void init_player_heavy_sprite(volatile ProjectileSprite *sprite)
{
    INITIALIZE_PROJECTILE_SPRITE(0x302, 0x100);
}
#else
#error Select one projectile sprite variant
#endif