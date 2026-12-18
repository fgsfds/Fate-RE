/* Prepare the DOS text-read cursor and destination limit in the active frame. */
extern unsigned bx(void), bp(void), cx(void);
#pragma aux bx = "" value [ebx] modify exact [];
#pragma aux bp = "" value [ebp] modify exact [];
#pragma aux cx = "" value [ecx] modify exact [];
extern void a(unsigned), c(unsigned), d(unsigned), i(unsigned), v(unsigned);
#pragma aux a = "" parm [eax] modify exact [eax];
#pragma aux c = "" parm [ecx] modify exact [ecx];
#pragma aux d = "" parm [edx] modify exact [edx];
#pragma aux i = "" parm [edi] modify exact [edi];
#pragma aux v = "" parm [esi] modify exact [esi];
void prepare_read_slots(unsigned, unsigned, volatile unsigned, unsigned, unsigned, volatile unsigned);
#pragma aux prepare_read_slots parm caller [] modify exact [eax ecx edx edi esi] aborts;
void prepare_read_slots(unsigned pad, unsigned unused, volatile unsigned source,
                        unsigned unused2, unsigned unused3, volatile unsigned limit)
{
    v(source);
    a(bp());
    i(0);
    c(bx() + bp());
    d(0);
    limit = cx();
}

