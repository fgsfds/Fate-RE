/* Compile each actor independently: Watcom otherwise coalesces store tails.
 * Each empty identity returns its argument in the declared register. */
enum { ACTOR_SLOTS = 501 };
extern short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
extern unsigned long carrier_in_eax(unsigned long);
#pragma aux carrier_in_eax = "" parm [eax] value [eax] modify exact [];
extern short slot_in_ax(short);
#pragma aux slot_in_ax = "" parm [ax] value [ax] modify exact [];
extern long slot_in_edx(long);
#pragma aux slot_in_edx = "" parm [edx] value [edx] modify exact [];

#define INITIALIZE_WORD(suffix, actor_slot, field, value) \
    void board_actor_word_immediate##suffix(void) \
    { \
        unsigned long slot_carrier = carrier_in_eax((unsigned long)(actor_slot)); \
        short slot = slot_in_ax((short)(unsigned short)slot_carrier); \
        ((volatile short *)(field))[slot_in_edx((long)slot)] = (value); \
    }
#define DEFINE_WORD(suffix, actor_slot, field, value) \
    INITIALIZE_WORD(suffix, actor_slot, field, value)
/* S/N/F/V are suffix, slot, field and value; short names fit DOS command tails. */
DEFINE_WORD(S, N, F, V)
