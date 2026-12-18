/* Prepare DOS text-write arguments from the active frame and registers. */
extern unsigned frame_base(void), a(void), si(void), di(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
#pragma aux a = "" value [eax] modify exact [];
#pragma aux si = "" value [esi] modify exact [];
#pragma aux di = "" value [edi] modify exact [];
extern void b(unsigned), d(unsigned), c(unsigned);
#pragma aux b = "" parm [ebx] modify exact [ebx];
#pragma aux d = "" parm [edx] modify exact [edx];
#pragma aux c = "" parm [ecx] modify exact [ecx];
void prepare_write_chunk(void);
#pragma aux prepare_write_chunk modify exact [ebx edx ecx] aborts;
void prepare_write_chunk(void) {
volatile unsigned *f=(volatile unsigned *)frame_base(); b(f[-7]); d(a()); c(di());
}
