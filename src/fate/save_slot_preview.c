// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Save slot view, camera interpolation and weapon overlay. */
#pragma pack(1)
typedef struct {
    signed char forward, side, turn;
    short buttons;
} FrameInput;
typedef struct {
    unsigned char before_floor_shade[28];
    signed char floorshade;
    unsigned char after_floor_shade[11];
} FrameSector;
typedef struct {
    unsigned char reserved[7];
    long tile, scale;
} PreviewFrame;
typedef struct { unsigned char bytes[13], flags, rest[30]; } PreviewSprite;
#pragma pack()

extern unsigned char *save_preview_pixels;
extern short listener_index, preview_sprite[], preview_angle[], preview_previous_angle[], preview_sector[];
extern short weapon_tile, weapon_x_offset, weapon_y_offset;
extern unsigned long preview_x[], preview_y[], preview_z[], preview_horizon[], preview_phase[];
extern unsigned long preview_previous_x[], preview_previous_y[], preview_previous_z[];
extern unsigned long preview_previous_horizon[], preview_previous_phase[];
extern long preview_scale;
extern PreviewSprite sprite[];
extern PreviewFrame *preview_frames[];
extern FrameInput weapon_input[];
extern FrameSector sector[];

extern void setviewtotile(short, long, long);
extern void setviewback(void);
extern void drawrooms(long, long, long, short, long, short);
extern void drawmasks(void);
extern void draw_weapon_overlay(long, int, int, int, int, int);

/* The original jumps into update_menu_selection's six-pop return.
 * The compiler allocates two local slots for X and the horizon. */
extern void restore_saved_registers(void);
#pragma aux restore_saved_registers aborts modify exact [eax];
extern void release_preview(void);
#pragma aux release_preview = "add esp,8" modify exact [];

extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

void render_save_slot_preview(short slot)
{
    unsigned long x, y, z, horizon, phase;
    short angle;

    if (!save_preview_pixels)
        goto done;

    setviewtotile(4094, 200, 320);
    sprite[preview_sprite[listener_index]].flags |= 128;

    /* As in the gameplay frame, the coordinate differences wrap to 32
     * bits before the signed fixed-point multiply. */
    x = preview_previous_x[listener_index]
        + mulscale16(preview_x[listener_index] - preview_previous_x[listener_index], preview_scale);
    y = preview_previous_y[listener_index]
        + mulscale16(preview_y[listener_index] - preview_previous_y[listener_index], preview_scale);
    z = preview_previous_z[listener_index]
        + mulscale16(preview_z[listener_index] - preview_previous_z[listener_index], preview_scale);
    horizon = preview_previous_horizon[listener_index]
        + mulscale16(preview_horizon[listener_index] - preview_previous_horizon[listener_index], preview_scale);
    /* The preview computes the same fifth product but never uses the result. */
    phase = preview_previous_phase[listener_index]
        + mulscale16(preview_phase[listener_index] - preview_previous_phase[listener_index], preview_scale);
    (void)phase;
    angle = preview_previous_angle[listener_index]
        + mulscale16(((preview_angle[listener_index] + 1024 - preview_previous_angle[listener_index])
                      & 2047) - 1024, preview_scale);

    drawrooms(x, y, z, angle, horizon, preview_sector[listener_index]);
    drawmasks();
    if (weapon_tile)
        draw_weapon_overlay(weapon_tile, sector[preview_sector[listener_index]].floorshade,
            weapon_input[listener_index].forward | weapon_input[listener_index].turn |
            weapon_input[listener_index].side, weapon_input[listener_index].buttons & 256,
            weapon_x_offset, weapon_y_offset);

    sprite[preview_sprite[listener_index]].flags &= 127;
    setviewback();
    preview_frames[slot]->tile = 4094;
    preview_frames[slot]->scale = 24576;
done:
    release_preview();
    restore_saved_registers();
}
