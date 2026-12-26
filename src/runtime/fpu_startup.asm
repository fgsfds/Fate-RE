; Initialize the x87 and install or restore the extender-specific handler.
BITS 32
%ifidn __OUTPUT_FORMAT__,obj
; Declare external code before selecting a segment so NASM uses the
; target frame for both near calls and interrupt handler addresses.
extern __int7, __int7_pl3, __hook387, __unhook387
segment _TEXT public use32 class=CODE align=2
segment _DATA public use32 class=DATA align=4
group DGROUP _DATA

extender_config:        times 64 db 0
saved_vector_offset:    dd 0
saved_vector_selector:  dw 0
saved_msw_bits:         dw 0
fpu_handler_installed:  db 0

extern __8087:wrt DGROUP, __8087cw:wrt DGROUP
extern __Extender:wrt DGROUP, __X32VM:wrt DGROUP
extern __D16Infoseg:wrt DGROUP, __x386_zero_base_selector:wrt DGROUP
extern __GDAptr:wrt DGROUP
global __sys_init_387_emulator, __sys_fini_387_emulator
segment _TEXT
%else
ORG 0x6439c

__hook387 equ 0x6ac6a
__unhook387 equ 0x6ad34
__8087cw equ 0x17490
__8087 equ 0x141a8
fpu_handler_installed equ 0x144f4
saved_msw_bits equ 0x144f2
__X32VM equ 0x1449c
__x386_zero_base_selector equ 0x1419a
__Extender equ 0x1449a
__int7 equ 0x57e2c
__int7_pl3 equ 0x57dbc
__GDAptr equ 0x14194
__D16Infoseg equ 0x14198
saved_vector_offset equ 0x144ec
saved_vector_selector equ 0x144f0
extender_config equ 0x144ac
%endif

__sys_init_387_emulator:
runtime_init:
    push es
    push ecx
    push ebx
    push edx
    fninit
    push eax
    fnstcw word [esp]
    pop eax
    cmp ah, 3
    je short check_init_request
    inc ebp

check_init_request:
    or ebp, ebp
    je short reset_fpu
    call install_fpu_handler

reset_fpu:
    wait
    fninit
    fldcw word [__8087cw]
    fldz
    fldz
    fldz
    fldz
    pop edx
    pop ebx
    pop ecx
    pop es
    ret

install_fpu_handler:
    mov byte [__8087], 3
    mov byte [fpu_handler_installed], 1
    db 0x66 ; Preserve the original operand-size prefix.
    smsw [saved_msw_bits]
    and word [saved_msw_bits], 6
    sub esp, 8
    sidt [esp]
    mov ebx, dword [esp + 2]
    add ebx, 0x38
    add esp, 8
    cmp byte [__X32VM], 0
    je short check_native_dos
    call build_interrupt_gate
    db 0x66 ; Preserve the original operand-size prefix.
    mov es, [__x386_zero_base_selector]
    mov dword es:[ebx], edx
    mov dword es:[ebx + 4], ecx
    call enable_extender_emulation
    jmp short return_from_install

check_native_dos:
    cmp byte [__Extender], 0
    jne short check_extender_type_9
    mov ax, 0x2507
    push ds
    mov cx, cs
    mov ds, ecx
    lea edx, [__int7]
    int 0x21
    pop ds
    mov al, 4
    mov ah, 0xf3
    int 0x21
    jmp short return_from_install

check_extender_type_9:
    cmp byte [__Extender], 9
    jne short check_extender_type_1
    call build_interrupt_gate
    mov dword [ebx], edx
    mov dword [ebx + 4], ecx
    mov eax, 0xe02
    mov ebx, 4
    mov ecx, dword [__GDAptr]
    call dword [ecx + 0x30]
    jmp short return_from_install

check_extender_type_1:
    cmp byte [__Extender], 1
    jne short install_default_emulator
    mov dx, word [__D16Infoseg]
    sub eax, eax
    call __hook387
    jmp short return_from_install

install_default_emulator:
    sub dx, dx
    sub eax, eax
    call __hook387
    cmp al, 1
    je short return_from_install
    call install_extender_vector

return_from_install:
    ret

build_interrupt_gate:
    lea ecx, [__int7]
    mov dx, cs
    shl edx, 0x10
    mov dx, cx
    mov cx, cs
    and cl, 3
    shl cx, 0xd
    or ch, 0x8e
    ret

install_extender_vector:
    mov cl, 7
    mov ax, 0x2502
    int 0x21
    mov dword [saved_vector_offset], ebx
    db 0x66 ; Preserve the original operand-size prefix.
    mov [saved_vector_selector], es
    cmp byte [__Extender], 3
    mov cl, 7
    mov ax, 0x2504
    push ds
    push cs
    pop ds
    jl short install_legacy_vector
    lea edx, [__int7_pl3]
    int 0x21
    pop ds
    call enable_extender_emulation
    jmp short return_from_vector_install

install_legacy_vector:
    lea edx, [__int7]
    int 0x21
    pop ds
    mov ecx, cr0
    or ecx, 4
    and ecx, 0xfffffffd
    mov cr0, ecx

return_from_vector_install:
    ret

enable_extender_emulation:
    xor ebx, ebx
    lea edx, [extender_config]
    mov ax, 0x2535
    int 0x21
    or dword [extender_config], 4
    and dword [extender_config], 0xfffffffd
    inc ebx
    int 0x21
    ret

__sys_fini_387_emulator:
runtime_fini:
    cmp byte [fpu_handler_installed], 1
    je short restore_handler
    ret

restore_handler:
    push ecx
    push ebx
    push edx
    mov al, byte [__Extender]
    cmp byte [__X32VM], 0
    je short check_restore_type_9
    call restore_extender_emulation
    jmp short clear_installed_flag

check_restore_type_9:
    cmp al, 9
    jne short check_restore_native_dos
    mov eax, 0xe02
    mov ebx, 0
    mov ecx, dword [__GDAptr]
    call dword [ecx + 0x30]
    jmp short clear_installed_flag

check_restore_native_dos:
    cmp al, 0
    jne short check_restore_type_1
    mov ax, word [saved_msw_bits]
    mov ah, 0xf3
    int 0x21
    jmp short clear_installed_flag

check_restore_type_1:
    cmp al, 1
    jne short remove_default_emulator
    mov dx, word [__D16Infoseg]
    sub eax, eax
    call __unhook387
    jmp short clear_installed_flag

remove_default_emulator:
    sub edx, edx
    call __unhook387
    cmp al, 1
    je short clear_installed_flag
    call restore_extender_vector

clear_installed_flag:
    mov byte [fpu_handler_installed], 0
    pop edx
    pop ebx
    pop ecx
    ret

restore_extender_vector:
    mov cl, 7
    mov ax, 0x2504
    mov edx, dword [saved_vector_offset]
    push ds
    db 0x66 ; Preserve the original operand-size prefix.
    mov ds, [saved_vector_selector]
    int 0x21
    pop ds
    cmp byte [__Extender], 3
    jl short restore_cr0
    call restore_extender_emulation
    jmp short return_from_vector_restore

restore_cr0:
    mov ecx, cr0
    and ecx, 0xfffffff9
    mov dx, word [saved_msw_bits]
    or cx, dx
    mov cr0, ecx

return_from_vector_restore:
    ret

restore_extender_emulation:
    xor ebx, ebx
    lea edx, [extender_config]
    mov ax, 0x2535
    int 0x21
    xor ecx, ecx
    mov cx, word [saved_msw_bits]
    mov dword [extender_config], ecx
    inc ebx
    int 0x21
    ret
