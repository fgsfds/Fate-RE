/* First part of the player update. These four Watcom calls share the
 * game's movement frame. Only the generated bodies enter the image.
 * See docs/EXACT-BUILD.md for the entry registers and continuations. */
#include "plgeom.h"

#pragma pack(push,1)
typedef struct {
    signed char forward, strafe, turn;
    unsigned short buttons;
} MoveInput;
typedef struct { short bits; } PackedKeys;
#pragma pack(pop)

typedef union {
    unsigned long full;
    short word;
    unsigned char byte[4];
} Buttons;

/* The CALL return address takes the place of the first dword in the
 * owner's frame. The entry call also reserves one private spill slot. */
typedef struct {
    long geometry_player, sprite_player;
    unsigned long angle_offset;
    long tile;
    Buttons input;
} EntryFrame;
typedef struct {
    long positioned_x, geometry_player, sprite_player;
    unsigned long angle_offset;
    long tile;
    Buttons input;
} MoveFrame;
typedef struct { long positioned_x, player; } GeometryInput;

typedef char input_size[sizeof(MoveInput) == 5 ? 1 : -1];
typedef char entry_size[sizeof(EntryFrame) == 20 ? 1 : -1];
typedef char frame_size[sizeof(MoveFrame) == 24 ? 1 : -1];

extern volatile unsigned char entry_inputs[16 * sizeof(MoveInput)];
extern volatile short entry_defer_mode_change[16], entry_force_attack_frame[16];
extern long entry_hit_x[16], entry_hit_y[16];
extern volatile signed char horizontal_forward[80], horizontal_strafe[79];
extern volatile short horizontal_run_toggle;
extern volatile short horizontal_angle[16], horizontal_sine[2048];
extern volatile short horizontal_player_sprite[16];
extern volatile unsigned char horizontal_active[16];
extern long horizontal_x[16], horizontal_y[16], horizontal_z[16];
extern short horizontal_sector[16];
extern long horizontal_ceiling_z, horizontal_floor_z, horizontal_ceiling_hit, horizontal_floor_hit;
/* Low byte of cstat, addressed with a sprite byte offset. */
extern unsigned char horizontal_flags[4096 * sizeof(PlayerSprite)];
extern volatile short mouse_delta;
extern volatile long mouse_status[16], mouse_horizon[16], mouse_special_counter;
extern volatile unsigned char mouse_special_flag;

extern long horizontal_clip(long *, long *, long *, short *, long, long, long, long, long, int);
#pragma aux horizontal_clip parm routine [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];
extern void horizontal_move_listed(int, long, long);
#pragma aux horizontal_move_listed parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern long horizontal_push(long *, long *, long *, short *, long, long, long, int);
#pragma aux horizontal_push parm routine [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx esi];
extern void horizontal_get_range(long, long, long, int, long *, long *, long *, long *, long, int);
#pragma aux horizontal_get_range parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

extern void resume_geometry(long);
#pragma aux resume_geometry parm [esi] aborts modify exact [];
extern void finish_player_motion(void);
#pragma aux finish_player_motion aborts modify exact [];

/* The empty register constraints emit no instructions. The input word
 * replaces DX only. Its high half comes from the incoming EDX. */
extern unsigned long input_word(void);
#pragma aux input_word = "" value [edx] modify exact [];
extern long incoming_ebp(void);
#pragma aux incoming_ebp = "" value [ebp] modify exact [];
/* EAX holds the run scale until the second strafe product. */
extern long live_scale(void);
#pragma aux live_scale = "" value [eax] modify exact [];
/* The first horizon path reuses EAX from the status test. The second
 * reads SI again because loading the buttons has replaced EAX. */
extern unsigned long live_position(void);
#pragma aux live_position = "" value [eax] modify exact [];
extern long live_player(void);
#pragma aux live_player = "" value [esi] modify exact [];

extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = "" parm [bh] value [bh] modify exact [];
extern unsigned char in_ch(unsigned char);
#pragma aux in_ch = "" parm [ch] value [ch] modify exact [];
extern signed char in_dl(signed char);
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
extern unsigned char in_dh(unsigned char);
#pragma aux in_dh = "" parm [dh] value [dh] modify exact [];
extern short in_bx(short);
#pragma aux in_bx = "" parm [bx] value [bx] modify exact [];
extern short in_cx(short);
#pragma aux in_cx = "" parm [cx] value [cx] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];
extern signed char in_cl(signed char);
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];

#define WORD_AT(a,n) (*(volatile short *)((volatile unsigned char *)(a) + (n)))
#define SECTOR_PTR(n) ((short *)((unsigned char *)horizontal_sector + (n)))
#define LONG_AT(a,n) (*(long *)((unsigned char *)(a) + (n)))
#define VIEW_AT(a,n) (*(volatile long *)((volatile unsigned char *)(a) + (n)))
#define ADD32(a,b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define MUL32(a,b) ((long)((unsigned long)(a) * (unsigned long)(b)))

/* Save the packed buttons before checking for deferred movement.
 * The forced displacement clears all three sprite velocities and
 * bypasses keyboard movement, resuming at the common geometry step. */
long begin_player_move(long given, volatile EntryFrame frame);
#pragma aux begin_player_move parm caller [eax] [] value [ebp] modify exact [eax ebx ecx edx esi edi];
long begin_player_move(long given, volatile EntryFrame frame)
{
    long raw_player, player, index, hit, slot, sprite;

    raw_player = given;
    player = in_edi((short)given);
    index = in_eax((unsigned long)player);
    index = in_eax(index << 2);
    index = in_eax(index + player);
    in_dx(((volatile PackedKeys *)(entry_inputs + index + 3))->bits);
    slot = player * 2;
    frame.input.full = input_word();
    if ((long)in_edx(WORD_AT(entry_defer_mode_change, slot)) == 1) {
        short zero;
        hit = horizontal_clip(&horizontal_x[player], &horizontal_y[player],
                              &horizontal_z[player], SECTOR_PTR(slot),
                              in_ebx(entry_hit_x[player]), in_edx(entry_hit_y[player]),
                              128, 1024, 1024, 0);
        WORD_AT(entry_force_attack_frame, slot) = (short)hit;
        horizontal_active[player] = 1;
        sprite = in_eax((unsigned long)horizontal_player_sprite[0] * sizeof(PlayerSprite));
        zero = (short)in_edi(0);
        SPRITE_AT(sprite).xvel = zero;
        SPRITE_AT(sprite).yvel = zero;
        SPRITE_AT(sprite).zvel = zero;
        resume_geometry(raw_player);
    }
    return slot;
}

/* EAX starts with the offset of the five-byte input and holds the scale
 * through both axis calculations. ESI carries the signed player word.
 * The two separate reads of the forward byte occur in the original. */
long move_player_axes(unsigned long index, unsigned long raw_player,
                      long first_player, volatile MoveFrame frame);
#pragma aux move_player_axes parm caller [eax] [esi] [edi] [] value [ebp] modify exact [eax ebx ecx edx edi esi];
long move_player_axes(unsigned long index, unsigned long raw_player,
                      long first_player, volatile MoveFrame frame)
{
    long player, strafe, forward, stride, angle, sample, dx, dy, sidestep;
    unsigned long offset, sprite, hit;
    Buttons buttons, angle_bits;
    signed char ahead, side;
    unsigned short hit_word;

    strafe = horizontal_strafe[index];
    forward = (long)in_eax((long)horizontal_forward[index]);
    if ((forward | strafe) != 0) {
        if (horizontal_run_toggle != 0)
            in_eax(8);
        else {
            buttons.word = (short)in_eax(frame.input.full);
            buttons.byte[0] = in_al(0);
            buttons.byte[1] = in_ah(buttons.byte[1] & 1);
            in_eax(4U << ((long)in_eax(buttons.word) > 0));
        }

        player = (long)in_ebx((short)raw_player);
        offset = (unsigned long)player + in_edx((unsigned long)player << 2);
        dx = 0;
        ahead = horizontal_forward[offset];
        dy = 0;
        if (in_dl(ahead) != 0) {
            angle = horizontal_angle[player];
            angle = (long)in_ebx(((unsigned long)angle + 512UL) & 2047UL);
            sample = in_edi(horizontal_sine[angle]);
            forward = horizontal_forward[offset];
            stride = (long)in_ebx(MUL32(forward, live_scale()));
            dx = MUL32(stride, sample);
            angle_bits.word = in_dx(horizontal_angle[player]);
            angle_bits.byte[1] = in_dh(angle_bits.byte[1] & 7);
            angle = (long)in_edx(angle_bits.word);
            sample = in_edi(horizontal_sine[angle]);
            dy = MUL32(sample, stride);
            dx >>= 3;
            dy >>= 3;
        }

        player = (long)in_ebx((short)raw_player);
        offset = in_edx(in_edx((unsigned long)player << 2) + (unsigned long)player);
        side = in_cl(horizontal_strafe[offset]);
        if (side != 0) {
            stride = (long)in_edx(MUL32((long)side, live_scale()));
            offset = in_ebx((unsigned long)player * 2);
            frame.angle_offset = offset;
            angle_bits.word = in_bx(WORD_AT(horizontal_angle, offset));
            angle_bits.byte[1] = in_bh(angle_bits.byte[1] & 7);
            angle = (long)in_ebx(angle_bits.word);
            sample = (long)in_ebx((long)horizontal_sine[angle]);
            sidestep = (long)in_ebx(MUL32(sample, stride));
            angle = (long)in_eax((long)WORD_AT(horizontal_angle, frame.angle_offset));
            angle = (long)in_eax(((unsigned long)angle + 1536UL) & 2047UL);
            sample = (long)in_eax((long)horizontal_sine[angle]);
            stride = (long)in_edx(MUL32(stride, sample));
            sidestep = (long)in_ebx(sidestep >> 2);
            stride = (long)in_edx((long)in_edx(stride) >> 2);
            dx = ADD32(dx, sidestep);
            dy = ADD32(dy, stride);
        }

        player = (short)raw_player;
        hit = in_ebx(horizontal_clip(&horizontal_x[player], &horizontal_y[player],
                                     &horizontal_z[player], &horizontal_sector[player],
                                     dx, dy, 128, 3000, 5000, 0));
        hit_word = (unsigned short)hit;
        /* Both paths use the sprite index mapped to player zero. */
        if (hit_word == 0) {
            short vx = (short)in_eax(dx >> 12);
            sprite = in_eax((unsigned long)horizontal_player_sprite[0] * sizeof(PlayerSprite));
            SPRITE_AT(sprite).xvel = vx;
            SPRITE_AT(sprite).yvel = (short)(dy >> 12);
        } else {
            short zero;
            sprite = in_eax((unsigned long)horizontal_player_sprite[0] * sizeof(PlayerSprite));
            zero = in_cx(0);
            SPRITE_AT(sprite).xvel = zero;
            SPRITE_AT(sprite).yvel = zero;
            SPRITE_AT(sprite).zvel = zero;
        }
        hit = in_eax((unsigned short)hit);
        if (hit >= 0xc000U)
            horizontal_move_listed(hit - 0xc000U, dx, dy);
        horizontal_active[(short)raw_player] = 1;
    } else {
        horizontal_active[first_player] = 0;
        dx = incoming_ebp();
    }
    frame.geometry_player = (short)raw_player;
    return dx;
}

/* Slot is a byte offset into the word arrays. Disable sprite blocking
 * during collision resolution and the height query, then restore it. */
long resolve_player_collision(long player, GeometryInput frame);
#pragma aux resolve_player_collision parm caller [eax] [] value [ebp] modify exact [eax ebx ecx edx edi esi];
long resolve_player_collision(long player, GeometryInput frame)
{
    unsigned long sprite, position;
    long x, y, z, sector;
    unsigned long slot = player * 2;

    sprite = (unsigned long)WORD_AT(horizontal_player_sprite, slot) * sizeof(PlayerSprite);
    position = (unsigned long)frame.player << 2;
    horizontal_flags[sprite] &= 0xfe;
    (void)horizontal_push(&LONG_AT(horizontal_x, position), &LONG_AT(horizontal_y, position),
                          &LONG_AT(horizontal_z, position), SECTOR_PTR(slot),
                          128, 1024, 1024, 0);
    sector = WORD_AT(horizontal_sector, slot);
    z = LONG_AT(horizontal_z, position);
    y = LONG_AT(horizontal_y, position);
    x = LONG_AT(horizontal_x, position);
    horizontal_get_range(x, y, z, (int)sector, &horizontal_ceiling_z, &horizontal_floor_z,
                         &horizontal_ceiling_hit, &horizontal_floor_hit, 127, 0);
    sprite = (unsigned long)WORD_AT(horizontal_player_sprite, slot) * sizeof(PlayerSprite);
    horizontal_flags[sprite] |= 1;
    in_edx(frame.player);
    return slot;
}

/* The keyboard phase precedes this call. The mouse turn uses a signed
 * right shift, and the two horizon adjustments run in sequence. */
long apply_player_look(long raw_player, volatile MoveFrame frame);
#pragma aux apply_player_look parm caller [esi] [] value [ebp] modify exact [eax ebx ecx edx esi edi];
long apply_player_look(long raw_player, volatile MoveFrame frame)
{
    long player, angle, mouse, quarter, horizon;
    unsigned long position;
    unsigned char angle_high;
    Buttons buttons;
    long lowered = incoming_ebp();

    mouse = mouse_delta;
    quarter = mouse;
    quarter = (long)in_ecx(quarter >> 2);
    mouse = (long)in_edx(in_edx(mouse) - quarter);
    player = (short)raw_player;
    mouse = (long)in_ecx(mouse);
    angle = (long)in_edx(horizontal_angle[player]);
    angle = (long)in_edx(angle + mouse);
    horizontal_angle[player] = (short)angle;
    angle_high = in_ch(((volatile unsigned char *)&horizontal_angle[player])[1]);
    position = in_ebx(player);
    angle_high = in_ch(angle_high & 7);
    position = in_eax(position << 2);
    ((volatile unsigned char *)&horizontal_angle[player])[1] = angle_high;

    if (VIEW_AT(mouse_status, position) < 0) {
        long zero = in_esi(0);
        unsigned char flag = in_al(1);
        mouse_special_counter = zero;
        mouse_special_flag = flag;
        finish_player_motion();
    }

    buttons.word = in_dx((short)frame.input.full);
    buttons.byte[1] = in_dh(0);
    buttons.byte[0] = (unsigned char)in_dl(buttons.byte[0] & 8);
    if ((long)in_edx(buttons.word) > 0) {
        horizon = in_edi(VIEW_AT(mouse_horizon, live_position()));
        if (horizon > 0) {
            lowered = horizon - 4;
            VIEW_AT(mouse_horizon, live_position()) = lowered;
        }
    }

    buttons.word = (short)in_eax(frame.input.full);
    buttons.byte[1] = in_ah(0);
    buttons.byte[0] = in_al(buttons.byte[0] & 4);
    if ((long)in_eax(buttons.word) > 0) {
        player = (short)live_player();
        position = in_eax((unsigned long)player << 2);
        horizon = (long)in_edx(VIEW_AT(mouse_horizon, position));
        if (horizon < 200)
            VIEW_AT(mouse_horizon, position) = (long)in_ebx(horizon + 4);
    }
    return lowered;
}
