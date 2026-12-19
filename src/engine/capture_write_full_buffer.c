/* Write a full PCX capture buffer to the current descriptor. */
extern unsigned char capture_buffer[];
extern int write(int descriptor, const void *buffer, int count);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax];

/* Fall through inside the capture frame. There is no new return address.
   The live descriptor follows two 32-bit locals at ESP + 8. */
void capture_write_full_buffer(unsigned local0, unsigned local4, int descriptor);
#pragma aux capture_write_full_buffer parm caller [] aborts modify exact [eax ebx ecx edx];
void capture_write_full_buffer(unsigned local0, unsigned local4, int descriptor)
{
    write(descriptor, capture_buffer, 4096);
}
