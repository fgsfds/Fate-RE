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
    unsigned char sector_scratch[4];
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
extern short restore_template_cstat[], restore_template_angle[], restore_template_status[], restore_template_hitag[];
extern short restore_template_xvel[], restore_template_yvel[], restore_template_zvel[], restore_template_owner[];
extern unsigned char restore_template_shade[], restore_template_palette[], restore_template_clip_distance[];
extern unsigned char restore_template_xrepeat[], restore_template_yrepeat[], restore_template_xoffset[], restore_template_yoffset[];

/* The original sector slot has incoming stack bytes, not an initialized C
 * short. Pass its machine address opaquely and keep local reads in ASM. */
extern void update_restored_actor_sector(long, long, long);
#pragma aux update_restored_actor_sector "updatesector_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int insert_restored_actor_sprite(int, int);
#pragma aux insert_restored_actor_sprite "insertsprite_" parm [eax] [edx] modify exact [eax edx];
extern void report_game_error(const char *);
#pragma aux report_game_error parm [eax] modify exact [eax];
extern int format_actor_restore_error(void);
#pragma aux format_actor_restore_error "sprintf_" modify exact [eax];

extern void read_inactive_restore_lotag(void);
#pragma aux read_inactive_restore_lotag = \
    "movsx eax,word ptr [ecx*2+saved_actor_lotag]" "sar eax,8" "movsx edx,ax" \
    "mov ebx,edx" "shl ebx,4" "xor ecx,ecx" "sub ebx,edx" \
    modify exact [eax ebx ecx edx];
extern void read_inactive_restore_tile(long);
#pragma aux read_inactive_restore_tile = \
    "mov di,[ebx*8+inactive_actor_tiles]" parm [ebx] modify exact [edi];
/* The unchecked template addresses retain their original machine loads.
 * The cstat load changes only AX, preserving the prior high half. */
extern long read_active_restore_cstat(long, long, long);
#pragma aux read_active_restore_cstat = \
    "mov ax,[edx+ebx*4+restore_template_cstat]" \
    parm [eax] [edx] [ebx] value [eax] modify exact [eax];
extern void read_active_restore_yrepeat(long, long);
#pragma aux read_active_restore_yrepeat = \
    "xor eax,eax" "mov al,[edx+ebx*4+restore_template_yrepeat]" \
    parm [edx] [ebx] modify exact [eax];
extern void copy_restore_sprite_position(void);
#pragma aux copy_restore_sprite_position = "rep movsd" modify exact [ecx esi edi];
extern unsigned char shift_restore_interpolation_bit(unsigned char, unsigned char);
#pragma aux shift_restore_interpolation_bit = \
    "shl al,cl" parm [al] [cl] value [al] modify exact [eax];

/* The diagnostic adapter temporarily pushes five arguments. Its paired cleanup
 * restores ESP before any automatic-frame access; preserve the original order. */
extern void prepare_invalid_actor_message(void);
#pragma aux prepare_invalid_actor_message = \
    "mov edx,[ecx+saved_actor_y]" "push edx" "mov ebx,[ecx+saved_actor_x]" "push ebx" "push esi" \
    "push offset restore_actor_sector_error" "push offset restore_actor_error_buffer" \
    modify exact [ebx edx];
extern void finish_invalid_actor_message(long);
#pragma aux finish_invalid_actor_message = "add esp,14h" parm [eax] modify exact [];

extern void skip_valid_actor_sector_diagnostic(void);
#pragma aux skip_valid_actor_sector_diagnostic = \
    "cmp word ptr [esp+4],0" "db 7dh, 3ch" /* marker-rel8 +2,+3 */ modify exact [];
extern void read_active_sector(void);
#pragma aux read_active_sector = "movsx edx,word ptr [esp+4]" modify exact [edx];
extern int current_sector_in_eax(void);
#pragma aux current_sector_in_eax = "movsx eax,word ptr [esp+4]" value [eax] modify exact [eax];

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

/* The selected tile and sector still use the original unchecked loads. */
extern void read_active_tile_height(void);
#pragma aux read_active_tile_height = "movsx edx,di" "movsx edx,word ptr [edx*2+restored_tile_height]" modify exact [edx];
extern void read_active_sector_floor(void);
#pragma aux read_active_sector_floor = "mov edx,[edx+restored_sector_floor]" modify exact [edx];

void restore_board_actor_sprites(void);
#pragma aux restore_board_actor_sprites modify exact [eax];

void restore_board_actor_sprites(void)
{
    volatile RestoreFrame frame;
    long row, template_number, template_offset, sprite_index;
    unsigned char mask;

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
    in_ecx((in_ecx(esi_value()) * 4 - esi_value()) * 4);
    in_sector_ebx((long)&frame.sector_scratch);
    in_edx(*(const long *)((const char *)saved_actor_y + ecx_value()));
    in_eax(*(const long *)((const char *)saved_actor_x + ecx_value()));
    update_restored_actor_sector(eax_value(), edx_value(), ebx_value());
    skip_valid_actor_sector_diagnostic();
    prepare_invalid_actor_message();
    format_actor_restore_error();
    in_eax(0);
    in_al(actor_kind[esi_value()]);
    finish_invalid_actor_message(eax_value());
    if (eax_value() == 3)
        goto advance;
    report_game_error(restore_actor_error_buffer);
    /* Inactive actors use their saved lotag tile and a zero cstat. */
    in_ecx(frame.slot.low);
    hold_restore_eax(eax_value());
    in_eax(0);
    in_al(actor_kind[ecx_value()]);
    if (eax_value() == 3) {
        read_inactive_restore_lotag();
        frame.cstat = ecx_value();
        read_inactive_restore_tile(ebx_value());
    } else {
        /* The loop bounds the row to 0..500; mode is an unsigned byte.
           Template arithmetic fits even for every raw signed template byte
           (-1 was skipped above). The combined tile/health view covers every raw mode; template
           loads still use their original unchecked machine helper.
           The template byte is the signed low byte of the final frame slot. */
        in_ebx(in_ebx(ecx_value()) * 8 + ecx_value());
        in_edi(saved_actor_mode[ecx_value()]);
        in_ebx(ebx_value() * 2);
        in_edx(frame.template_number);
        load_active_restore_tile(ebx_value(), edi_value());
        in_ebx(edx_value());
        in_ebx(ebx_value() * 8);
        in_ebx(ebx_value() - edx_value());
        frame.cstat = read_active_restore_cstat(eax_value(), edx_value(), ebx_value());
        read_active_restore_yrepeat(edx_value(), ebx_value());
        read_active_tile_height();
        /* Multiply the unsigned repeat by the signed tile height. */
        in_eax(eax_value() * edx_value());
        read_active_sector();
        in_ebx(in_ebx(edx_value()) * 4);
        in_esi(restored_actor_z_offset[ecx_value()]);
        in_edx(edx_value() + ebx_value());
        in_eax(eax_value() * 2);
        in_edx(edx_value() * 8);
        in_ebx(ecx_value());
        read_active_sector_floor();
        in_ebx(ebx_value() * 4);
        in_edx(edx_value() + esi_value());
        in_ebx(ebx_value() - ecx_value());
        in_edx(edx_value() - eax_value());
        saved_actor_z[ebx_value()] = edx_value();
    }

    /* Install the saved pose and the template attributes in the engine's sprite record. */
    template_number = in_edx(frame.template_number);
    template_offset = in_ebx(template_number * 29L);
    current_sector_in_eax();
    in_edx(*(const short *)((const char *)restore_template_status + template_offset));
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

    ((RestoredSprite *)esi_value())->shade = in_dl(restore_template_shade[ebx_value()]);
    ((RestoredSprite *)esi_value())->palette = in_dl(restore_template_palette[ebx_value()]);
    ((RestoredSprite *)esi_value())->clip_distance = in_dl(restore_template_clip_distance[ebx_value()]);
    ((RestoredSprite *)esi_value())->xrepeat = in_dl(restore_template_xrepeat[ebx_value()]);
    ((RestoredSprite *)esi_value())->yrepeat = in_dl(restore_template_yrepeat[ebx_value()]);
    ((RestoredSprite *)esi_value())->xoffset = in_dl(restore_template_xoffset[ebx_value()]);
    ((RestoredSprite *)esi_value())->yoffset = in_dl(restore_template_yoffset[ebx_value()]);
    ((RestoredSprite *)esi_value())->tile = di_value();
    ((RestoredSprite *)esi_value())->angle = in_dx(*(const short *)((const char *)restore_template_angle + ebx_value()));
    ((RestoredSprite *)esi_value())->xvel = in_dx(*(const short *)((const char *)restore_template_xvel + ebx_value()));
    ((RestoredSprite *)esi_value())->yvel = in_dx(*(const short *)((const char *)restore_template_yvel + ebx_value()));
    ((RestoredSprite *)esi_value())->zvel = in_dx(*(const short *)((const char *)restore_template_zvel + ebx_value()));
    ((RestoredSprite *)esi_value())->owner = in_dx(*(const short *)((const char *)restore_template_owner + ebx_value()));
    in_edx(eax_value() * 2);
    ((RestoredSprite *)esi_value())->lotag = in_ax(*(const short *)((const char *)saved_actor_lotag + edx_value()));
    in_ax(*(const short *)((const char *)restore_template_hitag + ebx_value()));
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
    copy_restore_sprite_position();

    /* Clear interpolation state and publish both actor-to-sprite indices. */
    in_cl(frame.sprite_short.bytes[0]);
    in_al(1);
    in_cl(cl_value() & 7U);
    in_ebx(sprite_index);
    shift_restore_interpolation_bit(al_value(), cl_value());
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
