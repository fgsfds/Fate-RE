; Flat layout following the C delimiter bitmap.
BITS 32
ORG 0x67058

interrupt_vectors equ 0x67174 - 0x10000

    times 62 db 0    ; build_delimiter_map is supplied by C.

%define ptr
%define _DoINTR_ dispatch_interrupt_extended
; WASM supplies the operand-size prefix on segment register stores.
%macro STORE_SEGMENT 2
    o16 mov %1, %2
%endmacro
%define VECTOR_INDEX times 5 db 0 ; C supplies the register operation.
dispatch_interrupt_registers:
%include "src/runtime/dosframe.inc"

interrupt_vector_thunks:
%assign vector 0
%rep 256
%if vector = 3
    int3
    nop
%else
    int vector
%endif
    ret
%assign vector vector + 1
%endrep
