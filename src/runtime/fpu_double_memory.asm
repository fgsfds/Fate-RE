; Save and restore the complete x87 state, including the segment switch.
BITS 32
ORG 0x686e6

decode_next equ 0x67e50
reset_emulator equ 0x69043
next_top equ 0x57a4e

frstor:
    mov ecx, 7
    push ds
    push es
    mov ax, es
    mov dx, ds
    db 0x66 ; Original operand-size prefix on the segment load.
    mov es, edx
    db 0x66 ; Original operand-size prefix on the segment load.
    mov ds, eax
    db 0x8b, 0xfd ; MOV edi, ebp uses the register-destination opcode.
    rep movsd
    mov ebx, dword es:[ebp + 4]
    and ebx, strict dword 0x3800
    shr ebx, 0xb
    lea ebx, [ebx + ebx*4]
    db 0x03, 0xdb ; ADD ebx, ebx uses the register-destination opcode.
    times 5 db 0 ; C supplies the register operation.

restore_register:
    lea edi, [ebp + ebx + 0x1c]
    movsd
    movsd
    movsw
    movzx ebx, word cs:[ebx + next_top]
    loop restore_register
    pop es
    pop ds
    jmp near decode_next

fnsave:
    mov ecx, 7
    db 0x8b, 0xdf ; MOV ebx, edi uses the register-destination opcode.
    db 0x8b, 0xfe ; MOV edi, esi uses the register-destination opcode.
    db 0x8b, 0xf5 ; MOV esi, ebp uses the register-destination opcode.
    rep movsd
    times 5 db 0 ; C supplies the register operation.

save_register:
    lea esi, [ebx + ebp + 0x1c]
    movsd
    movsd
    movsw
    movzx ebx, word cs:[ebx + next_top]
    loop save_register
    db 0x8b, 0xfb ; MOV edi, ebx uses the register-destination opcode.
    jmp near reset_emulator
