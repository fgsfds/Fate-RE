#include "acttempl.h"

/* Rebuild the current board's sprites from saved actors and sprite templates. */
typedef struct {
    long x, y, z;
    short cstat, tile;
    unsigned char shade, palette, clip_distance, unused, xrepeat, yrepeat, xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} RestoredSprite;
/* The routine owns six four-byte slots, with short and byte views where
 * the original loaded only the low bits. */
typedef union {
    long full;
    short low;
} RestoreWordSlot;

typedef union {
    short word;
    unsigned char bytes[2];
} RestoreShortSlot;

typedef struct {
    RestoreWordSlot sprite_result;
    RestoreWordSlot sector_scratch;
    long cstat;
    RestoreWordSlot slot;
    RestoreShortSlot sprite_short;
    short reserved_sprite;
    signed char template_number;
    unsigned char reserved_template[3];
} RestoreFrame;

typedef char restore_frame_size[(sizeof(RestoreFrame) == 24) ? 1 : -1];

extern RestoredSprite restored_sprite[];
extern unsigned char actor_kind[], saved_actor_board[], saved_actor_mode[];
extern signed char saved_actor_active[], restored_current_board;
extern short restored_actor_sprite[], restored_sprite_actor[];
extern short saved_actor_lotag[], restored_tile_height[], inactive_actor_tiles[];
/* Two consecutive GAMEDATA fields: 4509 tile words followed by 501 health
 * words. Raw byte modes can read into health; retain the complete backing. */
extern short restored_actor_tile_health_words[501 * 9 + 501];
extern long saved_actor_x[], saved_actor_y[], saved_actor_z[], restored_actor_z_offset[], restored_sector_floor[];
extern long restored_sprite_position[];
extern unsigned char restored_sprite_interpolated[];
extern char restore_actor_error_buffer[];
extern const char restore_actor_sector_error[];
/* The original uses a signed byte index and does not bounds-check it.
 * Use Watcom's flat address arithmetic for the packed record. */
#define TEMPLATE_AT(offset) (*(const ActorTemplate *)((unsigned long)actor_templates + (unsigned long)(offset)))

/* The sector search may keep the incoming low word on an early return.
 * Pass the address of the actual slot and leave its incoming bytes intact. */
extern void update_restored_actor_sector(long, long, volatile short *);
#pragma aux update_restored_actor_sector "updatesector_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int insert_restored_actor_sprite(int, int);
#pragma aux insert_restored_actor_sprite "insertsprite_" parm [eax] [edx] modify exact [eax edx];
extern void report_game_error(const char *);
#pragma aux report_game_error parm [eax] modify exact [eax];

/* Watcom emits the five pushes. The caller releases their 20 bytes only
 * after reloading actor_kind. No automatic storage is touched in between.
 * The fixed signature and absence of "caller" suppress automatic cleanup. */
extern int format_actor_restore_error(char *, const char *, long, long, long);
#pragma aux format_actor_restore_error "sprintf_" parm [] modify exact [eax];
extern void finish_invalid_actor_message(long);
#pragma aux finish_invalid_actor_message = "add esp,14h" parm [eax] modify exact [];

/* Build Engine & Tools, PRAGMAS.H, copyright (c) 1993-1997 Ken Silverman.
 * See ../engine/BUILDLIC.TXT. Copy the three 32-bit coordinates. */
extern void copybuf(const void *, void *, int);
#pragma aux copybuf = "rep movsd" parm [esi] [edi] [ecx] modify exact [ecx esi edi];

/* Zero-byte bindings preserve the original Watcom register assignments. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern long in_sector_ebx(long);
#pragma aux in_sector_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char cl_value(void);
#pragma aux cl_value = value [cl] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = parm [edi] value [edi] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
extern short in_di(short);
#pragma aux in_di = parm [di] value [di] modify exact [];
#define load_active_restore_tile(byte_offset, mode) \
    in_di(((volatile short *)((unsigned char *)&restored_actor_tile_health_words \
        + (byte_offset)))[(mode)])
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = parm [al] value [al] modify exact [];
extern long eax_value(void);
#pragma aux eax_value = value [eax] modify exact [];
extern long ebx_value(void);
#pragma aux ebx_value = value [ebx] modify exact [];
extern long ecx_value(void);
#pragma aux ecx_value = value [ecx] modify exact [];
extern long edx_value(void);
#pragma aux edx_value = value [edx] modify exact [];
extern long edi_value(void);
#pragma aux edi_value = value [edi] modify exact [];
extern long esi_value(void);
#pragma aux esi_value = value [esi] modify exact [];
extern short ax_value(void);
#pragma aux ax_value = value [ax] modify exact [];
extern short dx_value(void);
#pragma aux dx_value = value [dx] modify exact [];
extern short di_value(void);
#pragma aux di_value = value [di] modify exact [];
extern signed char al_value(void);
#pragma aux al_value = value [al] modify exact [];

extern void hold_restore_eax(long);
#pragma aux hold_restore_eax = parm [eax] modify exact [];
extern void hold_restore_esi(long);
#pragma aux hold_restore_esi = parm [esi] modify exact [];
extern void hold_restore_ecx(long);
#pragma aux hold_restore_ecx = parm [ecx] modify exact [];
extern void hold_restore_edi(long);
#pragma aux hold_restore_edi = parm [edi] modify exact [];

void restore_board_actor_sprites(void);
#pragma aux restore_board_actor_sprites modify exact [eax];

void restore_board_actor_sprites(void)
{
    volatile RestoreFrame frame;
    long row, template_number, template_offset, sprite_index;
    unsigned char mask;
    long seven_times_index, template_index;

    in_edx(0);
    frame.slot.full = edx_value();
    goto check_limit;
next:
    /* Ignore empty actor slots and actors saved for a different board. */
    frame.template_number = in_al(saved_actor_active[esi_value()]);
    if (in_eax(al_value()) == -1)
        goto advance;
    in_edx(0);
    in_eax(restored_current_board);
    in_dl(saved_actor_board[esi_value()]);
    if (edx_value() != eax_value())
        goto advance;
    in_ecx(esi_value() * 12L);
    in_sector_ebx((long)&frame.sector_scratch.low);
    in_edx(*(const long *)((const char *)saved_actor_y + ecx_value()));
    in_eax(*(const long *)((const char *)saved_actor_x + ecx_value()));
    update_restored_actor_sector(eax_value(), edx_value(), (volatile short *)ebx_value());
    if (frame.sector_scratch.low < 0) {
        format_actor_restore_error(restore_actor_error_buffer, restore_actor_sector_error,
                                   esi_value(),
                                   *(const long *)((const char *)saved_actor_x + ecx_value()),
                                   *(const long *)((const char *)saved_actor_y + ecx_value()));
        in_eax(0);
        in_al(actor_kind[esi_value()]);
        finish_invalid_actor_message(eax_value());
        if (eax_value() == 3)
            goto advance;
        report_game_error(restore_actor_error_buffer);
    }

    /* Inactive actors use their saved lotag tile and a zero cstat. */
    in_ecx(frame.slot.low);
    hold_restore_eax(eax_value());
    in_eax(0);
    in_al(actor_kind[ecx_value()]);
    if (eax_value() == 3) {
        /* The signed high byte selects a 120-byte record. */
        in_eax(saved_actor_lotag[ecx_value()]);
        in_eax(eax_value() >> 8);
        in_edx(ax_value());
        in_ebx(edx_value());
        in_ebx(ebx_value() * 16);
        in_ecx(0);
        in_ebx(ebx_value() - edx_value());
        frame.cstat = ecx_value();
        in_di(*(const short *)((unsigned long)inactive_actor_tiles + ebx_value() * 8UL));
    } else {
        /* There are nine tile words per actor. A raw mode above eight
         * may reach the following actor or the adjacent health field.
         * Skip -1 above and preserve all other signed template indices. */
        in_ebx(ecx_value() * 9L);
        in_edi(saved_actor_mode[ecx_value()]);
        in_ebx(ebx_value() * 2);
        template_index = in_edx(frame.template_number);
        load_active_restore_tile(ebx_value(), edi_value());
        in_ebx(edx_value());
        in_ebx(ebx_value() * 8);
        seven_times_index = in_ebx(ebx_value() - edx_value());
        /* A packed template spans 29 bytes. Keep the high half of EAX
         * across the 16-bit load before storing the complete cstat slot. */
        in_ax(TEMPLATE_AT(in_edx(template_index) + in_ebx(seven_times_index) * 4UL).cstat);
        frame.cstat = eax_value();
        in_eax(0);
        in_al(TEMPLATE_AT(in_edx(template_index) + in_ebx(seven_times_index) * 4UL).yrepeat);
        in_edx(di_value());
        in_edx(*(const short *)((unsigned long)restored_tile_height + edx_value() * 2UL));
        /* Multiply the unsigned repeat by the signed tile height. */
        in_eax(eax_value() * edx_value());
        in_edx(frame.sector_scratch.low);
        in_ebx(in_ebx(edx_value()) * 4);
        in_esi(restored_actor_z_offset[ecx_value()]);
        in_edx(edx_value() + ebx_value());
        in_eax(eax_value() * 2);
        in_edx(edx_value() * 8);
        in_ebx(ecx_value());
        in_edx(*(const long *)((unsigned long)restored_sector_floor + (unsigned long)edx_value()));
        in_ebx(ebx_value() * 4);
        in_edx(edx_value() + esi_value());
        in_ebx(ebx_value() - ecx_value());
        in_edx(edx_value() - eax_value());
        saved_actor_z[ebx_value()] = edx_value();
    }

    /* Install the saved pose and the template attributes in the engine's sprite record. */
    template_number = in_edx(frame.template_number);
    template_offset = in_ebx(template_number * 29L);
    in_eax(frame.sector_scratch.low);
    in_edx(TEMPLATE_AT(template_offset).status);
    frame.sprite_result.full = insert_restored_actor_sprite(eax_value(), edx_value());
    in_eax(frame.sprite_result.full);
    sprite_index = (long)ax_value();
    hold_restore_esi(esi_value());
    in_esi(sprite_index * 44);
    frame.sprite_short.word = ax_value();
    row = in_eax(frame.slot.low);
    row = in_ecx(in_ecx(row) * 4 - row);
    in_esi(esi_value() + (long)restored_sprite);
    ((RestoredSprite *)esi_value())->x = in_edx(saved_actor_x[row]);
    ((RestoredSprite *)esi_value())->y = in_edx(saved_actor_y[ecx_value()]);
    ((RestoredSprite *)esi_value())->z = in_edx(saved_actor_z[ecx_value()]);
    in_edx(frame.cstat);
    ((RestoredSprite *)esi_value())->cstat = dx_value();

    ((RestoredSprite *)esi_value())->shade = in_dl(TEMPLATE_AT(ebx_value()).shade);
    ((RestoredSprite *)esi_value())->palette = in_dl(TEMPLATE_AT(ebx_value()).palette);
    ((RestoredSprite *)esi_value())->clip_distance = in_dl(TEMPLATE_AT(ebx_value()).clip_distance);
    ((RestoredSprite *)esi_value())->xrepeat = in_dl(TEMPLATE_AT(ebx_value()).xrepeat);
    ((RestoredSprite *)esi_value())->yrepeat = in_dl(TEMPLATE_AT(ebx_value()).yrepeat);
    ((RestoredSprite *)esi_value())->xoffset = in_dl(TEMPLATE_AT(ebx_value()).xoffset);
    ((RestoredSprite *)esi_value())->yoffset = in_dl(TEMPLATE_AT(ebx_value()).yoffset);
    ((RestoredSprite *)esi_value())->tile = di_value();
    ((RestoredSprite *)esi_value())->angle = in_dx(TEMPLATE_AT(ebx_value()).angle);
    ((RestoredSprite *)esi_value())->xvel = in_dx(TEMPLATE_AT(ebx_value()).xvel);
    ((RestoredSprite *)esi_value())->yvel = in_dx(TEMPLATE_AT(ebx_value()).yvel);
    ((RestoredSprite *)esi_value())->zvel = in_dx(TEMPLATE_AT(ebx_value()).zvel);
    ((RestoredSprite *)esi_value())->owner = in_dx(TEMPLATE_AT(ebx_value()).owner);
    in_edx(eax_value() * 2);
    ((RestoredSprite *)esi_value())->lotag = in_ax(*(const short *)((const char *)saved_actor_lotag + edx_value()));
    in_ax(TEMPLATE_AT(ebx_value()).hitag);
    in_ebx(sprite_index);
    in_ebx(ebx_value() * 4);
    hold_restore_ecx(ecx_value());
    in_ecx(3);
    in_ebx(ebx_value() - sprite_index);
    hold_restore_edi(edi_value());
    in_edi((long)restored_sprite_position);
    in_ebx(ebx_value() * 4);
    ((RestoredSprite *)esi_value())->extra = 0;
    in_edi(edi_value() + ebx_value());
    ((RestoredSprite *)esi_value())->hitag = ax_value();
    copybuf((const void *)esi_value(), (void *)edi_value(), ecx_value());

    /* Clear interpolation state and publish both actor-to-sprite indices. */
    in_cl(frame.sprite_short.bytes[0]);
    in_al(1);
    in_cl(cl_value() & 7U);
    in_ebx(sprite_index);
    in_al(al_value() << cl_value());
    in_ebx(ebx_value() >> 3);
    mask = in_al(~al_value());
    restored_sprite_interpolated[ebx_value()] &= mask;
    in_eax(frame.slot.full);
    restored_sprite_actor[sprite_index] = ax_value();
    in_eax(frame.sprite_result.full);
    *(short *)((char *)restored_actor_sprite + edx_value()) = ax_value();

advance:
    ++frame.slot.full;
check_limit:
    if (in_esi(frame.slot.low) <= 500)
        goto next;
}
