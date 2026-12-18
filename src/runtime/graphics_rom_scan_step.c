/* Advance the video ROM search cursor and remaining length. */
extern unsigned frame_base(void),a(void),b(void),d(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
#pragma aux a = "" value [eax] modify exact [];
#pragma aux b = "" value [ebx] modify exact [];
#pragma aux d = "" value [edx] modify exact [];
extern void sa(unsigned),sb(unsigned),sd(unsigned);
#pragma aux sa = "" parm [eax] modify exact [eax];
#pragma aux sb = "" parm [ebx] modify exact [ebx];
#pragma aux sd = "" parm [edx] modify exact [edx];
void advance_search(void);
#pragma aux advance_search aborts modify exact [eax ebx edx];
void advance_search(void) {
 volatile unsigned *f=(volatile unsigned *)frame_base();
 sd(b()); sd(d()-f[-6]); sb(b()+1);
 sa(a()-d()); f[-6]=b(); f[-2]=a(); sa(f[-3]);
}

void advance_second_search(void);
#pragma aux advance_second_search aborts modify exact [eax ebx edx];
void advance_second_search(void) {
 volatile unsigned *f=(volatile unsigned *)frame_base();
 sd(b()); sb(b()+1); sd(d()-f[-5]); f[-5]=b();
 sa(a()-d()); sd(f[-4]); f[-1]=a();
}
