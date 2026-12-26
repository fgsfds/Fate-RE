; CODE-base trap and alignment before the first routine.
BITS 32

code_base_trap:
    int3
    .halt:
    jmp short code_base_trap
    times 13 nop
