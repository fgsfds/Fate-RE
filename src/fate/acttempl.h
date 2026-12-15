#ifndef ACTTEMPL_H
#define ACTTEMPL_H

/* The board loader copies these fields into the engine's 44-byte Sprite. */
#pragma pack(1)
typedef struct {
    short cstat;
    signed char shade;
    unsigned char palette, clip_distance, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short tile, angle, xvel, yvel, zvel, owner;
    short status, lotag, hitag, extra;
} ActorTemplate;
#pragma pack()
typedef char check_template_size[sizeof(ActorTemplate) == 29 ? 1 : -1];

extern ActorTemplate actor_templates[11];

#endif
