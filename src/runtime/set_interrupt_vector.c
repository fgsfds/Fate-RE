/* Adapted from Deer-RE 66896e14 for the DOS CLIB3R member. */
extern unsigned char _Extender;

/* The extender takes the vector in CL. DOS takes it in AL.
 * Both services expect the handler at DS:EDX. */
extern void write_extender_vector(unsigned, unsigned, unsigned);
#pragma aux write_extender_vector = "push ds" "mov ds,cx" "mov cl,al" "mov al,4" \
    "mov ah,25h" "int 21h" "pop ds" \
    parm [eax] [edx] [ecx] modify exact [eax ebx ecx edx];

extern void write_dos_vector(unsigned, unsigned, unsigned);
#pragma aux write_dos_vector = "push ds" "mov ds,cx" "mov ah,25h" "int 21h" "pop ds" \
    parm [eax] [edx] [ecx] modify exact [eax ebx ecx edx];

void _dos_setvect(unsigned, void (*)(void), unsigned);
#pragma aux _dos_setvect parm [eax] [ebx] [ecx] modify exact [eax ebx ecx];
void _dos_setvect(unsigned vector, void (*handler)(void), unsigned selector)
{
    unsigned char extender = _Extender;

    if (extender >= 2 && extender <= 8)
        write_extender_vector(vector, (unsigned)handler, selector);
    else
        write_dos_vector(vector, (unsigned)handler, selector);
}
