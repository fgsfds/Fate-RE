/* Adjust the DOS data break or request a separate extender allocation. */
extern unsigned char dos_extender_type, extender_subtype;
extern unsigned long memory_limit;
extern int *get_errno_address(void);
#pragma aux get_errno_address modify exact [eax];
extern unsigned long resize_data_segment(unsigned long);
#pragma aux resize_data_segment parm [eax] value [eax] modify exact [eax];

extern unsigned long current_data_limit(void);
#pragma aux current_data_limit = "xor eax,eax" "db 8ch,0d8h" "lsl eax,eax" "inc eax" value [eax] modify exact [eax];
extern unsigned long allocate_dos_pages(unsigned long);
#pragma aux allocate_dos_pages = "mov ebx,eax" "mov eax,80004800h" "int 21h" "sbb ebx,ebx" "not ebx" "and eax,ebx" parm [eax] value [eax] modify exact [eax ebx ecx edx];
extern unsigned long allocate_dpmi_pages(long, unsigned long);
#pragma aux allocate_dpmi_pages = "mov ebx,eax" "mov ah,5" "mov al,1" "int 31h" "sbb eax,eax" "inc eax" "db 74h,10h" "mov ax,bx" "shl eax,16" "mov ax,cx" "mov [eax],di" "mov [eax+2],si" parm [eax] [ecx] value [eax] modify exact [eax ebx ecx edx esi edi];

unsigned long runtime_sbrk(long);
#pragma aux runtime_sbrk "sbrk_" parm [eax] value [eax] modify exact [eax];
unsigned long runtime_sbrk(long increment)
{
    unsigned long result, rounded;
    unsigned char extender = dos_extender_type;
    if ((extender == 1 && !extender_subtype) || extender == 9) {
        if (increment <= 0) {
            *get_errno_address() = 9;
            return ~0UL;
        }
        rounded = ((unsigned long)increment + 0xfffUL) & ~0xfffUL;
        if (extender == 1)
            result = allocate_dpmi_pages((long)rounded >> 16, rounded);
        else
            result = allocate_dos_pages(rounded);
        if (!result) {
            *get_errno_address() = 5;
            return ~0UL;
        }
        return result;
    }
    if (extender >= 2 && extender <= 8)
        memory_limit = current_data_limit();
    return resize_data_segment(memory_limit + (unsigned long)increment);
}
