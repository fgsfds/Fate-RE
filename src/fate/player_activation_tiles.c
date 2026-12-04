/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
   See BUILDLIC.TXT. */
#pragma pack(push,1)
typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} ActivationWall;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} ActivationSprite;
#pragma pack(pop)

typedef char activation_wall_size[sizeof(ActivationWall)==32 ? 1 : -1];
typedef char activation_sprite_size[sizeof(ActivationSprite)==44 ? 1 : -1];

extern volatile ActivationWall activation_walls[8192];
extern volatile ActivationSprite activation_sprites[4096];

#define WALL_AT(at) (*(volatile ActivationWall *)((volatile unsigned char *)&activation_walls+(at)))
#define SPRITE_AT(at) (*(volatile ActivationSprite *)((volatile unsigned char *)&activation_sprites+(at)))

/* Each byte offset comes from the live callback-current index in EAX. */
void activation_wall_tile_567(unsigned long offset);
#pragma aux activation_wall_tile_567 parm [eax] modify exact [];
void activation_wall_tile_567(unsigned long offset)
{
    WALL_AT(offset).overpicnum=0x567;
}

void activation_wall_tile_568(unsigned long offset);
#pragma aux activation_wall_tile_568 parm [eax] modify exact [];
void activation_wall_tile_568(unsigned long offset)
{
    WALL_AT(offset).overpicnum=0x568;
}

void activation_sprite_tile_568(unsigned long offset);
#pragma aux activation_sprite_tile_568 parm [eax] modify exact [];
void activation_sprite_tile_568(unsigned long offset)
{
    SPRITE_AT(offset).picnum=0x568;
}
