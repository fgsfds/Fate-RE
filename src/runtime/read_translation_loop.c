extern unsigned ax(void);
#pragma aux ax = value [eax] modify exact [];
extern unsigned bx(void);
#pragma aux bx = value [ebx] modify exact [];
extern unsigned dx(void);
#pragma aux dx = value [edx] modify exact [];
extern unsigned si(void);
#pragma aux si = value [esi] modify exact [];
extern unsigned di(void);
#pragma aux di = value [edi] modify exact [];
extern unsigned bp(void);
#pragma aux bp = value [ebp] modify exact [];
extern unsigned char bl(void);
#pragma aux bl = value [bl] modify exact [];
extern unsigned char cl(void);
#pragma aux cl = value [cl] modify exact [];
extern void in_ax(unsigned);
#pragma aux in_ax = parm [eax] modify exact [];
extern void in_bx(unsigned);
#pragma aux in_bx = parm [ebx] modify exact [];
extern void in_dx(unsigned);
#pragma aux in_dx = parm [edx] modify exact [];
extern void in_si(unsigned);
#pragma aux in_si = parm [esi] modify exact [];
extern void in_di(unsigned);
#pragma aux in_di = parm [edi] modify exact [];
extern void in_bl(unsigned char);
#pragma aux in_bl = parm [bl] modify exact [];
extern void in_cl(unsigned char);
#pragma aux in_cl = parm [cl] modify exact [];
extern unsigned frame(void);
#pragma aux frame = value [esp] modify exact [];
extern long lseek(int, long, int);
#pragma aux lseek modify exact [eax];
extern void finish_read(void);
#pragma aux finish_read modify exact [] aborts;
void translate_loop(volatile unsigned handle, unsigned p1, unsigned p2, unsigned p3, unsigned p4, volatile unsigned limit);
#pragma aux translate_loop parm caller [] modify exact [eax ebx ecx edx esi edi] aborts;
void translate_loop(volatile unsigned handle, unsigned p1, unsigned p2, unsigned p3, unsigned p4, volatile unsigned limit)
{
    for (;;) {
        in_bl(*(volatile unsigned char *)ax());
        if (bl() == 26) {
            /* The saved read count becomes the seek origin for unread bytes. */
            in_dx(di());
            in_ax(handle);
            in_dx(dx() - *(unsigned *)(frame() + 16));
            lseek((int)ax(), (long)(dx() + 1), 1);
            in_ax(si());
            finish_read();
        }
        if (bl() != 13) {
            in_bx(dx());
            in_si(si() + 1);
            in_cl(*(volatile unsigned char *)ax());
            in_dx(dx() + 1);
            *(volatile unsigned char *)(bx() + bp()) = cl();
        }
        in_ax(ax() + 1);
        in_di(di() + 1);
        if (ax() >= limit) break;
    }
    finish_read();
}
