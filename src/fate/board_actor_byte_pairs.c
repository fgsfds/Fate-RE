/* Two typed startup bytes per actor; AX carries the signed slot. */
enum { ACTOR_SLOTS = 501 };
extern signed char actor_enabled[ACTOR_SLOTS];
extern unsigned char actor_board[ACTOR_SLOTS];
extern short actor_pair_slot_in_ax(short);
#pragma aux actor_pair_slot_in_ax = "" parm [ax] value [ax] modify exact [];
extern long actor_pair_index_in_edx(long);
#pragma aux actor_pair_index_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long actor_pair_carrier_in_eax(unsigned long);
#pragma aux actor_pair_carrier_in_eax = "" parm [eax] value [eax] modify exact [];
void board_actor_byte_pairs(unsigned long slot_carrier);
#pragma aux board_actor_byte_pairs parm [eax] modify exact [eax edx];

void board_actor_byte_pairs(unsigned long slot_carrier)
{
    short slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(115UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(117UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(119UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(121UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(123UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(125UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(129UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 5;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 6;

    slot_carrier = actor_pair_carrier_in_eax(151UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_pair_carrier_in_eax(153UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_pair_carrier_in_eax(155UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 5;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_pair_carrier_in_eax(160UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 5;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_pair_carrier_in_eax(162UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 5;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 7;

    slot_carrier = actor_pair_carrier_in_eax(210UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 2;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 10;

    slot_carrier = actor_pair_carrier_in_eax(212UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 5;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 10;

    slot_carrier = actor_pair_carrier_in_eax(182UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 2;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_pair_carrier_in_eax(184UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 2;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_pair_carrier_in_eax(186UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 5;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_pair_carrier_in_eax(188UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_pair_carrier_in_eax(190UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 24;

    slot_carrier = actor_pair_carrier_in_eax(192UL);
    slot = (short)(unsigned short)slot_carrier;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_pair_index_in_edx((long)slot)] = 4;
    slot = actor_pair_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_pair_index_in_edx((long)slot)] = 24;
}
