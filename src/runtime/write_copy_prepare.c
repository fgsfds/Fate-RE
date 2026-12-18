/* Load the text-write copy cursors from the active frame. */
extern unsigned frame_base(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
extern void a(unsigned), d(unsigned), b(unsigned), c(unsigned);
#pragma aux a = "" parm [eax] modify exact [eax];
#pragma aux d = "" parm [edx] modify exact [edx];
#pragma aux b = "" parm [ebx] modify exact [ebx];
#pragma aux c = "" parm [ecx] modify exact [ecx];
void prepare_write_copy(void);
#pragma aux prepare_write_copy modify exact [eax edx ebx ecx] aborts;
void prepare_write_copy(void) {
volatile unsigned *f=(volatile unsigned *)frame_base(); a(f[-2]); d(f[-3]); b(f[-3]); c(f[-1]);
}
