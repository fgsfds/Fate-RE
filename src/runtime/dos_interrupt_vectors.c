/* Adapted from Deer-RE 66896e14 for the DOS CLIB3R member. */
typedef void (__interrupt __far *InterruptHandler)(void);
extern unsigned char _Extender;

/* Leave the vector in EBX while testing AH. The extended DOS service
   needs the full service number in EAX before loading the vector into CL. */
extern unsigned service_number(unsigned);
#pragma aux service_number = parm nomemory [eax] value [eax] modify exact [];
extern unsigned char extender_type(unsigned char);
#pragma aux extender_type = parm nomemory [ah] value [ah] modify exact [ecx edx];

/* ES:EBX is the far address. The selector move is MOV EDX,ES (8C C2).
 * The Watcom assembler adds a 66h prefix for MOV DX,ES. */
extern InterruptHandler read_vector(unsigned, unsigned char);
#pragma aux read_vector = "push es" "int 21h" 0x8c 0xc2 "pop es" "mov eax,ebx" \
    parm [eax] [cl] value [dx eax] modify exact [eax ebx ecx edx];

InterruptHandler _dos_getvect(unsigned vector)
{
    unsigned char extender = extender_type(_Extender);

    if (extender >= 2 && extender <= 8)
        return read_vector(service_number(0x2502), vector);
    return read_vector((vector & 255) | 0x3500, 0);
}
