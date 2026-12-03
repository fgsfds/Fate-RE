/* Primitive word-array stores in the order executed during actor startup.
 * Every identity consumes and returns the supplied value in its named register.
 * The original BL/BH instructions between index and store stay at their sites. */
enum { ACTOR_SLOTS = 501 };
extern short actor_health[ACTOR_SLOTS];
extern short saved_actor_lotag[ACTOR_SLOTS];

extern unsigned long carrier_in_eax(unsigned long);
#pragma aux carrier_in_eax = "" parm [eax] value [eax] modify exact [];
extern short slot_in_ax(short);
#pragma aux slot_in_ax = "" parm [ax] value [ax] modify exact [];
extern long slot_in_edx(long);
#pragma aux slot_in_edx = "" parm [edx] value [edx] modify exact [];
extern short word_in_cx(short);
#pragma aux word_in_cx = "" parm [cx] value [cx] modify exact [];
extern short word_in_si(short);
#pragma aux word_in_si = "" parm [si] value [si] modify exact [];
extern short word_in_di(short);
#pragma aux word_in_di = "" parm [di] value [di] modify exact [];

void board_actor_word_sequence(void);
#pragma aux board_actor_word_sequence modify exact [eax edx];

void board_actor_word_sequence(void)
{
    unsigned long slot_carrier;
    short slot;

    /* 0x20cda */
    slot_carrier = carrier_in_eax(104UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x20cf7 */
    slot_carrier = carrier_in_eax(104UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x1700);

    /* 0x20e2b */
    slot_carrier = carrier_in_eax(105UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x20e42 */
    slot_carrier = carrier_in_eax(105UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x0500;

    /* 0x20f7a */
    slot_carrier = carrier_in_eax(106UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x20f95 */
    slot_carrier = carrier_in_eax(106UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x1700);

    /* 0x210ca */
    slot_carrier = carrier_in_eax(107UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x210e1 */
    slot_carrier = carrier_in_eax(107UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x0500;

    /* 0x21211 */
    slot_carrier = carrier_in_eax(108UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x2122e */
    slot_carrier = carrier_in_eax(108UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x0500);

    /* 0x21363 */
    slot_carrier = carrier_in_eax(109UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x2137a */
    slot_carrier = carrier_in_eax(109UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x1700;

    /* 0x214b5 */
    slot_carrier = carrier_in_eax(110UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x0fa0);

    /* 0x214d0 */
    slot_carrier = carrier_in_eax(110UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x1a65);

    /* 0x2160d */
    slot_carrier = carrier_in_eax(111UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x21624 */
    slot_carrier = carrier_in_eax(111UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x1265;

    /* 0x21758 */
    slot_carrier = carrier_in_eax(112UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x0fa0;

    /* 0x21775 */
    slot_carrier = carrier_in_eax(112UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_si(0x1a65);

    /* 0x218b2 */
    slot_carrier = carrier_in_eax(113UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x218c9 */
    slot_carrier = carrier_in_eax(113UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x4665;

    /* 0x219f5 */
    slot_carrier = carrier_in_eax(114UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x21a0c */
    slot_carrier = carrier_in_eax(114UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x0865;

    /* 0x21b37 */
    slot_carrier = carrier_in_eax(115UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x21b4e */
    slot_carrier = carrier_in_eax(115UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x4665;

    /* 0x21c81 */
    slot_carrier = carrier_in_eax(116UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x21c9c */
    slot_carrier = carrier_in_eax(116UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x4665);

    /* 0x21dd0 */
    slot_carrier = carrier_in_eax(117UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x21de7 */
    slot_carrier = carrier_in_eax(117UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = 0x4665;

    /* 0x21f12 */
    slot_carrier = carrier_in_eax(118UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x21f2f */
    slot_carrier = carrier_in_eax(118UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x0765);

    /* 0x2219f */
    slot_carrier = carrier_in_eax(120UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x221ba */
    slot_carrier = carrier_in_eax(120UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x4665);

    /* 0x22448 */
    slot_carrier = carrier_in_eax(122UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x4665);

    /* 0x226d3 */
    slot_carrier = carrier_in_eax(124UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x226ee */
    slot_carrier = carrier_in_eax(124UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x4665);

    /* 0x22c23 */
    slot_carrier = carrier_in_eax(128UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x22c3e */
    slot_carrier = carrier_in_eax(128UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x2e65);

    /* 0x22ef5 */
    slot_carrier = carrier_in_eax(130UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x22f10 */
    slot_carrier = carrier_in_eax(130UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x2e65);

    /* 0x231c8 */
    slot_carrier = carrier_in_eax(146UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x231e3 */
    slot_carrier = carrier_in_eax(146UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x0565);

    /* 0x2348a */
    slot_carrier = carrier_in_eax(148UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x3665);

    /* 0x23716 */
    slot_carrier = carrier_in_eax(150UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x23731 */
    slot_carrier = carrier_in_eax(150UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x4665);

    /* 0x23c6b */
    slot_carrier = carrier_in_eax(154UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x23c86 */
    slot_carrier = carrier_in_eax(154UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x2e65);

    /* 0x23f3d */
    slot_carrier = carrier_in_eax(157UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x23f58 */
    slot_carrier = carrier_in_eax(157UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x0565);

    /* 0x241ec */
    slot_carrier = carrier_in_eax(159UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x1865);

    /* 0x24cc1 */
    slot_carrier = carrier_in_eax(209UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_cx(0x0565);

    /* 0x2520d */
    slot_carrier = carrier_in_eax(177UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x25228 */
    slot_carrier = carrier_in_eax(177UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x0565);

    /* 0x254e5 */
    slot_carrier = carrier_in_eax(179UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x25500 */
    slot_carrier = carrier_in_eax(179UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x0565);

    /* 0x25a5f */
    slot_carrier = carrier_in_eax(183UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x25a7a */
    slot_carrier = carrier_in_eax(183UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x1a65);

    /* 0x25bbb */
    slot_carrier = carrier_in_eax(184UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = 0x03e8;

    /* 0x25d1c */
    slot_carrier = carrier_in_eax(185UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_si(0x03e8);

    /* 0x25d37 */
    slot_carrier = carrier_in_eax(185UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_di(0x2e65);

    /* 0x2627d */
    slot_carrier = carrier_in_eax(189UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)actor_health)[slot_in_edx((long)slot)] = word_in_cx(0x03e8);

    /* 0x26298 */
    slot_carrier = carrier_in_eax(189UL);
    slot = slot_in_ax((short)(unsigned short)slot_carrier);
    ((volatile short *)saved_actor_lotag)[slot_in_edx((long)slot)] = word_in_si(0x3665);
}
