#ifndef RUNTIME_BREAK_H
#define RUNTIME_BREAK_H

extern unsigned char _Extender, _ExtenderSubtype;
extern unsigned _curbrk;
extern unsigned __brk(unsigned);
#pragma aux __brk modify exact [eax];

#define SEPARATE ((_Extender == 1 && !_ExtenderSubtype) || _Extender == 9)
#define PHARLAP (_Extender >= 2 && _Extender <= 8)

/* Shared services adapted from Deer-RE e82f4c09, rtbreak.h.
   The DS read uses the 8c d8 encoding without a size prefix.
   LSL returns the inclusive segment limit. */
extern unsigned ds_limit(void);
#pragma aux ds_limit = "xor eax,eax" "db 8ch,0d8h" "lsl eax,eax" \
    value [eax] modify exact [eax];

/* CodeBuilder takes the byte count in EBX and service in EAX. */
extern unsigned size_in_ebx(unsigned);
#pragma aux size_in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned builder_alloc(unsigned, unsigned);
#pragma aux builder_alloc = "int 21h" "sbb ebx,ebx" "not ebx" "and eax,ebx" parm [ebx] [eax] \
    value [eax] modify exact [eax ebx];

/* DPMI 0501h takes a byte count in BX:CX and returns a linear address
   in the same pair. Store the SI:DI allocation handle there. */
extern void *dpmi_alloc(unsigned short, unsigned short);
#pragma aux dpmi_alloc = "mov ah,5" "mov al,1" "int 31h" "sbb eax,eax" "inc eax" \
    "je short done" "mov ax,bx" "shl eax,16" "mov ax,cx" "mov [eax],di" "mov [eax+2],si" \
    "done:" parm [bx] [cx] value [eax] modify exact [eax ebx ecx esi edi];

#endif
