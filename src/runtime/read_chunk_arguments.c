/* Load the DOS read handle and count from the active stack frame. */
extern unsigned dx(void);
#pragma aux dx = "" value [edx] modify exact [];
extern void b(unsigned), c(unsigned);
#pragma aux b = "" parm [ebx] modify exact [ebx];
#pragma aux c = "" parm [ecx] modify exact [ecx];
void load_read_arguments(volatile unsigned, volatile unsigned, volatile unsigned);
#pragma aux load_read_arguments parm caller [] modify exact [ebx ecx] aborts;
void load_read_arguments(volatile unsigned handle, volatile unsigned count, volatile unsigned saved)
{
    saved = dx();
    b(handle);
    c(count);
}
