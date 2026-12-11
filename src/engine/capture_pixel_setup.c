/* Write the PCX header through the active capture descriptor. */
extern unsigned char pcx_header[];
extern int write(int descriptor, const void *buffer, int count);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax];

extern unsigned long capture_eax(unsigned long value);
#pragma aux capture_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long capture_ebx(unsigned long value);
#pragma aux capture_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long capture_edx(unsigned long value);
#pragma aux capture_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long capture_get_eax(void);
#pragma aux capture_get_eax = "" value [eax] modify exact [];
extern unsigned long capture_get_ebx(void);
#pragma aux capture_get_ebx = "" value [ebx] modify exact [];
extern unsigned long capture_get_edx(void);
#pragma aux capture_get_edx = "" value [edx] modify exact [];
extern unsigned long capture_current_descriptor(void);
#pragma aux capture_current_descriptor = "mov eax,dword ptr [esp+8]" value [eax] modify exact [eax];

void capture_pixel_setup(void);
#pragma aux capture_pixel_setup aborts modify exact [eax ebx ecx edx];
void capture_pixel_setup(void)
{
    capture_ebx(0x80UL);
    capture_edx((unsigned long)pcx_header);
    capture_eax(capture_current_descriptor());
    write(capture_get_eax(), (const void *)capture_get_edx(),
          (int)capture_get_ebx());
}
