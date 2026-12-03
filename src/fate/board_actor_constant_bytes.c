/* Remaining constant startup bytes, with the signed slot carried in AX. */
enum { ACTOR_SLOTS = 501 };
extern unsigned char actor_board[ACTOR_SLOTS];
extern unsigned char actor_mode[ACTOR_SLOTS];
extern unsigned char actor_profile[ACTOR_SLOTS];
extern unsigned char actor_projectile_type[ACTOR_SLOTS];
extern unsigned char actor_sequence_initial[ACTOR_SLOTS];
extern short actor_const_slot_in_ax(short);
#pragma aux actor_const_slot_in_ax = "" parm [ax] value [ax] modify exact [];
extern long actor_const_index_in_edx(long);
#pragma aux actor_const_index_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long actor_const_carrier_in_eax(unsigned long);
#pragma aux actor_const_carrier_in_eax = "" parm [eax] value [eax] modify exact [];
void board_actor_constant_bytes(unsigned long slot_carrier);
#pragma aux board_actor_constant_bytes parm [eax] modify exact [eax edx];

void board_actor_constant_bytes(unsigned long slot_carrier)
{
    short slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(105UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 5;

    slot_carrier = actor_const_carrier_in_eax(105UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(105UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 2;

    slot_carrier = actor_const_carrier_in_eax(105UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_profile)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(107UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 5;

    slot_carrier = actor_const_carrier_in_eax(107UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(107UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 2;

    slot_carrier = actor_const_carrier_in_eax(107UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_profile)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(108UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(109UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 5;

    slot_carrier = actor_const_carrier_in_eax(109UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(109UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 2;

    slot_carrier = actor_const_carrier_in_eax(109UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_profile)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(111UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 5;

    slot_carrier = actor_const_carrier_in_eax(111UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(111UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 2;

    slot_carrier = actor_const_carrier_in_eax(111UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_profile)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(111UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_mode)[actor_const_index_in_edx((long)slot)] = 3;

    slot_carrier = actor_const_carrier_in_eax(112UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 16;

    slot_carrier = actor_const_carrier_in_eax(113UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 8;

    slot_carrier = actor_const_carrier_in_eax(113UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(114UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 8;

    slot_carrier = actor_const_carrier_in_eax(114UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(115UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 8;

    slot_carrier = actor_const_carrier_in_eax(115UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(117UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 8;

    slot_carrier = actor_const_carrier_in_eax(117UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(117UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_profile)[actor_const_index_in_edx((long)slot)] = 2;

    slot_carrier = actor_const_carrier_in_eax(117UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_mode)[actor_const_index_in_edx((long)slot)] = 3;

    slot_carrier = actor_const_carrier_in_eax(118UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_sequence_initial)[actor_const_index_in_edx((long)slot)] = 8;

    slot_carrier = actor_const_carrier_in_eax(119UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 1;

    slot_carrier = actor_const_carrier_in_eax(127UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_const_carrier_in_eax(147UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_const_carrier_in_eax(149UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_const_carrier_in_eax(158UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_const_carrier_in_eax(164UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_const_carrier_in_eax(166UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_const_carrier_in_eax(178UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_const_carrier_in_eax(180UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_const_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_const_carrier_in_eax(191UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_const_slot_in_ax(slot);
    ((volatile unsigned char *)actor_projectile_type)[actor_const_index_in_edx((long)slot)] = 1;
}
