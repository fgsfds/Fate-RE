/* Write the PCX header through the active capture descriptor. */
extern unsigned char pcx_header[];
extern int write(int descriptor, const void *buffer, int count);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax];

extern unsigned long capture_ebx(unsigned long value);
#pragma aux capture_ebx = "" parm [ebx] value [ebx] modify exact [];

/* Fall through inside the capture frame. There is no new return address.
   The live descriptor follows two 32-bit locals at ESP + 8. */
void capture_pixel_setup(unsigned local0, unsigned local4, int descriptor);
#pragma aux capture_pixel_setup parm caller [] aborts modify exact [eax ebx ecx edx];
void capture_pixel_setup(unsigned local0, unsigned local4, int descriptor)
{
    write(descriptor, pcx_header, 128);
}

extern unsigned long qsetmode;
void capture_pixel_mode_load(void);
#pragma aux capture_pixel_mode_load aborts modify exact [ebx];
void capture_pixel_mode_load(void)
{
    capture_ebx(qsetmode);
}

extern unsigned long capture_edi(unsigned long value);
#pragma aux capture_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long capture_ecx(unsigned long value);
#pragma aux capture_ecx = "" parm [ecx] value [ecx] modify exact [];

void capture_pixel_loop_init(void);
#pragma aux capture_pixel_loop_init aborts modify exact [edi ecx];
void capture_pixel_loop_init(void)
{
    capture_edi(0UL);
    capture_ecx(0UL);
}
