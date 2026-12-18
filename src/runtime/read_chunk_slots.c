/* Update the saved count and destination after translating a DOS read chunk.
   The stack parameters describe the active read frame. This fragment has no
   call or return sequence in the original routine. */
struct read_frame_flags { unsigned char low, high, a, b; };
extern unsigned cx(void), dx(void), si(void), bp(void);
#pragma aux cx = "" value [ecx] modify exact [];
#pragma aux dx = "" value [edx] modify exact [];
#pragma aux si = "" value [esi] modify exact [];
#pragma aux bp = "" value [ebp] modify exact [];
extern void c(unsigned), h(unsigned char);
#pragma aux c = "" parm [ecx] modify exact [ecx];
#pragma aux h = "" parm [ah] modify exact [eax];
void finish_read_slots(unsigned, volatile unsigned, volatile unsigned, volatile struct read_frame_flags);
#pragma aux finish_read_slots parm caller [] modify exact [eax ecx] aborts;
void finish_read_slots(unsigned pad, volatile unsigned count, volatile unsigned total,
                       volatile struct read_frame_flags flags)
{
    c(count);
    h(flags.high);
    total = si();
    c(cx() - dx());
    count = cx();
}

