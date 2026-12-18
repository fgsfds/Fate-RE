/* Reset the DOS text-write chunk cursor and save the input count. */
extern unsigned frame_base(void),a(void),si(void),di(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
#pragma aux a = "" value [eax] modify exact [];
#pragma aux si = "" value [esi] modify exact [];
#pragma aux di = "" value [edi] modify exact [];
extern void sa(unsigned),ss(unsigned);
#pragma aux sa = "" parm [eax] modify exact [eax];
#pragma aux ss = "" parm [esi] modify exact [esi];
void reset_chunk(void);
#pragma aux reset_chunk aborts modify exact [eax esi];
void reset_chunk(void) {
 volatile unsigned *f=(volatile unsigned *)frame_base();
 sa(f[-1]); ss(si() ^ di()); f[-5]=a();
}
