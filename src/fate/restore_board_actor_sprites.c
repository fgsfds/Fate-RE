#include "boardids.h"
#include "bgeom.h"
#include "bsprite.h"
#include "acttempl.h"

/* Rebuild sprites from saved actors and sprite templates. The six stack
 * slots retain short and byte views of the original four-byte values. */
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

extern short tilesizy[], inactive_actor_tiles[];
/* GAMEDATA holds nine tile words per actor followed by one health word
 * per actor. Raw byte modes can index into the following health array. */
extern short restored_actor_tile_health_words[ACTOR_SLOTS * 10];
extern long sprite_old_positions[];
extern unsigned char show2dsprite[];
extern char error_buffer[];
extern const char restore_actor_sector_error[];

#define ACTOR_SPRITE (*(spritetype *)esi_value())
#define SAVED_AT(offset) (*(SavedActorPosition *)((char *)startup_saved_actor_positions + (offset)))
/* The template index is a signed byte in the original flat address space. */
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
    frame.template_number = in_al(actor_enabled[esi_value()]);
    if (in_eax(al_value()) == -1)
        goto advance;
    in_edx(0);
    in_eax(current_level);
    in_dl(actor_board[esi_value()]);
    if (edx_value() != eax_value())
        goto advance;
    in_ecx(esi_value() * (long)sizeof(SavedActorPosition));
    in_sector_ebx((long)&frame.sector_scratch.low);
    in_edx(SAVED_AT(ecx_value()).y);
    in_eax(SAVED_AT(ecx_value()).x);
    update_restored_actor_sector(eax_value(), edx_value(), (volatile short *)ebx_value());
    if (frame.sector_scratch.low < 0) {
        format_actor_restore_error(error_buffer, restore_actor_sector_error,
                                   esi_value(),
                                   SAVED_AT(ecx_value()).x,
                                   SAVED_AT(ecx_value()).y);
        in_eax(0);
        in_al(actor_kind[esi_value()]);
        finish_invalid_actor_message(eax_value());
        if (eax_value() == 3)
            goto advance;
        report_game_error(error_buffer);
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
        in_edi(actor_mode[ecx_value()]);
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
        in_edx(*(const short *)((unsigned long)tilesizy + edx_value() * 2UL));
        /* Multiply the unsigned repeat by the signed tile height. */
        in_eax(eax_value() * edx_value());
        in_edx(frame.sector_scratch.low);
        in_ebx(in_ebx(edx_value()) * 4);
        in_esi(actor_z_offset[ecx_value()]);
        in_edx(edx_value() + ebx_value());
        in_eax(eax_value() * 2);
        in_edx(edx_value() * 8);
        in_ebx(ecx_value());
        in_edx(((const sectortype *)((const char *)sector + edx_value()))->floorz);
        in_ebx(ebx_value() * 4);
        in_edx(edx_value() + esi_value());
        in_ebx(ebx_value() - ecx_value());
        in_edx(edx_value() - eax_value());
        SAVED_AT(ebx_value() * 4).z = edx_value();
    }

    /* Install the saved pose and the template attributes in the engine's sprite record. */
    template_number = in_edx(frame.template_number);
    template_offset = in_ebx(template_number * (long)sizeof(ActorTemplate));
    in_eax(frame.sector_scratch.low);
    in_edx(TEMPLATE_AT(template_offset).status);
    frame.sprite_result.full = insert_restored_actor_sprite(eax_value(), edx_value());
    in_eax(frame.sprite_result.full);
    sprite_index = (long)ax_value();
    hold_restore_esi(esi_value());
    in_esi(sprite_index * (long)sizeof(spritetype));
    frame.sprite_short.word = ax_value();
    row = in_eax(frame.slot.low);
    row = in_ecx(in_ecx(row) * 4 - row);
    in_esi(esi_value() + (long)sprite);
    ACTOR_SPRITE.x = in_edx(SAVED_AT(row * 4).x);
    ACTOR_SPRITE.y = in_edx(SAVED_AT(ecx_value() * 4).y);
    ACTOR_SPRITE.z = in_edx(SAVED_AT(ecx_value() * 4).z);
    in_edx(frame.cstat);
    ACTOR_SPRITE.cstat = dx_value();

    ACTOR_SPRITE.shade = in_dl(TEMPLATE_AT(ebx_value()).shade);
    ACTOR_SPRITE.pal = in_dl(TEMPLATE_AT(ebx_value()).palette);
    ACTOR_SPRITE.clipdist = in_dl(TEMPLATE_AT(ebx_value()).clip_distance);
    ACTOR_SPRITE.xrepeat = in_dl(TEMPLATE_AT(ebx_value()).xrepeat);
    ACTOR_SPRITE.yrepeat = in_dl(TEMPLATE_AT(ebx_value()).yrepeat);
    ACTOR_SPRITE.xoffset = in_dl(TEMPLATE_AT(ebx_value()).xoffset);
    ACTOR_SPRITE.yoffset = in_dl(TEMPLATE_AT(ebx_value()).yoffset);
    ACTOR_SPRITE.picnum = di_value();
    ACTOR_SPRITE.ang = in_dx(TEMPLATE_AT(ebx_value()).angle);
    ACTOR_SPRITE.xvel = in_dx(TEMPLATE_AT(ebx_value()).xvel);
    ACTOR_SPRITE.yvel = in_dx(TEMPLATE_AT(ebx_value()).yvel);
    ACTOR_SPRITE.zvel = in_dx(TEMPLATE_AT(ebx_value()).zvel);
    ACTOR_SPRITE.owner = in_dx(TEMPLATE_AT(ebx_value()).owner);
    in_edx(eax_value() * 2);
    ACTOR_SPRITE.lotag = in_ax(*(const short *)((const char *)saved_actor_lotag + edx_value()));
    in_ax(TEMPLATE_AT(ebx_value()).hitag);
    in_ebx(sprite_index);
    in_ebx(ebx_value() * 4);
    hold_restore_ecx(ecx_value());
    in_ecx(3);
    in_ebx(ebx_value() - sprite_index);
    hold_restore_edi(edi_value());
    in_edi((long)sprite_old_positions);
    in_ebx(ebx_value() * 4);
    ACTOR_SPRITE.extra = 0;
    in_edi(edi_value() + ebx_value());
    ACTOR_SPRITE.hitag = ax_value();
    copybuf((const void *)esi_value(), (void *)edi_value(), ecx_value());

    /* Clear interpolation state and publish both actor-to-sprite indices. */
    in_cl(frame.sprite_short.bytes[0]);
    in_al(1);
    in_cl(cl_value() & 7U);
    in_ebx(sprite_index);
    in_al(al_value() << cl_value());
    in_ebx(ebx_value() >> 3);
    mask = in_al(~al_value());
    show2dsprite[ebx_value()] &= mask;
    in_eax(frame.slot.full);
    sprite_actor_index[sprite_index] = ax_value();
    in_eax(frame.sprite_result.full);
    *(short *)((char *)actor_sprite_index + edx_value()) = ax_value();

advance:
    ++frame.slot.full;
check_limit:
    if (in_esi(frame.slot.low) <= ACTOR_SLOTS - 1)
        goto next;
}

#ifdef FATE_DOS_SHORT_NAMES
#include "gamerr.c"
#else
#include "game_error.c"
#endif
