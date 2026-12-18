/* Initialize the DOS text-write frame slots from the active registers. */
extern unsigned frame_base(void), ax(void), dx(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
#pragma aux ax = "" value [eax] modify exact [];
#pragma aux dx = "" value [edx] modify exact [];
extern void a(unsigned);
#pragma aux a = "" parm [eax] modify exact [eax];
void initialize_write_slots(void);
#pragma aux initialize_write_slots modify exact [eax edx] aborts;
void initialize_write_slots(void) {
    volatile unsigned *frame = (volatile unsigned *)frame_base();
    frame[-1] = dx();
    frame[-5] = dx();
    a(frame[-8]);
    frame[-3] = ax();
}
