// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Render, display and transfer the preview for a saved game. */
#include "dosio.h"
#include "saverow.h"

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

extern long presentation_width, presentation_height;
extern unsigned char save_preview_lock;
extern char save_preview_filename[];
extern const char save_preview_format[];
extern int preview_sprintf(char *destination, const char *format, ...);
#pragma aux preview_sprintf "sprintf_" parm caller [] modify exact [eax edx];
extern void rotatesprite(long, long, long, short, short, signed char, unsigned char,
                         unsigned char, long, long, long, long);

extern void *memset(void *, int, unsigned);
#pragma aux memset modify exact [eax ebx edx];
/* Return through the shared epilogue for the menu's five saved registers. */
extern void menu_restore_without_ebp(void);
#pragma aux menu_restore_without_ebp aborts modify exact [];

/* The preview buffer test and the cache lock use separate registers. */
extern unsigned long keep_preview_pixels(unsigned long);
#pragma aux keep_preview_pixels = parm [edx] value [edx] modify exact [];
extern unsigned long keep_preview_lock(unsigned long);
#pragma aux keep_preview_lock = parm [esi] value [esi] modify exact [];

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
    /* For a preview, the row values hold the tile and scale. */
    save_slot_menu_rows[slot]->detail.preview.tile = 4094;
    save_slot_menu_rows[slot]->detail.preview.scale = 24576;
done:
    release_preview();
    restore_saved_registers();
}

void draw_save_slot_preview(void)
{
    if (save_preview_pixels)
        rotatesprite(14L << 16, 24L << 16, 28000, 512, 4094, 0, 0, 22,
                     0, 0, presentation_width - 1, presentation_height - 1);
}

void write_save_slot_preview(int slot)
{
    unsigned long available = (unsigned long)save_preview_pixels;
    char *filename = save_preview_filename;
    int file;

    if (!available) {
        available = save_preview_lock;
        if (available != 255)
            return;
    }

    preview_sprintf(filename, save_preview_format, slot);
    file = dos_open(filename, 0x222, 0x180);
    if (file != -1) {
        lseek(file, 0, 0);
        write(file, save_preview_pixels, 320 * 200U);
        close(file);
    }
}

void read_save_slot_preview(int slot)
{
    unsigned long available = keep_preview_pixels((unsigned long)save_preview_pixels);
    char *filename = save_preview_filename;
    unsigned char *pixels;
    int file;

    if (!available) {
        available = keep_preview_lock(save_preview_lock);
        if (available != 255)
            menu_restore_without_ebp();
    }

    pixels = save_preview_pixels;
    preview_sprintf(filename, save_preview_format, slot);
    file = dos_open(filename, 0x202);
    if (file != -1) {
        lseek(file, 0, 0);
        if (!read(file, pixels, 320 * 200U))
            memset(pixels, 0, 320 * 200U);
        close(file);
        menu_restore_without_ebp();
    }
    memset(pixels, 0, 320 * 200U);
    menu_restore_without_ebp();
}
