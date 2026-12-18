extern unsigned bx(void);
#pragma aux bx = value [ebx] modify exact [];
extern unsigned cx(void);
#pragma aux cx = value [ecx] modify exact [];
extern unsigned dx(void);
#pragma aux dx = value [edx] modify exact [];
extern unsigned si(void);
#pragma aux si = value [esi] modify exact [];
extern unsigned di(void);
#pragma aux di = value [edi] modify exact [];
extern unsigned ax(void);
#pragma aux ax = value [eax] modify exact [];
extern void in_bx(unsigned);
#pragma aux in_bx = parm [ebx] modify exact [];
extern void in_cx(unsigned);
#pragma aux in_cx = parm [ecx] modify exact [];
extern unsigned char dl(void);
#pragma aux dl = value [dl] modify exact [];
extern void in_dl(unsigned char);
#pragma aux in_dl = parm [dl] modify exact [];
extern void in_si(unsigned);
#pragma aux in_si = parm [esi] modify exact [];
extern void save_count(void);
#pragma aux save_count = "mov [ebp-4],ecx" modify exact [];
extern void check_source(void);
#pragma aux check_source modify exact [] aborts;
extern unsigned frame_base(void);
#pragma aux frame_base = "" value [ebp] modify exact [];
void copy_write_byte(void);
#pragma aux copy_write_byte modify exact [ebx ecx edx esi] aborts;
void copy_write_byte(void)
{
    in_bx(bx() + 1);
    in_cx(cx() + 1);
    in_dl(*(volatile unsigned char *)dx());
    ((volatile unsigned *)frame_base())[-3] = bx();
    *(volatile unsigned char *)(ax() + si()) = dl();
    in_si(si() + 1);
    save_count();
    if (si() != di()) check_source();
}

