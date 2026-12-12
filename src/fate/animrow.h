#ifndef FATE_ANIMROW_H
#define FATE_ANIMROW_H

/* Offsets use 24 pairs of signed words per slot. The actions are
 * independent of the number of frames that a definition can reach. */
enum { WEAPON_COUNT = 8, WEAPON_FRAMES = 24 };

typedef struct {
    short base_tile, ready_tile;
    short lower_start, lower_end;
    short primary_start, primary_end, primary_fire, primary_projectile;
    short secondary_start, secondary_end, secondary_fire, secondary_projectile;
} WeaponAnimation;

typedef char animation_size_check[sizeof(WeaponAnimation) == 24 ? 1 : -1];
/* The final trigger word also marks the first frame. */
extern short board7_trigger_sectors[16];
extern WeaponAnimation weapon_animations[WEAPON_COUNT];

#endif
