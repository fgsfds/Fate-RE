/* As in the original, insertion is assumed to succeed. */
#include "sprtmpl.h"
#include "bsprite.h"
#pragma pack(1)
typedef struct { long x, y, z; } SpritePosition;
#pragma pack()

typedef char CheckSpritePositionSize[sizeof(SpritePosition) == 12 ? 1 : -1];

extern SpritePosition sprite_old_positions[];
extern unsigned char sprite_visibility[];
extern int insertsprite(short sector, short status);
#include "copybuf.h"

short spawn_sprite_at_position(short type, const SpritePosition *position, short sector)
{
    short slot;
    spritetype *s;
    slot = insertsprite(sector, sprite_templates[type].statnum);
    s = &sprite[slot];
    s->x = position->x;
    s->y = position->y;
    s->z = position->z;
    s->cstat = sprite_templates[type].cstat;
    s->shade = sprite_templates[type].shade;
    s->pal = sprite_templates[type].pal;
    s->clipdist = sprite_templates[type].clipdist;
    s->xrepeat = sprite_templates[type].xrepeat;
    s->yrepeat = sprite_templates[type].yrepeat;
    s->xoffset = sprite_templates[type].xoffset;
    s->yoffset = sprite_templates[type].yoffset;
    s->picnum = sprite_templates[type].picnum;
    s->ang = sprite_templates[type].ang;
    s->xvel = sprite_templates[type].xvel;
    s->yvel = sprite_templates[type].yvel;
    s->zvel = sprite_templates[type].zvel;
    s->owner = sprite_templates[type].owner;
    s->lotag = sprite_templates[type].lotag;
    s->hitag = sprite_templates[type].hitag;
    s->extra = sprite_templates[type].extra;
    copybuf(s, &sprite_old_positions[slot], 3);
    sprite_visibility[slot >> 3] &= ~(1 << (slot & 7));
    return slot;
}
