extern unsigned bx(void),cx(void);
#pragma aux bx = "" value [ebx] modify exact [];
#pragma aux cx = "" value [ecx] modify exact [];
extern void set_bx(unsigned),set_cx(unsigned);
#pragma aux set_bx = "" parm [ebx] modify exact [ebx];
#pragma aux set_cx = "" parm [ecx] modify exact [ecx];
void align_pixel(void);
#pragma aux align_pixel aborts modify exact [ebx ecx];
void align_pixel(void) {
 set_cx(bx() & 3);
 set_bx(bx() - cx() - 1);
}
