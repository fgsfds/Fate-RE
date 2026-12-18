/* Record the completed byte count after a partial DOS write. */
extern unsigned frame_base(void), dx(void);
#pragma aux frame_base = value [ebp] modify exact [];
#pragma aux dx = value [edx] modify exact [];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
void record_partial_write(void);
#pragma aux record_partial_write modify exact [eax] aborts;
void record_partial_write(void)
{
    set_errno(12);
    ((volatile unsigned *)frame_base())[-9] = dx();
}
