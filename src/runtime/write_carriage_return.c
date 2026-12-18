/* Insert a carriage return into the DOS text-write buffer. */
extern unsigned frame_base(void), ax(void), si(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
#pragma aux ax = "" value [eax] modify exact [];
#pragma aux si = "" value [esi] modify exact [];
extern void a(unsigned);
#pragma aux a = "" parm [eax] modify exact [eax];
void insert_write_cr(void);
#pragma aux insert_write_cr modify exact [eax] aborts;
void insert_write_cr(void) {
    a(((volatile unsigned *)frame_base())[-2]);
    ((volatile unsigned char *)ax())[si()] = 13;
}
