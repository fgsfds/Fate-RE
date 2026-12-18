/* Write a full PCX capture buffer to the current descriptor. */
extern unsigned char capture_buffer[];
extern int write(int descriptor, const void *buffer, int count);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax];
extern unsigned long capture_eax(unsigned long);
#pragma aux capture_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long capture_ebx(unsigned long);
#pragma aux capture_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long capture_edx(unsigned long);
#pragma aux capture_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long capture_get_eax(void);
#pragma aux capture_get_eax = "" value [eax] modify exact [];
extern unsigned long capture_get_ebx(void);
#pragma aux capture_get_ebx = "" value [ebx] modify exact [];
extern unsigned long capture_get_edx(void);
#pragma aux capture_get_edx = "" value [edx] modify exact [];
extern unsigned long capture_current_descriptor(void);
#pragma aux capture_current_descriptor = "mov eax,dword ptr [esp+8]" value [eax] modify exact [eax];
void capture_write_full_buffer(void);
#pragma aux capture_write_full_buffer aborts modify exact [eax ebx ecx edx];
void capture_write_full_buffer(void)
{
    capture_ebx(4096UL);
    capture_edx((unsigned long)capture_buffer);
    capture_eax(capture_current_descriptor());
    write(capture_get_eax(), (const void *)capture_get_edx(),
          (int)capture_get_ebx());
}
