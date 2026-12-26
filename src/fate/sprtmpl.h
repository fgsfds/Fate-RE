#ifndef FATE_SPRTMPL_H
#define FATE_SPRTMPL_H

/* The icon and type searches include the zero-filled tail. */
#define SPRITE_TEMPLATE_COUNT 129
#pragma pack(1)
typedef struct {
    short cstat;
    signed char shade;
    unsigned char pal, clipdist, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short picnum, ang, xvel, yvel, zvel, owner, statnum, lotag, hitag, extra, type;
} SpriteTemplate;
#pragma pack()
typedef char CheckSpriteTemplateSize[sizeof(SpriteTemplate) == 31 ? 1 : -1];

extern SpriteTemplate sprite_templates[SPRITE_TEMPLATE_COUNT];
extern short weapon_action, weapon_animation_state, selected_weapon, displayed_weapon;
extern short weapon_tile, close_hit_tile;
extern short moving_sprite_count, pan_sector_count, float_sprite_count, projectile_count;
extern short map_x, map_scale_or_y, map_offset_y;
extern short button_latch_disabled, held_sprite, map_mode, mouse_motion_disabled;
extern short inventory_grid[6][6], trigger_count;
extern unsigned char cursor_mode;
extern long world_tilt;

#endif
