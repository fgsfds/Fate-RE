; Priority-one x87 initializer and finalizer, Watcom 10.5 EMU387.LIB.
; XIB/XIE and YIB/YIE delimit the two ordered tables in DGROUP.
bits 32
segment XIB   public use32 class=DATA align=2
segment XI    public use32 class=DATA align=2
segment XIE   public use32 class=DATA align=2
segment YIB   public use32 class=DATA align=2
segment YI    public use32 class=DATA align=2
segment YIE   public use32 class=DATA align=2
group DGROUP XIB XI XIE YIB YI YIE
segment _TEXT public use32 class=CODE align=2

extern __sys_fini_387_emulator, __sys_init_387_emulator
global __fini_387_emulator, __init_387_emulator

segment XI
    db 0, 1
    dd __init_387_emulator

segment YI
    db 0, 1
    dd __fini_387_emulator

segment _TEXT
__init_387_emulator:
    jmp near __sys_init_387_emulator
__fini_387_emulator:
    jmp near __sys_fini_387_emulator
