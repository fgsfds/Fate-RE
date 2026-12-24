; The decoder enters with the low three opcode bits in EBX.
; Each jump precedes the near pointer array from fpu_dispatch_tables.c.
BITS 32

%macro register_dispatch 2
section .%1 align=1 vstart=%2
dispatch_%1:
    jmp dword cs:[ebx*4 + %%table - 0x10000]
%%table:
%endmacro

register_dispatch fnop, 0x68989
register_dispatch sign_test, 0x68ac8
register_dispatch constant, 0x68b49
register_dispatch d9_stack, 0x68d64
register_dispatch d9_math, 0x68e6e
register_dispatch fucompp, 0x68f86
register_dispatch fpu_control, 0x6900f
register_dispatch fcompp, 0x69218
register_dispatch fnstsw, 0x693cd
