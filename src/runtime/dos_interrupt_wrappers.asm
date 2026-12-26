; Read selectors, dispatch DOS interrupts and wrap runtime I/O.
BITS 32
ORG 0x63072

dosret0 equ 0x65711

segread_:
    times 40 db 0 ; supplied by C

    times 52 db 0 ; int386x and int386 are supplied by C

%define ptr
%define WORD_COUNT times 2 db 0  ; C supplies the word-count shift.
far_memmove:
%include "src/runtime/dosmove.inc"

access_ equ 0x63130
    times 59 db 0    ; access_ is supplied by C.

    times 17 db 0    ; stream_format_putc is supplied by C.

    times 133 db 0    ; The stream formatter is supplied by C.
