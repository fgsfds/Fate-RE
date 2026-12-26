#include "movement.h"

extern long move_ceiling_z, move_ceiling_hit, move_floor_z, move_floor_hit;
#pragma aux clipmove modify exact [eax ebx ecx edx];
#pragma aux changespritesect modify exact [eax edx];
#pragma aux getzrange modify exact [eax ebx ecx edx];

/* Keep the sprite offsets and collision result in their original Watcom registers. */
extern int preserve_collision(int);
#pragma aux preserve_collision = parm [edi] value [edi] modify exact [];
extern short hold_cstat(short);
#pragma aux hold_cstat = parm [ax] value [ax] modify exact [];
extern int hold_alignment_flag(int);
#pragma aux hold_alignment_flag = parm [eax] value [eax] modify exact [];
extern short hold_clipped_sector(short);
#pragma aux hold_clipped_sector = parm [dx] value [dx] modify exact [];

extern int hold_repeat(int);
#pragma aux hold_repeat = parm [eax] value [eax] modify exact [];

int move_sprite(short slot, long dx, long dy, long dz, int ceiling_distance, int floor_distance, int clip_type);
#pragma aux move_sprite parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
int move_sprite(short slot, long dx, long dy, long dz, int ceiling_distance, int floor_distance, int clip_type)
{
    spritetype *target = &sprite[slot];
    int z_offset;
    short where, saved_cstat;
    short clipped_sector;
    int collision, raw_collision;
    long z;

    if (!hold_alignment_flag((short)hold_cstat(target->cstat) & 128)) {
        z_offset = -(2 * (hold_repeat(target->yrepeat) * tilesizy[target->picnum]));
    } else
        z_offset = 0;

    where = target->sectnum;
    z = target->z + z_offset;
    raw_collision = clipmove(&target->x, &target->y, &z, &where, dx, dy,
                              target->clipdist << 2, ceiling_distance, floor_distance, (unsigned char)clip_type);
    clipped_sector = hold_clipped_sector(where);
    collision = preserve_collision(raw_collision);
    if (clipped_sector < 0)
        collision = -1;
    if (where != target->sectnum && where >= 0)
        changespritesect(slot, where);

    /* Exclude the moving sprite from the vertical collision query. */
    saved_cstat = target->cstat;
    target->cstat &= ~1;
    getzrange(target->x, target->y, target->z - 1, target->sectnum,
                &move_ceiling_z, &move_ceiling_hit, &move_floor_z, &move_floor_hit,
                target->clipdist << 2, (unsigned char)clip_type);
    target->cstat = saved_cstat;

    z = target->z + z_offset + dz;
    if (z <= move_ceiling_z || z > move_floor_z) {
        if (!(short)collision)
            return 0x4000 + where;
    } else {
        target->z = z - z_offset;
    }
    return (short)collision;
}
