; Complete stack checks from Deer-RE d3b24b83, based on stack_checks.asm.
; Install the selector at priority 32.
extern __fatal_runtime_error_, __STACKLOW
bits 32
segment _TEXT public use32 class=CODE align=2
segment _DATA public use32 class=DATA align=4
segment XIB   public use32 class=DATA align=2
segment XI    public use32 class=DATA align=2
segment XIE   public use32 class=DATA align=2
segment YIB   public use32 class=DATA align=2
segment YI    public use32 class=DATA align=2
segment YIE   public use32 class=DATA align=2
group DGROUP _DATA XIB XI XIE YIB YI YIE
global __STK, __CHK, __GRO, __STKOVERFLOW_

; Preserve the original order of published entries.
__STK equ check_space

segment XI
    db 0, 32
    dd save_stack_selector

segment _DATA
initial_stack_selector: dw 0
overflow_message: db "Stack Overflow!", 13, 10, 0

segment _TEXT
save_stack_selector:
    o16 mov [initial_stack_selector], ss
    ret

__CHK:
    xchg [esp + 4], eax
    call __STK
    mov eax, [esp + 4]
    ret 4

__GRO:
    ret 4

check_space:
    cmp eax, esp
    jae short .check_selector
    sub eax, esp
    neg eax
    cmp eax, [__STACKLOW wrt DGROUP]
    jbe short .check_selector
    ret
.check_selector:
    mov ax, ss
    cmp ax, [initial_stack_selector]
    je short __STKOVERFLOW_
    ret

__STKOVERFLOW_:
    mov eax, overflow_message
    mov edx, 1
    call __fatal_runtime_error_
