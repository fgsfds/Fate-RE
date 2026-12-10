; Run C main and dispatch the Watcom initializer and finalizer tables.
BITS 32
ORG 0x6332b

init_table equ 0x199b4
fini_table equ 0x199d8
fini_table_end equ 0x199e4

    times 79 db 0    ; __CMain is supplied by C.

    times 75 db 0    ; __InitRtns is supplied by C.

    times 79 db 0    ; __FiniRtns is supplied by C.
