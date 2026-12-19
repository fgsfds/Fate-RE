/* Apply access and translation flags to the opened descriptor.
   The active open frame holds the access mode at ESP and flags at ESP+40. */
union mode_word { unsigned value; unsigned char bytes[4]; };
void apply_open_access_frame(unsigned access, volatile union mode_word mode,
    unsigned p1, unsigned p2, unsigned p3, unsigned p4, unsigned p5,
    unsigned p6, unsigned p7, unsigned p8, unsigned p9, volatile union mode_word flags);
extern void set_dx(unsigned);
#pragma aux set_dx = parm [edx] modify exact [];
#pragma aux apply_open_access_frame parm caller [edx] [] modify exact [edx] aborts;
void apply_open_access_frame(unsigned access, volatile union mode_word mode,
    unsigned p1, unsigned p2, unsigned p3, unsigned p4, unsigned p5,
    unsigned p6, unsigned p7, unsigned p8, unsigned p9, volatile union mode_word flags)
{
    mode.bytes[0] &= 0x7f;
    if (mode.value == 2) access |= 3;
    if (mode.value == 0) access |= 1;
    if (mode.value == 1) access |= 2;
    if (flags.bytes[0] & 0x10) access |= 0x80;
    set_dx(access);
}

extern void set_ax(unsigned), set_bl(unsigned char), set_al(unsigned char);
#pragma aux set_ax = parm [eax] modify exact [eax];
#pragma aux set_bl = parm [bl] modify exact [ebx];
#pragma aux set_al = parm [al] modify exact [];
extern unsigned char al(void);
#pragma aux al = value [al] modify exact [];
void prepare_open_translation(unsigned access, volatile union mode_word mode,
    unsigned p1, unsigned p2, unsigned p3, unsigned p4, unsigned p5,
    unsigned p6, unsigned p7, unsigned p8, unsigned p9, volatile union mode_word flags);
#pragma aux prepare_open_translation parm caller [edx] [] modify exact [eax ebx] aborts;
void prepare_open_translation(unsigned access, volatile union mode_word mode,
    unsigned p1, unsigned p2, unsigned p3, unsigned p4, unsigned p5,
    unsigned p6, unsigned p7, unsigned p8, unsigned p9, volatile union mode_word flags)
{
    set_ax(access);
    set_bl(flags.bytes[1]);
    set_al(al() | 0x40);
}

/* Save the signed DOS open result before testing for failure.
   The caller handles cleanup on the negative path. */
extern int current_open_result(void);
#pragma aux current_open_result = "" value [eax] modify exact [];
int save_open_result(volatile int);
#pragma aux save_open_result parm caller [] value [eax] modify exact [eax];
int save_open_result(volatile int result)
{
    int count = current_open_result();
    result = count;
    if (count < 0) return -1;
    return count;
}
