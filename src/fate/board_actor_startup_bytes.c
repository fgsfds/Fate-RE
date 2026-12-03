/* Watcom binds the full carrier at entry and consumes its signed low word. */
enum { ACTOR_SLOTS = 501 };
extern signed char actor_enabled[ACTOR_SLOTS];
extern unsigned char actor_board[ACTOR_SLOTS];

extern short actor_slot_in_ax(short);
#pragma aux actor_slot_in_ax = "" parm [ax] value [ax] modify exact [];
extern long actor_scalar_index_in_edx(long);
#pragma aux actor_scalar_index_in_edx = "" parm [edx] value [edx] modify exact [];

void actor_131_startup_bytes(unsigned long slot_carrier);
#pragma aux actor_131_startup_bytes parm [eax] modify exact [edx];

void actor_131_startup_bytes(unsigned long slot_carrier)
{
    short slot = (short)(unsigned short)slot_carrier;

    slot = actor_slot_in_ax(slot);
    ((volatile signed char *)actor_enabled)[actor_scalar_index_in_edx((long)slot)] = 5;
    slot = actor_slot_in_ax(slot);
    ((volatile unsigned char *)actor_board)[actor_scalar_index_in_edx((long)slot)] = 6;
}
