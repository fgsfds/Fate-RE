; Watcom 10.5 protected-mode x87 software emulator, reconstructed from
; the EMU387 member supplied with Deer. See README.md for provenance.
; This file is a single OMF module. WRT keeps the original intra-segment
; FIXUPP records, including those on near branches inside the module.

bits 32
segment _DATA public use32 class=DATA align=4
group DGROUP _DATA

; FSAVE environment, eight extended registers, a scratch real and the
; precision-dependent continuation used after arithmetic.
state:
.control:
    dd 0
.status:
    dd 0
.tag:
    dd 0
    times 16 db 0
.registers:
    times 8 dt 0.0
.extra:
    dt 0.0
.resume:
    dd 0

segment _TEXT public use32 class=CODE align=4
env_control  equ state.control - state
env_status   equ state.status - state
env_tag      equ state.tag - state
reg_stack    equ state.registers - state
reg_high     equ reg_stack + 4
reg_exponent equ reg_stack + 8
scratch_real equ state.extra - state
continuation equ state.resume - state
%define top_real     edi + ebp + reg_stack
%define other_real   esi + ebp + reg_stack
%define extra_real   ebp + scratch_real

extern __GETDS
extern ___FPE_handler
global __int7_X32VM, __int7, __int7_pl3

; The original encodes these register pairs with the destination in ModR/M.reg.
; NASM normally puts it in ModR/M.r/m. Encode the D=1 form using the
; mnemonic, register width and the two register numbers.
%macro reg_set 9
    %assign %%width %1
    %assign %%regno 0
    %rep 8
        %assign id_%2 %%regno
        %assign bits_%2 %%width
        %assign %%regno %%regno+1
        %rotate 1
    %endrep
%endmacro
reg_set  8, al, cl, dl, bl, ah, ch, dh, bh
reg_set 16, ax, cx, dx, bx, sp, bp, si, di
reg_set 32, eax, ecx, edx, ebx, esp, ebp, esi, edi

%assign op_add 0x02
%assign op_or  0x0a
%assign op_adc 0x12
%assign op_sbb 0x1a
%assign op_and 0x22
%assign op_sub 0x2a
%assign op_xor 0x32
%assign op_cmp 0x3a
%assign op_mov 0x8a

%macro rr 3
    %if bits_%2 != bits_%3
        %error mismatched registers
    %endif
    %if bits_%2 == 16
        db 0x66
    %endif
    %if bits_%2 == 8
        db op_%1
    %else
        db op_%1 + 1
    %endif
    db 0xc0 | (id_%2 << 3) | id_%3
%endmacro

; The record stride matches the ten bytes in an x87 register. EDI and
; ESI index the table directly with the ST(0) and ST(i) byte offsets.
positive_zero:
    dt 0.0
next_top:
previous_top equ next_top + 2
top_bits     equ next_top + 4
%assign slot 0
%rep 8
    dw ((slot + 1) & 7) * 10, ((slot - 1) & 7) * 10, slot << 11, slot, 0
    %assign slot slot + 1
%endrep

tag_clear:
tag_zero    equ tag_clear + 2
tag_special equ tag_clear + 6
tag_empty   equ tag_clear + 8
%assign shift 0
%rep 8
    dw 0xffff ^ (3 << shift), 1 << shift, 0, 2 << shift, 3 << shift
    %assign shift shift + 2
%endrep

compare_status:
    db 0x01, 0x40, 0x00, 0x45
quotient_status:
    db 0x00, 0x02, 0x40, 0x42, 0x01, 0x03, 0x41, 0x43
    xchg ebx, ebx               ; align the handler table

%macro handlers 1-8
    %rep %0
        dd %1 wrt _TEXT
        %rotate 1
    %endrep
%endmacro

; The second address table decodes the base field of a SIB operand.
address_dispatch:
    handlers address_eax, address_ecx, address_edx, address_ebx
    handlers address_sib, address_absolute, address_esi, address_edi
    handlers address_eax_disp8, address_ecx_disp8, address_edx_disp8, address_ebx_disp8
    handlers address_sib, address_ebp_disp8, address_esi_disp8, address_edi_disp8
    handlers address_eax_disp32, address_ecx_disp32, address_edx_disp32, address_ebx_disp32
    handlers address_sib, address_ebp_disp32, address_esi_disp32, address_edi_disp32

sib_dispatch:
    handlers address_eax, address_ecx, address_edx, address_ebx
    handlers address_esp, address_absolute, address_esi, address_edi
    handlers address_eax_disp8, address_ecx_disp8, address_edx_disp8, address_ebx_disp8
    handlers address_esp_disp8, address_ebp_disp8, address_esi_disp8, address_edi_disp8
    handlers address_eax_disp32, address_ecx_disp32, address_edx_disp32, address_ebx_disp32
    handlers address_esp_disp32, address_ebp_disp32, address_esi_disp32, address_edi_disp32

memory_dispatch:
    ; ModR/M /0, opcodes D8 through DF
    handlers op_fadd_m32real, op_fld_m32real, op_fiadd_m32int, op_fild_m32int
    handlers op_fadd_m64real, op_fld_m64real, op_fiadd_m16int, op_fild_m16int
    ; ModR/M /1, opcodes D8 through DF
    handlers op_fmul_m32real, skip_memory_operation, op_fimul_m32int, skip_memory_operation
    handlers op_fmul_m64real, skip_memory_operation, op_fimul_m16int, skip_memory_operation
    ; ModR/M /2, opcodes D8 through DF
    handlers op_fcom_m32real, op_fst_m32real, op_ficom_m32int, op_fist_m32int
    handlers op_fcom_m64real, op_fst_m64real, op_ficom_m16int, op_fist_m16int
    ; ModR/M /3, opcodes D8 through DF
    handlers op_fcomp_m32real, op_fstp_m32real, op_ficomp_m32int, op_fistp_m32int
    handlers op_fcomp_m64real, op_fstp_m64real, op_ficomp_m16int, op_fistp_m16int
    ; ModR/M /4, opcodes D8 through DF
    handlers op_fsub_m32real, op_fldenv, op_fisub_m32int, skip_memory_operation
    handlers op_fsub_m64real, op_frstor, op_fisub_m16int, skip_bcd_load
    ; ModR/M /5, opcodes D8 through DF
    handlers op_fsubr_m32real, op_fldcw, op_fisubr_m32int, op_fld_m80real
    handlers op_fsubr_m64real, skip_memory_operation, op_fisubr_m16int, load_integer_low_dword
    ; ModR/M /6, opcodes D8 through DF
    handlers op_fdiv_m32real, op_fnstenv, op_fidiv_m32int, skip_memory_operation
    handlers op_fdiv_m64real, op_fnsave, op_fidiv_m16int, pop_without_bcd_store
    ; ModR/M /7, opcodes D8 through DF
    handlers op_fdivr_m32real, op_fnstcw, op_fidivr_m32int, op_fstp_m80real
    handlers op_fdivr_m64real, op_fnstsw_m16, op_fidivr_m16int, store_integer_low_dword

register_dispatch:
    ; ModR/M /0, opcodes D8 through DF
    handlers op_fadd_st0_sti, op_fld_sti, skip_register_operation, skip_register_operation
    handlers op_fadd_sti_st0, op_ffree_sti, op_faddp, op_ffree_sti
    ; ModR/M /1, opcodes D8 through DF
    handlers op_fmul_st0_sti, op_fxch_sti, skip_register_operation, skip_register_operation
    handlers op_fmul_sti_st0, op_fxch_sti, op_fmulp, op_fxch_sti
    ; ModR/M /2, opcodes D8 through DF
    handlers op_fcom_sti, dispatch_fnop, skip_register_operation, skip_register_operation
    handlers op_fcom_sti, op_fst_sti, skip_register_operation, op_fst_sti
    ; ModR/M /3, opcodes D8 through DF
    handlers op_fcomp_sti, op_fstp_sti, skip_register_operation, skip_register_operation
    handlers op_fcomp_sti, op_fstp_sti, dispatch_fcompp, op_fstp_sti
    ; ModR/M /4, opcodes D8 through DF
    handlers op_fsub_st0_sti, dispatch_sign_test, skip_register_operation, dispatch_fpu_control
    handlers op_fsubr_sti_st0, op_fucom_sti, op_fsubrp, dispatch_fnstsw
    ; ModR/M /5, opcodes D8 through DF
    handlers op_fsubr_st0_sti, dispatch_constant, dispatch_fucompp, skip_register_operation
    handlers op_fsub_sti_st0, op_fucomp_sti, op_fsubp, skip_register_operation
    ; ModR/M /6, opcodes D8 through DF
    handlers op_fdiv_st0_sti, dispatch_d9_stack, skip_register_operation, skip_register_operation
    handlers op_fdivr_sti_st0, skip_register_operation, op_fdivrp, skip_register_operation
    ; ModR/M /7, opcodes D8 through DF
    handlers op_fdivr_st0_sti, dispatch_d9_math, skip_register_operation, skip_register_operation
    handlers op_fdiv_sti_st0, skip_register_operation, op_fdivp, skip_register_operation

; The three interrupt entries adapt different extender frames to one
; interpreter. DS and ES remain on the stack above the general registers.
__int7_pl3:
    sti
    pushad
    rr mov, ebp, esp
    push dword [ebp + 0x40]
    push dword [ebp + 0x44]
    mov cx, word [ebp + 0x3c]
    mov word [ebp - 6], cx
    mov ecx, dword [ebp + 0x38]
    mov dword [ebp + 0xc], ecx
    call emulate_x87_instruction wrt _TEXT
    pop ds
    pop es
    popad
    iretd

extender_entry_alignment:
    xchg ebx, ebx
    nop

__int7_X32VM:
    sti
    mov eax, dword [esp + 0xc]
    push dword ss:[eax + 0x14]
    push dword ss:[eax + 0x10]
    push eax
    push eax
    push eax
    push dword ss:[eax]
    push ecx
    push edx
    push ebx
    push dword ss:[eax + 0x1c]
    rr mov, eax, ebp
    push eax
    push esi
    push edi
    push es
    push ds
    mov [esp + 2], ss
    call emulate_x87_instruction wrt _TEXT
    pop ds
    pop es
    pop edi
    pop esi
    pop eax
    rr mov, ebp, eax
    pop eax
    pop ebx
    pop edx
    pop ecx
    pop eax
    xchg dword [esp], eax
    pop dword ss:[eax]
    add esp, 8
    pop dword ss:[eax + 0x10]
    add esp, 4
    mov eax, dword ss:[eax]
    iretd

alternate_entry_alignment:
    xchg ebx, ebx

__int7:
    sti
    sub esp, 0xc
    push eax
    rr mov, eax, esp
    add eax, 0x1c
    push ecx
    push edx
    push ebx
    push eax
    push ebp
    push esi
    push edi
    push es
    push ds
    mov [esp + 2], ss
    call emulate_x87_instruction wrt _TEXT
    pop ds
    pop es
    popad
    add esp, 0xc
    iretd

emulator_entry_alignment:
    nop

; ESI walks the saved instruction stream. Return to the exception entry
; on the first unhandled opcode. Save the updated EIP before changing DS.
emulate_x87_instruction:
    rr mov, ebp, esp
    mov esi, dword [ebp + 0x38]
    mov ds, [ebp + 0x3c]
    mov cx, word [ebp + 4]
    mov dx, word [ebp + 6]
    mov al, byte [esi]
    cmp al, 0x9b
    jbe near classify_prefix wrt _TEXT

decode_opcode:
    rr mov, bl, al
    and bl, 0xf8
    cmp bl, 0xd8
    jne near return_unsupported_opcode wrt _TEXT
    mov ah, byte [esi + 1]
    add esi, 2
    and al, 7
    cmp ah, 0xc0
    jae near dispatch_register_operation wrt _TEXT
    rr mov, bl, ah
    rr mov, bh, ah
    shr bh, 3
    and ebx, strict dword 0x1807
    rr or, bl, bh
    mov bh, 0
    call dword cs:[ebx*4 + address_dispatch wrt _TEXT]
    o16 mov es, cx
    mov dword [ebp + 0x38], esi
    rr mov, esi, ebx
    rr mov, bl, ah
    and ebx, 0x38
    rr or, bl, al
    call __GETDS wrt _TEXT
    lea ebp, [state wrt DGROUP]
    mov edi, dword ds:[ebp + env_status]
    and edi, strict dword 0x3800
    shr edi, 0xb
    lea edi, [edi + edi*4]
    rr add, edi, edi
    jmp dword cs:[ebx*4 + memory_dispatch wrt _TEXT]

read_after_prefix:
    mov al, byte [esi]
    cmp al, 0x9b
    ja short decode_opcode

classify_prefix:
    je short skip_prefix
    cmp al, 0x26
    je short override_es
    cmp al, 0x2e
    je short override_cs
    cmp al, 0x36
    je short override_ss
    cmp al, 0x3e
    je short override_ds
    cmp al, 0x64
    je short override_fs
    cmp al, 0x65
    je short override_gs
    cmp al, 0x66
    je short skip_prefix
    cmp al, 0x67
    jne near decode_opcode wrt _TEXT

skip_prefix:
    inc esi
    jmp short read_after_prefix

override_cs:
    mov cx, word [ebp + 0x3c]
    rr mov, edx, ecx
    inc esi
    jmp short read_after_prefix

override_ds:
    mov cx, word [ebp + 4]
    rr mov, edx, ecx
    inc esi
    jmp short read_after_prefix

override_ss:
    mov cx, word [ebp + 6]
    rr mov, edx, ecx
    inc esi
    jmp short read_after_prefix

override_es:
    mov cx, word [ebp + 8]
    rr mov, edx, ecx
    inc esi
    jmp short read_after_prefix

override_fs:
    mov cx, fs
    rr mov, edx, ecx
    inc esi
    jmp short read_after_prefix

override_gs:
    mov cx, gs
    rr mov, edx, ecx
    inc esi
    jmp short read_after_prefix

; Use the low opcode bits and ModR/M.reg to select a handler. EDI and ESI
; become physical offsets into the circular stack. FPREM uses ST(1).
dispatch_register_operation:
    mov dword [ebp + 0x38], esi
    call __GETDS wrt _TEXT
    lea ebp, [state wrt DGROUP]
    rr mov, dl, ah
    and edx, 0x38
    rr or, dl, al
    mov edi, dword ds:[ebp + env_status]
    and edi, strict dword 0x3800
    shr edi, 0xb
    rr mov, bl, ah
    and ebx, 7
    rr mov, esi, ebx
    cmp ax, 0xf801
    jne short select_stack_register
    mov si, 1

select_stack_register:
    rr add, esi, edi
    and esi, 7
    lea edi, [edi + edi*4]
    rr add, edi, edi
    lea esi, [esi + esi*4]
    rr add, esi, esi
    jmp dword cs:[edx*4 + register_dispatch wrt _TEXT]

return_unsupported_opcode:
    ret

; Precision continuations return directly to the decoder. Mask the low
; bits, carrying a significand overflow into the exponent.
round_single_significand:
    lea ebx, [top_real]
    mov edx, 0xffffff00
    mov eax, dword [ebx + 4]
    shl eax, 0x19
    jae short mask_single
    jne short increment_single
    cmp dword [ebx], 0
    jne short increment_single
    rr add, edx, edx

increment_single:
    add dword [ebx + 4], strict dword 0x100
    jae short mask_single
    mov dword [ebx + 4], 0x80000000
    inc word [ebx + 8]

mask_single:
    and dword [ebx + 4], edx
    mov dword [ebx], 0
    jmp near emulate_x87_instruction wrt _TEXT

round_double_significand:
    lea ebx, [top_real]
    mov edx, 0xfffff800
    mov eax, dword [ebx]
    shl eax, 0x16
    jae short mask_double
    jne short increment_double
    rr add, edx, edx

increment_double:
    add dword [ebx], strict dword 0x800
    adc dword [ebx + 4], 0
    jae short mask_double
    mov dword [ebx + 4], 0x80000000
    inc word [ebx + 8]

mask_double:
    and dword [ebx], edx
    jmp near emulate_x87_instruction wrt _TEXT

%macro push_top 0
    movzx edi, word cs:[edi + previous_top wrt _TEXT]
    mov bx, word cs:[edi + top_bits wrt _TEXT]
    and word ds:[ebp + env_status], 0xc7ff
    or word ds:[ebp + env_status], bx
    mov bx, word cs:[edi + tag_clear wrt _TEXT]
    and word ds:[ebp + env_tag], bx
%endmacro

%macro pop_top 0
    mov bx, word cs:[edi + tag_clear wrt _TEXT]
    and word ds:[ebp + env_tag], bx
    mov bx, word cs:[edi + tag_empty wrt _TEXT]
    or word ds:[ebp + env_tag], bx
    movzx edi, word cs:[edi + next_top wrt _TEXT]
    mov bx, word cs:[edi + top_bits wrt _TEXT]
    and word ds:[ebp + env_status], 0xc7ff
    or word ds:[ebp + env_status], bx
%endmacro

update_flags_and_pop:
    inc eax
    mov dx, word ds:[ebp + env_status]
    and dx, strict word 0xb8ff
    or dh, byte cs:[eax + compare_status wrt _TEXT]
    mov word ds:[ebp + env_status], dx

mark_top_empty:
    pop_top
    jmp near emulate_x87_instruction wrt _TEXT

update_condition_flags:
    inc eax
    mov dx, word ds:[ebp + env_status]
    and dx, strict word 0xb8ff
    or dh, byte cs:[eax + compare_status wrt _TEXT]
    mov word ds:[ebp + env_status], dx
    jmp near emulate_x87_instruction wrt _TEXT

; For an unmasked exception, preserve the 108-byte environment and stack
; across the application callback. The scratch slot stays private.
signal_x87_exception:
    or byte ds:[ebp + env_status], al
    test byte ds:[ebp + env_control], al
    jne short return_exception
    push esi
    push edi
    push ecx
    push es
    push ds
    sub esp, 0x6c
    mov cx, ss
    o16 mov es, cx
    rr mov, esi, ebp
    rr mov, edi, esp
    mov ecx, 0x1b
    cld
    rep movsd
    movzx eax, ah
    call dword [___FPE_handler wrt DGROUP]
    mov cx, ds
    o16 mov es, cx
    mov cx, ss
    o16 mov ds, cx
    rr mov, edi, ebp
    rr mov, esi, esp
    mov ecx, 0x1b
    cld
    rep movsd
    add esp, 0x6c
    pop ds
    pop es
    pop ecx
    pop edi
    pop esi

return_exception:
    ret

; Address calculation for 32-bit ModR/M. ESI is the instruction cursor,
; EBX the result. CX defaults to DS and DX to SS, subject to overrides.
; The pushed general registers start with EDI at frame offset 12.
%macro address 3
address_%1:
    rr xor, ebx, ebx
    add ebx, dword [ebp + %2]
    %ifidni %3, ss
        rr mov, ecx, edx
    %endif
    ret
%endmacro

address eax, 40, ds
address ecx, 36, ds
address edx, 32, ds
address ebx, 28, ds
address esp, 24, ss

address_absolute:
    mov ebx, dword [esi]
    add esi, 4
    ret

address esi, 16, ds
address edi, 12, ds

%macro displaced_address 4
address_%1_disp%4:
    %if %4 == 8
        movsx ebx, byte [esi]
        inc esi
    %else
        mov ebx, dword [esi]
        add esi, 4
    %endif
    add ebx, dword [ebp + %2]
    %ifidni %3, ss
        rr mov, ecx, edx
    %endif
    ret
%endmacro

%macro displacement_group 1
    displaced_address eax, 40, ds, %1
    displaced_address ecx, 36, ds, %1
    displaced_address edx, 32, ds, %1
    displaced_address ebx, 28, ds, %1
    displaced_address esp, 24, ss, %1
    displaced_address ebp, 20, ss, %1
    displaced_address esi, 16, ds, %1
    displaced_address edi, 12, ds, %1
%endmacro
displacement_group 8
displacement_group 32

address_sib:
    mov bl, byte [esi]
    inc esi
    push ebx
    and bl, 7
    rr mov, bh, ah
    shr bh, 3
    and bh, 0x18
    rr or, bl, bh
    mov bh, 0
    call dword cs:[ebx*4 + sib_dispatch wrt _TEXT]
    pop edx
    push ecx
    rr mov, ecx, edx
    and dl, 0x38
    cmp dl, 0x20
    je short address_ready
    shr edx, 1
    neg edx
    mov edx, dword [ebp + edx + 0x28]
    shr cl, 6
    shl edx, cl
    rr add, ebx, edx

address_ready:
    pop ecx
    ret

skip_memory_operation:
    jmp near emulate_x87_instruction wrt _TEXT

; Arithmetic has a pointer ABI. EAX and EDX address the two 80-bit
; operands, EBX the result. The control word decides which rounding
; routine runs after arithmetic. Comparisons skip this continuation.
%macro binary_op 4-5 keep
    lea eax, [%2]
    lea edx, [%3]
    lea ebx, [%4]
    call %1 wrt _TEXT
    %ifidni %5, pop
        pop_top
    %endif
    jmp dword ds:[ebp + continuation]
%endmacro

; Memory operands arrive in ES:ESI. Extend them once in the scratch
; slot before each operation, keeping ST(0) available as a destination.
%macro read_operand 1
    %ifidni %1, m16int
        mov ax, word es:[esi]
        cwde
    %else
        mov eax, dword es:[esi]
    %endif
    %ifidni %1, m64real
        mov edx, dword es:[esi + 4]
        lea ebx, [extra_real]
        call extend_double wrt _TEXT
    %else
        lea edx, [extra_real]
        %ifidni %1, m32real
            call extend_single wrt _TEXT
        %else
            call extend_integer wrt _TEXT
        %endif
    %endif
%endmacro

%macro memory_group 2
op_%1add_%2:
    read_operand %2
    binary_op add_extended, top_real, extra_real, top_real
op_%1mul_%2:
    read_operand %2
    binary_op multiply_extended, top_real, extra_real, top_real
op_%1com_%2:
    read_operand %2
    lea eax, [top_real]
    lea edx, [extra_real]
    call compare_extended wrt _TEXT
    jmp near update_condition_flags wrt _TEXT
op_%1comp_%2:
    read_operand %2
    lea eax, [top_real]
    lea edx, [extra_real]
    call compare_extended wrt _TEXT
    jmp near update_flags_and_pop wrt _TEXT
op_%1sub_%2:
    read_operand %2
    binary_op subtract_extended, top_real, extra_real, top_real
op_%1subr_%2:
    read_operand %2
    binary_op subtract_extended, extra_real, top_real, top_real
op_%1div_%2:
    read_operand %2
    binary_op divide_extended, top_real, extra_real, top_real
op_%1divr_%2:
    read_operand %2
    binary_op divide_extended, extra_real, top_real, top_real
%endmacro

memory_group f, m32real

op_fld_m32real:
    push_top
    mov eax, dword es:[esi]
    lea edx, [top_real]
    call extend_single wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

op_fst_m32real:
    lea eax, [top_real]
    call pack_single wrt _TEXT
    mov dword es:[esi], eax
    jmp near emulate_x87_instruction wrt _TEXT

op_fstp_m32real:
    lea eax, [top_real]
    call pack_single wrt _TEXT
    mov dword es:[esi], eax
    jmp near mark_top_empty wrt _TEXT

op_fldenv:
    mov ecx, 7
    push ds
    push es
    mov ax, es
    mov dx, ds
    o16 mov es, dx
    o16 mov ds, ax
    rr mov, edi, ebp
    rep movsd
    pop es
    pop ds
    jmp near emulate_x87_instruction wrt _TEXT

; Select the continuation once per control word change. Extended results
; can go straight back to the decoder.
op_fldcw:
    mov ax, word es:[esi]
    mov word ds:[ebp + env_control], ax
    and ax, 0x300
    cmp ax, 0x300
    jne short check_double_precision
    lea edx, [emulate_x87_instruction wrt _TEXT]
    mov dword ds:[ebp + continuation], edx
    jmp short dispatch_after_control

check_double_precision:
    cmp ax, 0x200
    jne short use_single_precision
    lea edx, [round_double_significand wrt _TEXT]
    mov dword ds:[ebp + continuation], edx
    jmp short dispatch_after_control

use_single_precision:
    lea edx, [round_single_significand wrt _TEXT]
    mov dword ds:[ebp + continuation], edx

dispatch_after_control:
    jmp near emulate_x87_instruction wrt _TEXT

op_fnstenv:
    mov ecx, 7
    rr mov, ebx, edi
    rr mov, edi, esi
    rr mov, esi, ebp
    rep movsd
    rr mov, edi, ebx
    jmp near emulate_x87_instruction wrt _TEXT

op_fnstcw:
    mov ax, word ds:[ebp + env_control]
    mov word es:[esi], ax
    jmp near emulate_x87_instruction wrt _TEXT

memory_group fi, m32int

op_fild_m32int:
    push_top
    mov eax, dword es:[esi]
    lea edx, [top_real]
    call extend_integer wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

op_fist_m32int:
    lea ebx, [top_real]
    push dword [ebx]
    push dword [ebx + 4]
    push dword [ebx + 6]
    lea eax, [top_real]
    mov dx, word ds:[ebp + env_control]
    and dx, strict word 0xc00
    call round_to_integer wrt _TEXT
    lea eax, [top_real]
    call pack_signed_integer wrt _TEXT
    mov dword es:[esi], eax
    lea ebx, [top_real]
    pop dword [ebx + 6]
    pop dword [ebx + 4]
    pop dword [ebx]
    jmp near emulate_x87_instruction wrt _TEXT

op_fistp_m32int:
    lea eax, [top_real]
    mov dx, word ds:[ebp + env_control]
    and dx, strict word 0xc00
    call round_to_integer wrt _TEXT
    lea eax, [top_real]
    call pack_signed_integer wrt _TEXT
    mov dword es:[esi], eax
    jmp near mark_top_empty wrt _TEXT

memory_group f, m64real

op_fld_m80real:
    push_top
    mov eax, dword es:[esi]
    mov dword [top_real], eax
    mov eax, dword es:[esi + 4]
    mov dword [edi + ebp + reg_high], eax
    mov ax, word es:[esi + 8]
    mov word [edi + ebp + reg_exponent], ax
    jmp near emulate_x87_instruction wrt _TEXT

op_fld_m64real:
    push_top
    mov eax, dword es:[esi]
    mov edx, dword es:[esi + 4]
    lea ebx, [top_real]
    call extend_double wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

op_fst_m64real:
    lea eax, [top_real]
    call pack_double wrt _TEXT
    mov dword es:[esi], eax
    mov dword es:[esi + 4], edx
    jmp near emulate_x87_instruction wrt _TEXT

op_fstp_m80real:
    mov eax, dword [top_real]
    mov dword es:[esi], eax
    mov eax, dword [edi + ebp + reg_high]
    mov dword es:[esi + 4], eax
    mov ax, word [edi + ebp + reg_exponent]
    mov word es:[esi + 8], ax
    jmp near mark_top_empty wrt _TEXT

op_fstp_m64real:
    lea eax, [top_real]
    call pack_double wrt _TEXT
    mov dword es:[esi], eax
    mov dword es:[esi + 4], edx
    jmp near mark_top_empty wrt _TEXT

op_frstor:
    mov ecx, 7
    push ds
    push es
    mov ax, es
    mov dx, ds
    o16 mov es, dx
    o16 mov ds, ax
    rr mov, edi, ebp
    rep movsd
    mov ebx, dword es:[ebp + 4]
    and ebx, strict dword 0x3800
    shr ebx, 0xb
    lea ebx, [ebx + ebx*4]
    rr add, ebx, ebx
    mov ecx, 8

restore_register:
    lea edi, [ebp + ebx + 0x1c]
    movsd
    movsd
    movsw
    movzx ebx, word cs:[ebx + next_top wrt _TEXT]
    loop restore_register
    pop es
    pop ds
    jmp near emulate_x87_instruction wrt _TEXT

op_fnsave:
    mov ecx, 7
    rr mov, ebx, edi
    rr mov, edi, esi
    rr mov, esi, ebp
    rep movsd
    mov ecx, 8

save_register:
    lea esi, [ebx + ebp + 0x1c]
    movsd
    movsd
    movsw
    movzx ebx, word cs:[ebx + next_top wrt _TEXT]
    loop save_register
    rr mov, edi, ebx
    jmp near reset_emulator wrt _TEXT

op_fnstsw_m16:
    mov ax, word ds:[ebp + env_status]
    mov word es:[esi], ax
    jmp near emulate_x87_instruction wrt _TEXT

memory_group fi, m16int

op_fild_m16int:
    push_top
    mov ax, word es:[esi]
    cwde
    lea edx, [top_real]
    call extend_integer wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

; Preserve ST(0) across the conversion. The overlapping pushes save the
; sign and exponent together with the top two significand bytes.
op_fist_m16int:
    lea ebx, [top_real]
    push dword [ebx]
    push dword [ebx + 4]
    push dword [ebx + 6]
    lea eax, [top_real]
    mov dx, word ds:[ebp + env_control]
    and dx, strict word 0xc00
    call round_to_integer wrt _TEXT
    lea eax, [top_real]
    call pack_signed_integer wrt _TEXT
    rr mov, edx, eax
    cwde
    rr cmp, eax, edx
    je short store_i16
    mov ax, 0x8000

store_i16:
    mov word es:[esi], ax
    lea ebx, [top_real]
    pop dword [ebx + 6]
    pop dword [ebx + 4]
    pop dword [ebx]
    jmp near emulate_x87_instruction wrt _TEXT

op_fistp_m16int:
    lea eax, [top_real]
    mov dx, word ds:[ebp + env_control]
    and dx, strict word 0xc00
    call round_to_integer wrt _TEXT
    lea eax, [top_real]
    call pack_signed_integer wrt _TEXT
    rr mov, edx, eax
    cwde
    rr cmp, eax, edx
    je short store_i16_pop
    mov ax, 0x8000

store_i16_pop:
    mov word es:[esi], ax
    jmp near mark_top_empty wrt _TEXT

; These legacy handlers skip packed BCD transfers and handle just the
; low doubleword of the 64-bit integer formats.
skip_bcd_load:
    jmp near emulate_x87_instruction wrt _TEXT

load_integer_low_dword:
    push_top
    mov eax, dword es:[esi]
    lea edx, [top_real]
    call extend_unsigned_integer wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

pop_without_bcd_store:
    jmp near mark_top_empty wrt _TEXT

store_integer_low_dword:
    lea eax, [top_real]
    mov dx, word ds:[ebp + env_control]
    and dx, strict word 0xc00
    call round_to_integer wrt _TEXT
    lea eax, [top_real]
    call pack_unsigned_integer wrt _TEXT
    mov dword es:[esi], eax
    jmp near mark_top_empty wrt _TEXT

; Register forms use top_real for ST(0) and other_real for ST(i).
skip_register_operation:
    jmp near emulate_x87_instruction wrt _TEXT

dispatch_fnop:
    jmp dword cs:[ebx*4 + fnop_dispatch wrt _TEXT]

fnop_dispatch:
    handlers op_fnop, skip_register_operation, skip_register_operation, skip_register_operation
    handlers skip_register_operation, skip_register_operation, skip_register_operation, skip_register_operation

op_fnop:
    jmp near emulate_x87_instruction wrt _TEXT

op_fadd_st0_sti:
    binary_op add_extended, top_real, other_real, top_real

op_fmul_st0_sti:
    binary_op multiply_extended, top_real, other_real, top_real

op_fcom_sti:
    lea eax, [top_real]
    lea edx, [other_real]
    call compare_extended wrt _TEXT
    jmp near update_condition_flags wrt _TEXT

op_fcomp_sti:
    lea eax, [top_real]
    lea edx, [other_real]
    call compare_extended wrt _TEXT
    jmp near update_flags_and_pop wrt _TEXT

op_fsub_st0_sti:
    binary_op subtract_extended, top_real, other_real, top_real

op_fsubr_st0_sti:
    binary_op subtract_extended, other_real, top_real, top_real

op_fdiv_st0_sti:
    binary_op divide_extended, top_real, other_real, top_real

op_fdivr_st0_sti:
    binary_op divide_extended, other_real, top_real, top_real

op_fld_sti:
    push_top
    mov eax, dword [other_real]
    mov dword [top_real], eax
    mov eax, dword [esi + ebp + reg_high]
    mov dword [edi + ebp + reg_high], eax
    mov ax, word [esi + ebp + reg_exponent]
    mov word [edi + ebp + reg_exponent], ax
    jmp near emulate_x87_instruction wrt _TEXT

op_fxch_sti:
    lea ebx, [top_real]
    lea esi, [other_real]
    mov eax, dword [esi]
    xchg dword [ebx], eax
    mov dword [esi], eax
    mov eax, dword [esi + 4]
    xchg dword [ebx + 4], eax
    mov dword [esi + 4], eax
    mov ax, word [esi + 8]
    xchg word [ebx + 8], ax
    mov word [esi + 8], ax
    jmp near emulate_x87_instruction wrt _TEXT

dispatch_sign_test:
    jmp dword cs:[ebx*4 + sign_test_dispatch wrt _TEXT]

sign_test_dispatch:
    handlers op_fchs, op_fabs, skip_register_operation, skip_register_operation
    handlers op_ftst, op_fxam, skip_register_operation, skip_register_operation

op_fchs:
    lea eax, [top_real]
    xor byte [eax + 9], 0x80
    jmp near emulate_x87_instruction wrt _TEXT

op_fabs:
    lea eax, [top_real]
    and byte [eax + 9], 0x7f
    jmp near emulate_x87_instruction wrt _TEXT

op_ftst:
    mov eax, cs:[positive_zero wrt _TEXT]
    mov dword ds:[extra_real], eax
    mov eax, cs:[positive_zero + 4 wrt _TEXT]
    mov dword ds:[extra_real + 4], eax
    mov ax, cs:[positive_zero + 8 wrt _TEXT]
    mov word ds:[extra_real + 8], ax
    lea eax, [top_real]
    lea edx, [extra_real]
    call compare_extended wrt _TEXT
    jmp near update_condition_flags wrt _TEXT

op_fxam:
    lea eax, [top_real]
    call classify_x87 wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

dispatch_constant:
    jmp dword cs:[ebx*4 + constant_dispatch wrt _TEXT]

constant_dispatch:
    handlers op_fld1, op_fldl2t, op_fldl2e, op_fldpi
    handlers op_fldlg2, op_fldln2, op_fldz, skip_register_operation

op_fld1:
    push_top
    lea esi, [top_real]
    rr sub, eax, eax
    mov dword [esi], eax
    mov dword [esi + 4], 0x80000000
    mov word [esi + 8], 0x3fff
    jmp near emulate_x87_instruction wrt _TEXT

op_fldl2t:
    push_top
    lea esi, [top_real]
    mov dword [esi], 0xcd1b8afe
    mov dword [esi + 4], 0xd49a784b
    mov word [esi + 8], 0x4000
    jmp near emulate_x87_instruction wrt _TEXT

op_fldl2e:
    push_top
    lea esi, [top_real]
    mov dword [esi], 0x5c17f0bc
    mov dword [esi + 4], 0xb8aa3b29
    mov word [esi + 8], 0x3fff
    jmp near emulate_x87_instruction wrt _TEXT

op_fldpi:
    push_top
    lea esi, [top_real]
    mov dword [esi], 0x2168c235
    mov dword [esi + 4], 0xc900daa2
    mov word [esi + 8], 0x4000
    jmp near emulate_x87_instruction wrt _TEXT

op_fldlg2:
    push_top
    lea esi, [top_real]
    mov dword [esi], 0xfbcff799
    mov dword [esi + 4], 0x9a209a84
    mov word [esi + 8], 0x3ffd
    jmp near emulate_x87_instruction wrt _TEXT

op_fldln2:
    push_top
    lea esi, [top_real]
    mov dword [esi], 0xd1cf79ac
    mov dword [esi + 4], 0xb17217f7
    mov word [esi + 8], 0x3ffe
    jmp near emulate_x87_instruction wrt _TEXT

op_fldz:
    push_top
    lea esi, [top_real]
    rr sub, eax, eax
    mov dword [esi], eax
    mov dword [esi + 4], eax
    mov word [esi + 8], ax
    mov bx, word cs:[edi + tag_clear wrt _TEXT]
    and word ds:[ebp + env_tag], bx
    mov bx, word cs:[edi + tag_zero wrt _TEXT]
    or word ds:[ebp + env_tag], bx
    jmp near emulate_x87_instruction wrt _TEXT

dispatch_d9_stack:
    jmp dword cs:[ebx*4 + d9_stack_dispatch wrt _TEXT]

d9_stack_dispatch:
    handlers op_f2xm1, op_fyl2x, op_fptan, op_fpatan
    handlers op_fxtract, op_fprem1, op_fdecstp, op_fincstp

op_f2xm1:
    lea eax, [top_real]
    call exp2_minus_one wrt _TEXT
    jmp dword ds:[ebp + continuation]

op_fyl2x:
    lea eax, [top_real]
    pop_top
    lea edx, [top_real]
    call log2_multiply wrt _TEXT
    jmp dword ds:[ebp + continuation]

op_fptan:
    lea eax, [top_real]
    call tangent_extended wrt _TEXT
    push_top
    lea esi, [top_real]
    rr sub, eax, eax
    mov dword [esi], eax
    mov dword [esi + 4], 0x80000000
    mov word [esi + 8], 0x3fff
    jmp near emulate_x87_instruction wrt _TEXT

op_fdecstp:
    movzx edi, word cs:[edi + previous_top wrt _TEXT]
    mov bx, word cs:[edi + top_bits wrt _TEXT]
    and word ds:[ebp + env_status], 0xc7ff
    or word ds:[ebp + env_status], bx
    jmp near emulate_x87_instruction wrt _TEXT

op_fincstp:
    movzx edi, word cs:[edi + next_top wrt _TEXT]
    mov bx, word cs:[edi + top_bits wrt _TEXT]
    and word ds:[ebp + env_status], 0xc7ff
    or word ds:[ebp + env_status], bx
    jmp near emulate_x87_instruction wrt _TEXT

dispatch_d9_math:
    jmp dword cs:[ebx*4 + d9_math_dispatch wrt _TEXT]

d9_math_dispatch:
    handlers op_fprem, op_fyl2xp1, op_fsqrt, op_fsincos
    handlers op_frndint, op_fscale, op_fsin, op_fcos

op_fprem:
    lea eax, [top_real]
    lea edx, [other_real]
    call partial_remainder wrt _TEXT
    and eax, 7
    mov dx, word ds:[ebp + env_status]
    and dx, strict word 0xb8ff
    or dh, byte cs:[eax + quotient_status wrt _TEXT]
    mov word ds:[ebp + env_status], dx
    jmp dword ds:[ebp + continuation]

op_fyl2xp1:
    lea eax, [top_real]
    pop_top
    lea edx, [top_real]
    call log2_one_plus wrt _TEXT
    jmp dword ds:[ebp + continuation]

op_fsqrt:
    lea eax, [top_real]
    call square_root_extended wrt _TEXT
    jmp dword ds:[ebp + continuation]

op_fsincos:
    lea ebx, [top_real]
    push dword [ebx]
    push dword [ebx + 4]
    push dword [ebx + 6]
    lea eax, [top_real]
    call sine_extended wrt _TEXT
    push_top
    lea ebx, [top_real]
    pop dword [ebx + 6]
    pop dword [ebx + 4]
    pop dword [ebx]
    lea eax, [top_real]
    call cosine_extended wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

op_fsin:
    lea eax, [top_real]
    call sine_extended wrt _TEXT
    jmp dword ds:[ebp + continuation]

op_fcos:
    lea eax, [top_real]
    call cosine_extended wrt _TEXT
    jmp dword ds:[ebp + continuation]

dispatch_fucompp:
    jmp dword cs:[ebx*4 + fucompp_dispatch wrt _TEXT]

fucompp_dispatch:
    handlers skip_register_operation, op_fucompp, skip_register_operation, skip_register_operation
    handlers skip_register_operation, skip_register_operation, skip_register_operation, skip_register_operation

op_fucompp:
    mov eax, dword [top_real]
    mov dword ds:[extra_real], eax
    mov eax, dword [edi + ebp + reg_high]
    mov dword ds:[extra_real + 4], eax
    mov ax, word [edi + ebp + reg_exponent]
    mov word ds:[extra_real + 8], ax
    pop_top
    lea eax, [extra_real]
    lea edx, [top_real]
    call compare_extended wrt _TEXT
    jmp near update_flags_and_pop wrt _TEXT

dispatch_fpu_control:
    jmp dword cs:[ebx*4 + fpu_control_dispatch wrt _TEXT]

fpu_control_dispatch:
    handlers skip_register_operation, skip_register_operation, op_fnclex, reset_emulator
    handlers skip_register_operation, skip_register_operation, skip_register_operation, skip_register_operation

op_fnclex:
    and word ds:[ebp + env_status], 0x7f00
    jmp near emulate_x87_instruction wrt _TEXT

reset_emulator:
    mov word ds:[ebp + env_control], 0x33f
    mov word ds:[ebp + env_status], 0
    mov word ds:[ebp + env_tag], 0xffff
    lea edx, [emulate_x87_instruction wrt _TEXT]
    mov dword ds:[ebp + continuation], edx
    rr sub, edi, edi
    jmp near emulate_x87_instruction wrt _TEXT

op_fadd_sti_st0:
    binary_op add_extended, other_real, top_real, other_real

op_fmul_sti_st0:
    binary_op multiply_extended, other_real, top_real, other_real

op_fsubr_sti_st0:
    binary_op subtract_extended, top_real, other_real, other_real

op_fsub_sti_st0:
    binary_op subtract_extended, other_real, top_real, other_real

op_fdivr_sti_st0:
    binary_op divide_extended, top_real, other_real, other_real

op_fdiv_sti_st0:
    binary_op divide_extended, other_real, top_real, other_real

op_ffree_sti:
    mov bx, word cs:[esi + tag_clear wrt _TEXT]
    and word ds:[ebp + env_tag], bx
    mov bx, word cs:[esi + tag_empty wrt _TEXT]
    or word ds:[ebp + env_tag], bx
    jmp near emulate_x87_instruction wrt _TEXT

op_fst_sti:
    mov eax, dword [top_real]
    mov dword [other_real], eax
    mov eax, dword [edi + ebp + reg_high]
    mov dword [esi + ebp + reg_high], eax
    mov ax, word [edi + ebp + reg_exponent]
    mov word [esi + ebp + reg_exponent], ax
    mov bx, word cs:[esi + tag_clear wrt _TEXT]
    and word ds:[ebp + env_tag], bx
    jmp near emulate_x87_instruction wrt _TEXT

op_fucom_sti:
    lea eax, [top_real]
    lea edx, [other_real]
    call compare_extended wrt _TEXT
    jmp near update_condition_flags wrt _TEXT

op_fucomp_sti:
    lea eax, [top_real]
    lea edx, [other_real]
    call compare_extended wrt _TEXT
    jmp near update_flags_and_pop wrt _TEXT

op_fstp_sti:
    mov eax, dword [top_real]
    mov dword [other_real], eax
    mov eax, dword [edi + ebp + reg_high]
    mov dword [esi + ebp + reg_high], eax
    mov ax, word [edi + ebp + reg_exponent]
    mov word [esi + ebp + reg_exponent], ax
    mov bx, word cs:[esi + tag_clear wrt _TEXT]
    and word ds:[ebp + env_tag], bx
    jmp near mark_top_empty wrt _TEXT

op_faddp:
    binary_op add_extended, other_real, top_real, other_real, pop

op_fmulp:
    binary_op multiply_extended, other_real, top_real, other_real, pop

dispatch_fcompp:
    jmp dword cs:[ebx*4 + fcompp_dispatch wrt _TEXT]

fcompp_dispatch:
    handlers skip_register_operation, op_fcompp, skip_register_operation, skip_register_operation
    handlers skip_register_operation, skip_register_operation, skip_register_operation, skip_register_operation

op_fcompp:
    mov eax, dword [top_real]
    mov dword ds:[extra_real], eax
    mov eax, dword [edi + ebp + reg_high]
    mov dword ds:[extra_real + 4], eax
    mov ax, word [edi + ebp + reg_exponent]
    mov word ds:[extra_real + 8], ax
    pop_top
    lea eax, [extra_real]
    lea edx, [top_real]
    call compare_extended wrt _TEXT
    jmp near update_flags_and_pop wrt _TEXT

op_fsubrp:
    binary_op subtract_extended, top_real, other_real, other_real, pop

op_fsubp:
    binary_op subtract_extended, other_real, top_real, other_real, pop

op_fdivrp:
    binary_op divide_extended, top_real, other_real, other_real, pop

op_fdivp:
    binary_op divide_extended, other_real, top_real, other_real, pop

dispatch_fnstsw:
    jmp dword cs:[ebx*4 + fnstsw_dispatch wrt _TEXT]

fnstsw_dispatch:
    handlers op_fnstsw_ax, skip_register_operation, skip_register_operation, skip_register_operation
    handlers skip_register_operation, skip_register_operation, skip_register_operation, skip_register_operation

op_fpatan:
    lea edx, [top_real]
    pop_top
    lea eax, [top_real]
    rr mov, ebx, eax
    call arctangent wrt _TEXT
    jmp dword ds:[ebp + continuation]

op_fxtract:
    lea esi, [top_real]
    push_top
    lea ebx, [top_real]
    mov eax, dword [esi]
    mov dword [ebx], eax
    mov eax, dword [esi + 4]
    mov dword [ebx + 4], eax
    mov ax, word [esi + 8]
    rr mov, dx, ax
    and dx, strict word 0x8000
    or dx, strict word 0x3fff
    mov word [ebx + 8], dx
    and ax, 0x7fff
    sub ax, 0x3fff
    cwde
    rr mov, edx, esi
    call pack_signed_integer wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

op_fprem1:
    lea eax, [top_real]
    lea edx, [other_real]
    call partial_remainder wrt _TEXT
    and eax, 7
    mov dx, word ds:[ebp + env_status]
    and dx, strict word 0xb8ff
    or dh, byte cs:[eax + quotient_status wrt _TEXT]
    mov word ds:[ebp + env_status], dx
    jmp dword ds:[ebp + continuation]

op_frndint:
    lea eax, [top_real]
    mov dx, word ds:[ebp + env_control]
    and dx, strict word 0xc00
    call round_to_integer wrt _TEXT
    jmp near emulate_x87_instruction wrt _TEXT

; Apply the signed scale factor to the exponent, retaining the sign
; and saturating at zero or the maximum exponent.
op_fscale:
    rr mov, esi, edi
    movzx edi, word cs:[edi + next_top wrt _TEXT]
    lea eax, [top_real]
    mov cx, word [eax + 8]
    call pack_signed_integer wrt _TEXT
    rr mov, edi, esi
    lea ebx, [top_real]
    rr mov, edx, eax
    cwde
    rr cmp, eax, edx
    je short adjust_exponent
    rr or, ch, ch
    jns short scale_overflow
    rr sub, dx, dx
    rr sub, cx, cx
    jmp short scale_extreme

scale_overflow:
    mov dx, 0x7fff
    mov cx, word [ebx + 8]
    and cx, strict word 0x8000

scale_extreme:
    jmp short scale_store

adjust_exponent:
    mov dx, word [ebx + 8]
    rr mov, cx, dx
    and cx, strict word 0x8000
    and dx, strict word 0x7fff
    rr add, dx, ax
    jns short scale_store
    rr or, ah, ah
    jns short scale_saturate
    rr sub, dx, dx
    rr sub, cx, cx
    jmp short scale_store

scale_saturate:
    mov dx, 0x7fff

scale_store:
    rr or, dx, cx
    mov word [ebx + 8], dx
    jmp near emulate_x87_instruction wrt _TEXT

op_fnstsw_ax:
    mov ax, word ds:[ebp + env_status]
    rr mov, ebp, esp
    mov word [ebp + 0x28], ax
    jmp near emulate_x87_instruction wrt _TEXT

; Extended arithmetic uses the explicit 64-bit significand in EDX:EAX
; and ECX:EBX, with the signs and exponents packed in ESI.
subtract_extended:
    push esi
    push ecx
    push ebx
    mov si, word [edx + 8]
    xor si, strict word 0x8000
    jmp short add_load_operands

add_extended:
    push esi
    push ecx
    push ebx
    mov si, word [edx + 8]

add_load_operands:
    mov ecx, dword [edx + 4]
    mov ebx, dword [edx]
    shl esi, 0x10
    mov si, word [eax + 8]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call add_significands wrt _TEXT
    pop ebx
    mov dword [ebx], eax
    mov dword [ebx + 4], edx
    mov word [ebx + 8], si
    pop ecx
    pop esi
    ret

add_extended_stack:
    push esi
    push ecx
    push ebx
    mov si, word [esp + 0x18]
    mov ecx, dword [esp + 0x14]
    mov ebx, dword [esp + 0x10]
    shl esi, 0x10
    mov si, word [eax + 8]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call add_significands wrt _TEXT
    pop ebx
    mov dword [ebx], eax
    mov dword [ebx + 4], edx
    mov word [ebx + 8], si
    pop ecx
    pop esi
    ret 0xc

add_significands:
    rr or, eax, eax
    jne short check_right_zero
    rr or, edx, edx
    jne short check_right_zero
    rr add, si, si
    jne short restore_left_exponent
    shr esi, 0x10
    rr mov, eax, ebx
    rr mov, edx, ecx
    rr add, esi, esi
    rr or, bx, si
    rr or, ebx, edx
    je short return_right
    shr esi, 1

return_right:
    ret

restore_left_exponent:
    rcr si, 1

check_right_zero:
    rr or, ecx, ecx
    jne short align_exponents
    rr or, ebx, ebx
    jne short align_exponents
    test esi, 0x7fff0000
    jne short align_exponents
    ret

align_exponents:
    push ebp
    push edi
    xchg ecx, esi
    rr mov, edi, ecx
    rol edi, 0x10
    sar edi, 0x10
    sar ecx, 0x10
    and edi, strict dword 0x80007fff
    and ecx, strict dword 0x80007fff
    rr mov, ebp, ecx
    rol edi, 0x10
    rol ecx, 0x10
    rr add, cx, di
    rol edi, 0x10
    rol ecx, 0x10
    rr sub, cx, di
    je short apply_operand_sign
    jae short check_exponent_gap
    rr mov, ebp, edi
    neg cx
    xchg ebx, eax
    xchg edx, esi

check_exponent_gap:
    cmp cx, 0x40
    jbe short apply_operand_sign
    rr add, ebp, ebp
    rcr bp, 1
    rr mov, eax, ebx
    rr mov, edx, esi
    rr mov, esi, ebp
    pop edi
    pop ebp
    ret

apply_operand_sign:
    mov ch, 0
    rr or, ecx, ecx
    jns short check_shift
    mov ch, 0xff
    neg esi
    neg ebx
    sbb esi, 0
    xor ebp, strict dword 0x80000000

check_shift:
    rr sub, edi, edi
    cmp cl, 0
    je short sum_aligned_operands
    push ebx
    rr sub, ebx, ebx
    cmp cl, 0x20
    jb short shift_remaining_bits
    rr or, eax, eax
    setne bl
    rr mov, edi, ebx
    rr sub, ebx, ebx
    cmp cl, 0x40
    jne short shift_whole_word
    rr or, edi, edx
    rr sub, edx, edx

shift_whole_word:
    rr mov, eax, edx
    rr sub, edx, edx

shift_remaining_bits:
    shrd ebx, eax, cl
    rr or, edi, ebx
    rr sub, ebx, ebx
    shrd eax, edx, cl
    shrd edx, ebx, cl
    pop ebx

sum_aligned_operands:
    rr add, eax, ebx
    rr adc, edx, esi
    adc ch, 0
    jns short check_sum
    cmp cl, 0x40
    jne short negate_sum
    test edi, 0x7fffffff
    setne bl
    shr ebx, 1
    adc eax, 0
    adc edx, 0
    adc ch, 0

negate_sum:
    neg edx
    neg eax
    sbb edx, 0
    mov ch, 0
    xor ebp, strict dword 0x80000000

check_sum:
    rr mov, ebx, eax
    rr or, bl, ch
    rr or, ebx, edx
    je short zero_exponent
    rr or, bp, bp
    je short restore_result_sign
    cmp ch, 0
    jne short normalize_right
    rol edi, 1
    ror edi, 1

normalize_left:
    dec bp
    je short restore_result_sign
    rr adc, eax, eax
    rr adc, edx, edx
    jae short normalize_left

normalize_right:
    inc bp
    cmp bp, strict word 0x7fff
    je near overflow_to_infinity wrt _TEXT
    stc
    rcr edx, 1
    rcr eax, 1
    jae short finish_rounding
    rr add, edi, edi
    jne short round_sum
    ror eax, 1
    rol eax, 1

round_sum:
    adc eax, 0
    adc edx, 0
    jae short finish_rounding
    rcr edx, 1
    rcr eax, 1
    inc bp
    cmp bp, strict word 0x7fff
    je near overflow_to_infinity wrt _TEXT

finish_rounding:
    jmp short restore_result_sign

zero_exponent:
    rr mov, ebp, ebx

restore_result_sign:
    rr add, ebp, ebp
    rcr bp, 1
    rr mov, esi, ebp
    pop edi
    pop ebp
    ret

overflow_to_infinity:
    mov bp, 0x7fff
    rr sub, eax, eax
    mov edx, 0x80000000
    jmp short restore_result_sign

; Return the index into compare_status for less, equal, greater or unordered.
compare_extended:
    push edi
    push esi
    mov si, word [eax + 8]
    or si, strict word 0x8000
    inc si
    jne short check_right_nan
    mov esi, dword [eax + 4]
    rr add, esi, esi
    or esi, dword [eax]
    jne short return_unordered

check_right_nan:
    mov si, word [edx + 8]
    or si, strict word 0x8000
    inc si
    jne short compare_signs
    mov esi, dword [edx + 4]
    rr add, esi, esi
    or esi, dword [edx]
    jne short return_unordered

compare_signs:
    mov esi, dword [eax + 6]
    mov edi, dword [edx + 6]
    rr xor, edi, esi
    mov edi, 0
    js short compare_opposite_signs
    mov si, word [eax + 8]
    cmp si, word [edx + 8]
    jne short compare_magnitudes
    mov edi, dword [eax + 4]
    cmp edi, dword [edx + 4]
    jne short compare_magnitudes
    mov edi, dword [eax]
    cmp edi, dword [edx]

compare_magnitudes:
    mov edi, 0
    je short return_order
    rcr eax, 1
    rr xor, esi, eax

signed_order:
    rr add, esi, esi
    sbb edi, 0
    rr add, edi, edi
    inc edi

return_order:
    rr mov, eax, edi
    pop esi
    pop edi
    ret

return_unordered:
    mov eax, 2
    pop esi
    pop edi
    ret

compare_opposite_signs:
    or edi, dword [eax]
    or edi, dword [edx]
    or edi, dword [eax + 4]
    or edi, dword [edx + 4]
    mov ax, word [eax + 8]
    shl eax, 0x10
    mov ax, word [edx + 8]
    and eax, 0x7fff7fff
    rr or, eax, edi
    mov edi, 0
    jne short signed_order
    pop esi
    pop edi
    ret

; Divide normalized significands in parts. Preserve the result pointer
; while EBX holds the low word of the divisor.
divide_extended:
    push esi
    push ecx
    push ebx
    mov si, word [edx + 8]
    mov ecx, dword [edx + 4]
    mov ebx, dword [edx]
    shl esi, 0x10
    mov si, word [eax + 8]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call divide_significands wrt _TEXT
    pop ebx
    mov dword [ebx], eax
    mov dword [ebx + 4], edx
    mov word [ebx + 8], si
    pop ecx
    pop esi
    ret

divide_significands:
    rr or, ecx, ecx
    jne short check_zero_dividend
    rr or, ebx, ebx
    jne short check_zero_dividend
    test esi, 0x7fff0000
    jne short check_zero_dividend
    rr or, eax, eax
    jne short signal_zero_divisor
    rr or, edx, edx
    jne short signal_zero_divisor
    rr mov, eax, esi
    rr add, ax, ax
    jne short signal_zero_divisor
    mov al, 1
    mov ah, 0x81
    call signal_x87_exception wrt _TEXT
    mov edx, 0xc0000000
    rr sub, eax, eax
    mov si, 0xffff
    jmp short return_special_division

signal_zero_divisor:
    mov al, 4
    mov ah, 0x83
    call signal_x87_exception wrt _TEXT
    mov edx, 0x80000000
    rr sub, eax, eax
    or si, strict word 0x7fff

return_special_division:
    ret

check_zero_dividend:
    rr or, eax, eax
    jne short unpack_division_exponents
    rr or, edx, edx
    jne short unpack_division_exponents
    rr add, si, si
    jne short restore_dividend_sign
    ret

restore_dividend_sign:
    rcr si, 1

unpack_division_exponents:
    push ebp
    rr mov, ebp, esp
    push edi
    xchg ecx, esi
    rr mov, edi, ecx
    rol edi, 0x10
    sar edi, 0x10
    sar ecx, 0x10
    and edi, strict dword 0x80007fff
    and ecx, strict dword 0x80007fff
    rol edi, 0x10
    rol ecx, 0x10
    rr add, di, cx
    rol edi, 0x10
    rol ecx, 0x10
    rr or, di, di
    jne short check_divisor_exponent

normalize_dividend:
    rr add, eax, eax
    rr adc, edx, edx
    dec di
    rr or, edx, edx
    jns short normalize_dividend

check_divisor_exponent:
    rr or, cx, cx
    jne short compute_quotient_exponent

normalize_divisor:
    rr add, ebx, ebx
    rr adc, esi, esi
    dec cx
    rr or, esi, esi
    jns short normalize_divisor

compute_quotient_exponent:
    rr sub, di, cx
    add di, strict word 0x3fff
    js short check_quotient_underflow
    cmp di, strict word 0x7fff
    jb short check_quotient_underflow
    rr mov, edi, ecx
    mov di, 0x7fff
    mov edx, 0x80000000
    rr sub, eax, eax
    jmp near restore_quotient_sign wrt _TEXT

check_quotient_underflow:
    cmp di, 0xffc0
    jge short compute_quotient
    rr sub, eax, eax
    rr sub, edx, edx
    rr sub, edi, edi
    jmp near restore_quotient_sign wrt _TEXT

compute_quotient:
    push edi
    push esi
    push ebx
    rr mov, ecx, esi
    rr mov, edi, edx
    rr mov, esi, eax
    rr sub, eax, eax
    rr cmp, ecx, edi
    ja short estimate_high_quotient
    rr sub, edx, ecx
    inc eax

estimate_high_quotient:
    push eax
    rr mov, eax, esi
    div ecx
    push eax
    xchg ebx, eax
    mul ebx
    xchg ecx, eax
    xchg ebx, edx
    mul edx
    rr add, eax, ebx
    adc edx, 0
    mov ebx, dword [ebp - 0x10]
    test byte [ebp - 0x14], 1
    je short subtract_high_product
    rr add, eax, ebx
    adc edx, dword [ebp - 0xc]

subtract_high_product:
    neg ecx
    rr sbb, esi, eax
    rr sbb, edi, edx
    je short estimate_low_quotient

correct_high_quotient:
    sub dword [ebp - 0x18], 1
    sbb dword [ebp - 0x14], 0
    rr add, ecx, ebx
    adc esi, dword [ebp - 0xc]
    adc edi, 0
    jne short correct_high_quotient

estimate_low_quotient:
    rr mov, edi, esi
    rr mov, esi, ecx
    mov ecx, dword [ebp - 0xc]
    rr cmp, ecx, edi
    ja short divide_low_word
    rr sub, edi, ecx
    add dword [ebp - 0x18], 1
    adc dword [ebp - 0x14], 0

divide_low_word:
    rr mov, edx, edi
    rr mov, eax, esi
    div ecx
    push eax
    rr or, eax, eax
    je short collect_quotient
    xchg ebx, eax
    mul ebx
    xchg ecx, eax
    xchg ebx, edx
    mul edx
    rr add, eax, ebx
    adc edx, 0
    neg ecx
    rr sbb, esi, eax
    rr sbb, edi, edx
    je short collect_quotient

correct_low_quotient:
    sub dword [ebp - 0x1c], 1
    sbb dword [ebp - 0x18], 0
    sbb dword [ebp - 0x14], 0
    add ecx, dword [ebp - 0x10]
    adc esi, dword [ebp - 0xc]
    adc edi, 0
    jne short correct_low_quotient

collect_quotient:
    pop eax
    pop edx
    pop ebx
    add esp, 8
    pop edi
    dec di
    shr ebx, 1
    jae short check_denormal_quotient
    rcr edx, 1
    rcr eax, 1
    inc edi

check_denormal_quotient:
    rr or, di, di
    jg short restore_quotient_sign
    jne short negate_quotient_exponent
    mov cl, 1
    jmp short shift_quotient

negate_quotient_exponent:
    neg di
    rr mov, cx, di

shift_quotient:
    rr sub, ebx, ebx
    shrd eax, edx, cl
    shrd edx, ebx, cl
    rr sub, di, di

restore_quotient_sign:
    rr add, edi, edi
    rcr di, 1
    rr mov, esi, edi
    pop edi
    pop ebp
    ret

; The product uses both 32-bit halves of each significand. Retain low
; product bits for the final rounding decision.
multiply_extended:
    push esi
    push ecx
    push ebx
    mov si, word [edx + 8]
    mov ecx, dword [edx + 4]
    mov ebx, dword [edx]
    shl esi, 0x10
    mov si, word [eax + 8]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call multiply_significands wrt _TEXT
    pop ebx
    mov dword [ebx], eax
    mov dword [ebx + 4], edx
    mov word [ebx + 8], si
    pop ecx
    pop esi
    ret

multiply_significands:
    rr or, eax, eax
    jne short check_zero_multiplier
    rr or, edx, edx
    jne short check_zero_multiplier
    rr add, si, si
    jne short restore_multiplicand_sign
    ret

restore_multiplicand_sign:
    rcr si, 1

check_zero_multiplier:
    rr or, ecx, ecx
    jne short unpack_product_exponents
    rr or, ebx, ebx
    jne short unpack_product_exponents
    test esi, 0x7fff0000
    jne short unpack_product_exponents
    rr sub, eax, eax
    rr sub, edx, edx
    rr sub, esi, esi
    ret

unpack_product_exponents:
    push ebp
    push edi
    xchg ecx, esi
    rr mov, edi, ecx
    rol edi, 0x10
    sar edi, 0x10
    sar ecx, 0x10
    and edi, strict dword 0x80007fff
    and ecx, strict dword 0x80007fff
    rr add, ecx, edi
    sub cx, strict word 0x3ffe
    jb short check_product_underflow
    cmp cx, strict word 0x7fff
    jb short check_product_underflow
    jmp near product_infinity wrt _TEXT

check_product_underflow:
    cmp cx, 0xffc0
    jge short multiply_words
    rr sub, eax, eax
    rr sub, edx, edx
    rr sub, ecx, ecx
    jmp short restore_product_sign
    nop
    nop
    nop

multiply_words:
    push ecx
    rr sub, ebp, ebp
    push esi
    push edx
    push eax
    mul ebx
    xchg esi, eax
    rr mov, ecx, edx
    pop edx
    mul edx
    rr mov, edi, edx
    rr add, ecx, eax
    rr adc, edi, ebp
    rr adc, ebp, ebp
    pop eax
    xchg ebx, eax
    mul ebx
    rr add, ecx, eax
    rr adc, edi, edx
    adc ebp, 0
    rr mov, eax, ebx
    pop edx
    mul edx
    rr add, eax, edi
    rr adc, edx, ebp
    rr mov, ebx, ecx
    pop ecx
    js short check_product_rounding
    rr add, ebx, ebx
    rr adc, eax, eax
    rr adc, edx, edx
    dec cx

check_product_rounding:
    rr add, ebx, ebx
    jae short check_denormal_product
    jne short round_product
    rr or, esi, esi
    setne bl
    shr ebx, 1
    jb short round_product
    rr mov, esi, eax
    shr esi, 1

round_product:
    adc eax, 0
    adc edx, 0
    jae short check_denormal_product
    rcr edx, 1
    rcr eax, 1
    inc cx
    cmp cx, strict word 0x7fff
    je near product_infinity wrt _TEXT

check_denormal_product:
    rr or, cx, cx
    jg short restore_product_sign
    jne short negate_product_exponent
    mov cl, 1
    jmp short shift_product

negate_product_exponent:
    neg cx

shift_product:
    rr sub, ebx, ebx
    shrd eax, edx, cl
    shrd edx, ebx, cl
    rr sub, cx, cx

restore_product_sign:
    rr add, ecx, ecx
    rcr cx, 1
    rr mov, esi, ecx
    pop edi
    pop ebp
    ret

product_infinity:
    mov cx, 0x7fff
    mov edx, 0x80000000
    rr sub, eax, eax
    jmp short restore_product_sign

; Convert extended values to integers. Rounding to a requested precision
; and packing a signed or unsigned integer have separate entries.
pack_integer_with_sign_flag:
    push ebx
    mov bl, 0xa0
    jmp short read_sign

floor_extended_to_int32:
    push ebx
    mov bh, byte [eax + 9]
    push ecx
    mov cx, word [eax + 8]
    and cx, strict word 0x7fff
    jne short rebase_exponent
    rr sub, eax, eax
    jmp short integer_floor_return

rebase_exponent:
    sub cx, strict word 0x3ffe
    jg short check_range
    rr add, bh, bh
    rr sbb, eax, eax
    jmp short integer_floor_return

check_range:
    cmp cx, 0x1f
    jle short extract_integer
    mov eax, 0x80000000
    jmp short integer_floor_return

extract_integer:
    rr mov, ch, bh
    mov ebx, dword [eax]
    mov eax, dword [eax + 4]
    push edx
    rr sub, edx, edx
    shld edx, eax, cl
    shl eax, cl
    rr or, ebx, eax
    rr mov, eax, edx
    pop edx
    rr add, ch, ch
    jae short integer_floor_return
    rr or, ebx, ebx
    je short negate
    inc eax

negate:
    neg eax

integer_floor_return:
    pop ecx
    pop ebx
    ret

pack_signed_integer:
    push ebx
    mov bl, 0x1f
    jmp short read_sign

pack_unsigned_integer:
    push ebx
    mov bl, 0x20

read_sign:
    mov bh, byte [eax + 9]
    shr bh, 1
    rr or, bh, bl
    push ecx
    mov cx, word [eax + 8]
    and cx, strict word 0x7fff
    sub cx, strict word 0x3ffe
    jl short return_zero
    cmp cx, 0x20
    jg short return_indefinite
    and bl, 0x3f
    rr cmp, cl, bl
    jg short return_indefinite
    rr mov, ch, bh
    mov ebx, dword [eax]
    mov eax, dword [eax + 4]
    rr add, ebx, ebx
    rcr ch, 1
    cmp cl, 0x20
    jne short shift_magnitude
    rr add, ch, ch
    jmp short round_magnitude

shift_magnitude:
    rr sub, ebx, ebx
    shld ebx, eax, cl
    shl eax, cl
    rr add, ch, ch
    rr add, eax, eax
    rr mov, eax, ebx

round_magnitude:
    mov cl, 0xff
    rcr cl, 1
    rr and, ch, cl
    rr add, ch, ch
    adc eax, 0
    rr add, ch, ch
    jae short return_integer
    neg eax

return_integer:
    pop ecx
    pop ebx
    ret

return_indefinite:
    mov eax, 0x80000000
    pop ecx
    pop ebx
    ret

return_zero:
    rr sub, eax, eax
    pop ecx
    pop ebx
    ret

; The signed entry supplies a sign bit for negative magnitudes. The
; unsigned entry always starts at the positive exponent bias.
extend_integer:
    push ebx
    rr mov, ebx, edx
    rr or, eax, eax
    jns short positive_integer
    neg eax
    mov edx, 0xbfff
    jmp short normalize_integer

positive_integer:
    pop ebx

extend_unsigned_integer:
    push ebx
    rr mov, ebx, edx
    mov edx, 0x3fff

normalize_integer:
    push ecx
    rr or, eax, eax
    je short zero_integer
    bsr ecx, eax
    rr mov, ch, cl
    mov cl, 0x1f
    rr sub, cl, ch
    shl eax, cl
    rr mov, cl, ch
    movzx ecx, ch
    rr add, ecx, edx
    rr mov, edx, eax
    jmp short store_integer

zero_integer:
    rr sub, edx, edx
    rr sub, ecx, ecx

store_integer:
    rr sub, eax, eax
    mov dword [ebx], eax
    mov dword [ebx + 4], edx
    mov word [ebx + 8], cx
    pop ecx
    pop ebx
    ret

extend_double:
    push ecx
    rr mov, ecx, edx
    shld edx, eax, 0xb
    shl eax, 0xb
    sar ecx, 0x14
    and cx, strict word 0x7ff
    je short check_denormal
    cmp cx, strict word 0x7ff
    je short special_double
    add cx, strict word 0x3c00
    jmp short set_explicit_bit

special_double:
    mov cx, 0x7fff
    test edx, 0x7fffffff
    jne short check_nan
    rr or, eax, eax

check_nan:
    je short set_explicit_bit
    push eax
    mov al, 1
    mov ah, 0x81
    call signal_x87_exception wrt _TEXT
    pop eax
    or edx, strict dword 0x40000000

set_explicit_bit:
    or edx, strict dword 0x80000000
    jmp short store_double

check_denormal:
    rr or, edx, edx
    jne short normalize_denormal
    rr or, eax, eax
    jne short normalize_denormal
    rr sub, ecx, ecx
    jmp short store_double

normalize_denormal:
    mov cx, 0x3c01
    rr or, edx, edx
    jne short normalize_significand
    xchg edx, eax
    sub cx, 0x20

normalize_significand:
    rr or, edx, edx
    js short store_double
    rr add, eax, eax
    rr adc, edx, edx
    dec cx
    jmp short normalize_significand

store_double:
    mov dword [ebx], eax
    mov dword [ebx + 4], edx
    rr add, ecx, ecx
    rcr cx, 1
    mov word [ebx + 8], cx
    pop ecx
    ret

pack_single:
    push edx
    push ecx
    push ebx
    rr mov, ebx, eax
    mov edx, 0xffffff00
    mov eax, dword [ebx + 4]
    rr mov, ecx, eax
    shl ecx, 0x19
    mov cx, word [ebx + 8]
    jae short apply_single_mask
    jne short round_single_up
    cmp dword [ebx], 0
    jne short round_single_up
    rr add, edx, edx

round_single_up:
    add eax, 0x100
    jae short apply_single_mask
    mov eax, 0x80000000
    inc cx

apply_single_mask:
    rr and, eax, edx
    rr mov, ebx, ecx
    and cx, strict word 0x7fff
    je short return_single
    cmp cx, strict word 0x7fff
    jne short rebase_single_exponent
    rr add, eax, eax
    shr eax, 8
    or eax, 0xff000000
    rr add, bx, bx
    rcr eax, 1
    jmp short return_single

rebase_single_exponent:
    add cx, strict word 0xc080
    jns short check_single_overflow
    rr sub, eax, eax
    jmp short return_single

check_single_overflow:
    cmp cx, strict word 0xff
    jl short assemble_finite_single
    mov eax, 0xff000000
    rr add, bx, bx
    rcr eax, 1
    jmp short return_single

assemble_finite_single:
    rr add, eax, eax
    shrd eax, ecx, 8
    rr add, bx, bx
    rcr eax, 1

return_single:
    pop ebx
    pop ecx
    pop edx
    ret

pack_double:
    push ecx
    push ebx
    push esi
    mov cx, word [eax + 8]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    mov esi, 0xfffff800
    rr mov, ebx, eax
    shl ebx, 0x16
    jae short apply_double_mask
    jne short round_double_up
    rr add, esi, esi

round_double_up:
    add eax, 0x800
    adc edx, 0
    jae short apply_double_mask
    mov edx, 0x80000000
    inc cx

apply_double_mask:
    rr and, eax, esi
    rr mov, ebx, ecx
    and cx, strict word 0x7fff
    add cx, strict word 0xc400
    cmp cx, strict word 0x7ff
    jae short check_double_range
    rr or, cx, cx
    jne short assemble_normal_double
    shrd eax, edx, 0xc
    rr add, edx, edx
    shr edx, 0xc
    jmp short apply_double_sign

assemble_normal_double:
    shrd eax, edx, 0xb
    rr add, edx, edx
    shrd edx, ecx, 0xb

apply_double_sign:
    rr add, bx, bx
    rcr edx, 1
    jmp short return_double

check_double_range:
    cmp cx, strict word 0xc400
    jb short assemble_special_double
    cmp cx, 0xffcc
    jl short underflow_to_zero
    sub cx, 0xc
    neg cx
    cmp cl, 0x20
    jb short shift_denormal_double
    sub cl, 0x20
    rr mov, esi, eax
    rr mov, eax, edx
    rr sub, edx, edx

shift_denormal_double:
    shrd esi, eax, cl
    shrd eax, edx, cl
    shr edx, cl
    rr add, esi, esi
    adc eax, 0
    adc edx, 0
    jmp short finish_underflow

underflow_to_zero:
    rr sub, eax, eax
    rr sub, edx, edx

finish_underflow:
    jmp short return_double

assemble_special_double:
    shrd eax, edx, 0xb
    rr add, edx, edx
    shr edx, 0xb
    rr add, bx, bx
    rcr edx, 1
    or edx, strict dword 0x7ff00000
    cmp cx, strict word 0x43ff
    je short return_double
    push eax
    mov al, 8
    mov ah, 0x84
    call signal_x87_exception wrt _TEXT
    pop eax

return_double:
    pop esi
    pop ebx
    pop ecx
    ret

extend_single:
    push ecx
    push ebx
    rr mov, ebx, edx
    rr sub, edx, edx
    rr mov, ecx, eax
    sar ecx, 0x17
    and cx, strict word 0xff
    je short extend_single_store
    shl eax, 8
    cmp cl, 0xff
    je short special
    add cx, strict word 0x3f80
    jmp short merge_sign

special:
    mov ch, 0xff
    and eax, 0x7fffffff
    je short merge_sign
    or eax, 0x40000000

merge_sign:
    rr add, ecx, ecx
    rcr cx, 1
    or eax, 0x80000000

extend_single_store:
    mov dword [ebx], edx
    mov dword [ebx + 4], eax
    mov word [ebx + 8], cx
    pop ebx
    pop ecx
    ret

; Discarded-bit masks indexed by the distance from the binary point.
fraction_masks:
%assign count 31
%rep 32
    dd (1 << count) - 1
    %assign count count - 1
%endrep

round_to_integer:
    push edi
    rr mov, edi, eax
    rr sub, ebx, ebx
    mov bx, word [edi + 8]
    cmp dx, strict word 0x400
    je short check_directed_rounding
    cmp dx, strict word 0x800

check_directed_rounding:
    jne short check_truncation
    rr or, bh, bh
    jns short check_truncation
    xor dx, strict word 0xc00

check_truncation:
    cmp dx, strict word 0xc00
    jne short measure_integer_bits
    mov dx, 0x400

measure_integer_bits:
    and bx, strict word 0x7fff
    sub bx, strict word 0x403f
    jl short round_low_dword
    pop edi
    ret

round_low_dword:
    mov ecx, dword [edi]
    add bx, 0x20
    jl short round_high_dword
    mov eax, dword cs:[ebx*4 + fraction_masks wrt _TEXT]
    rr and, ecx, eax
    xor dword [edi], ecx
    inc eax
    cmp dx, strict word 0x400
    je short return_low_round
    cmp dx, 0
    jne short check_low_fraction
    rr add, ecx, ecx
    rr cmp, eax, ecx
    ja near return_low_round wrt _TEXT
    jne short check_low_fraction
    rol eax, 1
    jae short test_low_even_bit
    test dword [edi + 4], eax
    jmp short check_even_bit

test_low_even_bit:
    test dword [edi], eax

check_even_bit:
    je near return_low_round wrt _TEXT
    ror eax, 1

check_low_fraction:
    rr or, ecx, ecx
    je short return_low_round
    add dword [edi], eax
    adc dword [edi + 4], 0
    jae short return_low_round
    rcr dword [edi + 4], 1
    inc word [edi + 8]

return_low_round:
    pop edi
    ret

round_high_dword:
    push esi
    mov dword [edi], 0
    mov esi, dword [edi + 4]
    add bx, 0x20
    jl short round_below_one
    mov eax, dword cs:[ebx*4 + fraction_masks wrt _TEXT]
    rr and, esi, eax
    xor dword [edi + 4], esi
    inc eax
    cmp dx, strict word 0x400
    je short return_high_round
    cmp dx, 0
    jne short check_high_fraction
    rol ecx, 1
    rr adc, esi, esi
    rr cmp, eax, esi
    ja near return_high_round wrt _TEXT
    jne short check_high_fraction
    rr or, ecx, ecx
    jne near increment_high wrt _TEXT
    rr add, eax, eax
    jb short check_high_even_bit
    test dword [edi + 4], eax

check_high_even_bit:
    je near return_high_round wrt _TEXT
    shr eax, 1

check_high_fraction:
    rr or, ecx, esi
    je short return_high_round

increment_high:
    add dword [edi + 4], eax
    jae short return_high_round
    rcr dword [edi + 4], 1
    inc word [edi + 8]

return_high_round:
    pop esi
    pop edi
    ret

round_below_one:
    cmp dx, strict word 0x400
    je short round_integer_store_zero
    cmp dx, 0
    jne short store_one
    inc bx
    jne near round_integer_store_zero wrt _TEXT
    cmp esi, strict dword 0x80000000
    jne short store_one
    rr or, ecx, ecx
    je near round_integer_store_zero wrt _TEXT

store_one:
    mov dword [edi + 4], 0x80000000
    or word [edi + 8], strict word 0x3fff
    pop esi
    pop edi
    ret

round_integer_store_zero:
    rr sub, eax, eax
    mov dword [edi + 4], eax
    mov word [edi + 8], ax
    pop esi
    pop edi
    ret

; Explicit significand and sign/exponent word preserve all 80 bits.
%macro real80 2
    dq %1
    dw %2
%endmacro

; Coefficients for the reduced arctangent polynomial, highest degree first.
atan_coefficients:
    real80 0xb5d1c7e4c0e6184e, 0x3ffa
    real80 0x84c69b0808010b29, 0xbffb
    real80 0x9d46022e6cc5261a, 0x3ffb
    real80 0xba2bb99d0a6b982a, 0xbffb
    real80 0xe38e2727952b0171, 0x3ffb
    real80 0x92492472dd9c68fc, 0xbffc
    real80 0xcccccccc94ebadc1, 0x3ffc
    real80 0xaaaaaaaaaa9781f2, 0xbffd
    real80 0x8000000000000000, 0x3fff

arctangent:
    push edi
    push esi
    push ecx
    rr mov, edi, eax
    mov cx, word [edi + 8]
    shl cx, 1
    jne short check_denominator
    test byte [edx + 9], 0x80
    je short atan_store_zero
    mov word [ebx + 8], 0x4000
    mov dword [ebx + 4], 0xc90fdaa2
    mov dword [ebx], 0x2168c235
    jmp short finish_zero_input

atan_store_zero:
    mov word [ebx + 8], 0
    mov dword [ebx + 4], 0
    mov dword [ebx], 0

finish_zero_input:
    jmp short restore_registers

check_denominator:
    mov cx, word [edx + 8]
    shl cx, 1
    jne short divide_operands
    mov ax, word [edi + 8]
    and ax, 0x8000
    or ax, 0x3fff
    mov word [ebx + 8], ax
    mov dword [ebx + 4], 0xc90fdaa2
    mov dword [ebx], 0x2168c235
    jmp short restore_registers

divide_operands:
    mov ch, byte [edi + 9]
    call divide_extended wrt _TEXT
    rr mov, eax, ebx
    call reduced_arctangent wrt _TEXT
    mov dl, byte [ebx + 9]
    rr or, ch, ch
    js short adjust_negative_input
    rr or, dl, dl
    jns short finish_positive_input
    rr mov, eax, ebx
    push 0x4000
    push 0xc90fdaa2
    push 0x2168c235
    call add_extended_stack wrt _TEXT

finish_positive_input:
    jmp short restore_registers

adjust_negative_input:
    rr or, dl, dl
    jle short restore_registers
    rr mov, eax, ebx
    push 0xc000
    push 0xc90fdaa2
    push 0x2168c235
    call add_extended_stack wrt _TEXT

restore_registers:
    pop ecx
    pop esi
    pop edi
    ret

reduced_arctangent:
    push edi
    push esi
    push ecx
    rr mov, edi, eax
    mov ch, 0
    mov cl, byte [edi + 9]
    and byte [edi + 9], 0x7f
    cmp word [edi + 8], strict word 0x3fff
    jne short reduce_ratio
    cmp dword [edi + 4], strict dword 0x80000000
    jne short reduce_ratio
    cmp dword [edi], 0
    jne short reduce_ratio
    mov dword [edi], 0x2168c235
    mov dword [edi + 4], 0xc90fdaa2
    mov ax, 0x3ffe
    and cl, 0x80
    rr or, ah, cl
    mov word [edi + 8], ax
    pop ecx
    pop esi
    pop edi
    ret

reduce_ratio:
    push edx
    push ebx
    cmp word [edi + 8], strict word 0x3fff
    jl short compare_threshold
    push ecx
    mov si, word [edi + 8]
    mov ecx, dword [edi + 4]
    mov ebx, dword [edi]
    shl esi, 0x10
    mov si, 0x3fff
    mov edx, 0x80000000
    mov eax, 0
    call divide_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    pop ecx
    mov ch, 2

compare_threshold:
    mov ax, word [edi + 8]
    cmp ax, 0x3ffd
    jne short check_transform
    mov eax, dword [edi + 4]
    cmp eax, 0x8930a2f4
    jne short check_transform
    mov eax, dword [edi]
    cmp eax, 0xf66ab09b

check_transform:
    jbe short evaluate
    push ecx
    mov ebx, 0xc265539e
    mov ecx, 0xddb3d742
    mov esi, 0x3fff0000
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    call add_significands wrt _TEXT
    push eax
    push edx
    push esi
    mov ebx, 0xc265539e
    mov ecx, 0xddb3d742
    mov esi, 0x3fff0000
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    call multiply_significands wrt _TEXT
    rr sub, ebx, ebx
    mov ecx, 0x80000000
    rol esi, 0x10
    mov si, 0xbfff
    rol esi, 0x10
    call add_significands wrt _TEXT
    pop ebx
    shl ebx, 0x10
    rr mov, bx, si
    rr mov, esi, ebx
    pop ecx
    pop ebx
    call divide_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    pop ecx
    or ch, 1

evaluate:
    rr mov, eax, edi
    lea edx, [atan_coefficients wrt _TEXT]
    mov ebx, 8
    call evaluate_odd_polynomial wrt _TEXT
    shr ch, 1
    jae short correct_reciprocal
    rr mov, eax, edi
    push 0x3ffe
    push 0x860a91c1
    push 0x6b9b2c23
    rr mov, ebx, edi
    call add_extended_stack wrt _TEXT

correct_reciprocal:
    shr ch, 1
    jae short reduced_atan_restore_sign
    push 0xbfff
    push 0xc90fdaa2
    push 0x2168c235
    rr mov, eax, edi
    rr mov, ebx, edi
    call add_extended_stack wrt _TEXT
    xor byte [ebx + 9], 0x80

reduced_atan_restore_sign:
    cmp cl, 0
    jns short reduced_atan_return
    xor byte [edi + 9], 0x80

reduced_atan_return:
    pop ebx
    pop edx
    pop ecx
    pop esi
    pop edi
    ret

; Accumulate quotient bits while reducing the dividend. The caller uses
; the low three bits to set C0, C1 and C3.
partial_remainder:
    cmp word [eax + 8], 0
    jne short check_divisor_zero
    cmp dword [eax + 4], 0
    jne short check_divisor_zero
    cmp dword [eax], 0
    jne short check_divisor_zero
    rr sub, eax, eax
    ret

check_divisor_zero:
    cmp word [edx + 8], 0
    jne short remainder_load_operands
    cmp dword [edx + 4], 0
    jne short remainder_load_operands
    cmp dword [edx], 0
    jne short remainder_load_operands
    rr sub, edx, edx
    mov dword [eax], edx
    mov dword [eax + 4], edx
    mov word [eax + 8], dx
    rr sub, eax, eax
    ret

remainder_load_operands:
    push ebp
    push esi
    push edi
    push edx
    push ecx
    push ebx
    push eax
    mov si, word [eax + 8]
    mov di, word [edx + 8]
    mov ecx, dword [edx + 4]
    mov ebx, dword [edx]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call reduce_significands wrt _TEXT
    pop ecx
    mov dword [ecx], eax
    mov dword [ecx + 4], edx
    mov word [ecx + 8], si
    rr mov, eax, edi
    pop ebx
    pop ecx
    pop edx
    pop edi
    pop esi
    pop ebp
    ret

reduce_significands:
    push esi
    push edi
    and esi, strict dword 0x7fff
    and edi, strict dword 0x7fff
    rr sub, esi, edi
    jl short dividend_exponent_smaller
    rr sub, edi, edi

compare_significands:
    rr cmp, ecx, edx
    jne short check_subtraction
    rr cmp, ebx, eax
    je near subtract_divisor wrt _TEXT

check_subtraction:
    jae short accumulate_quotient_bit

subtract_divisor:
    rr sub, eax, ebx
    rr sbb, edx, ecx
    stc

accumulate_quotient_bit:
    rr adc, edi, edi
    dec esi
    jl near check_zero_remainder wrt _TEXT
    rr add, eax, eax
    rr adc, edx, edx
    jb short subtract_divisor
    rr or, edx, edx
    js short compare_significands
    jmp short accumulate_quotient_bit

check_zero_remainder:
    rr sub, esi, esi
    rr or, eax, eax
    jne short normalize_remainder
    rr or, edx, edx
    jne short normalize_remainder
    jmp short finish_normalization

normalize_remainder:
    rr or, edx, edx
    js short restore_exponent
    rr adc, eax, eax
    rr adc, edx, edx
    dec esi
    jmp short normalize_remainder

restore_exponent:
    pop ecx
    push ecx
    and ecx, strict dword 0x7fff
    rr add, esi, ecx

finish_normalization:
    jmp short remainder_restore_sign

dividend_exponent_smaller:
    rr add, esi, edi
    rr sub, edi, edi

remainder_restore_sign:
    pop ecx
    pop ebx
    and ebx, strict dword 0x8000
    rr or, esi, ebx
    rr or, edx, edx
    jne short sign_quotient
    rr sub, esi, esi

sign_quotient:
    rr xor, bx, cx
    jns short return_quotient
    neg edi

return_quotient:
    ret

; Inspect the physical tag, exponent and explicit integer bit for FXAM.
classify_x87:
    push ebx
    push edx
    rr mov, ebx, eax
    mov ax, word cs:[edi + tag_empty wrt _TEXT]
    rr mov, edx, eax
    and ax, word ds:[ebp + 8]
    rr cmp, ax, dx
    jne short classify_nonempty
    mov al, 0x41
    mov dh, 0
    jmp short update_status

classify_nonempty:
    not edx
    and word ds:[ebp + 8], dx
    mov ax, word [ebx + 8]
    rr mov, edx, eax
    and dh, 0x80
    rol dh, 1
    shl dh, 1
    and ax, 0x7fff
    jne short check_special_exponent
    mov eax, dword [ebx + 4]
    or eax, dword [ebx]
    mov al, 0x44
    jne short finish_zero
    mov ax, word cs:[edi + tag_zero wrt _TEXT]
    or word ds:[ebp + 8], ax
    mov al, 0x40

finish_zero:
    jmp short update_status

check_special_exponent:
    cmp ax, 0x7fff
    jne short check_explicit_bit
    mov ax, word cs:[edi + tag_special wrt _TEXT]
    or word ds:[ebp + 8], ax
    cmp dword [ebx], 0
    jne short select_nan_or_infinity
    mov eax, dword [ebx + 4]
    cmp eax, 0x80000000

select_nan_or_infinity:
    mov al, 1
    jne short finish_special
    mov al, 5

finish_special:
    jmp short update_status

check_explicit_bit:
    test byte [ebx + 7], 0x80
    mov al, 4
    jne short update_status
    mov ax, word cs:[edi + tag_special wrt _TEXT]
    or word ds:[ebp + 8], ax
    mov al, 0x44

update_status:
    rr or, al, dh
    mov dx, word ds:[ebp + 4]
    and dx, strict word 0xb8ff
    rr or, dh, al
    mov word ds:[ebp + 4], dx
    pop edx
    pop ebx
    ret
    nop

; The reduced logarithm uses separate denominator and numerator polynomials.
log_denominator:
    real80 0xca20ad9ab5e946e9, 0xbffe
    real80 0x83125100b57f6509, 0x4003
    real80 0x803ff8959dacd228, 0xc005

log_numerator:
    real80 0x8000000000000000, 0x3fff
    real80 0x8eac025b3e7076bb, 0xc004
    real80 0x9c041fd0a933ef60, 0x4007
    real80 0xc05ff4e06c83bb96, 0xc008

log2_one_plus:
    push ebx
    push edx
    push eax
    push 0x3fff
    push 0x80000000
    push 0
    rr mov, ebx, eax
    call add_extended_stack wrt _TEXT
    pop eax
    pop edx
    pop ebx

log2_multiply:
    push edi
    push esi
    push edx
    push ecx
    push ebx
    push eax
    call log2_extended wrt _TEXT
    pop eax
    rr mov, ebx, edx
    push edx
    call multiply_extended wrt _TEXT
    pop edi
    mov si, word [edi + 8]
    mov ecx, dword [edi + 4]
    mov ebx, dword [edi]
    shl esi, 0x10
    mov si, 0x3fff
    mov edx, 0xb8aa3b29
    mov eax, 0x5c17f0bd
    call multiply_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    pop ebx
    pop ecx
    pop edx
    pop esi
    pop edi
    ret

log2_extended:
    push edi
    push esi
    push edx
    push ecx
    push ebx
    rr sub, ecx, ecx
    mov cx, word [eax + 8]
    rr or, cx, cx
    js short normalize_log_mantissa
    jmp short normalize_log_mantissa

normalize_log_mantissa:
    rr mov, edi, eax
    mov edx, 0x3ffe
    sub ecx, strict dword 0x3ffe
    push ecx
    mov word [edi + 8], dx
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov esi, 0xbffe3ffe
    mov ecx, 0x80000000
    rr sub, ebx, ebx
    call add_significands wrt _TEXT
    cmp word [edi + 8], strict word 0x3ffe
    jne short choose_reduction
    cmp dword [edi + 4], strict dword 0xb504f333
    jne short choose_reduction
    cmp dword [edi], strict dword 0xf9de6484

choose_reduction:
    jbe short reduce_lower
    and esi, strict dword 0xffff
    or esi, strict dword 0xbffe0000
    mov ecx, 0x80000000
    rr sub, ebx, ebx
    call add_significands wrt _TEXT
    jmp short form_ratio

reduce_lower:
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    dec dword [esp]

form_ratio:
    push eax
    push edx
    push esi
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    dec si
    and esi, strict dword 0xffff
    or esi, strict dword 0x3ffe0000
    mov ecx, 0x80000000
    rr sub, ebx, ebx
    call add_significands wrt _TEXT
    shl esi, 0x10
    rr mov, ecx, edx
    rr mov, ebx, eax
    pop eax
    rr mov, si, ax
    pop edx
    pop eax
    call divide_significands wrt _TEXT
    push eax
    push edx
    push esi
    rr mov, ecx, esi
    shl esi, 0x10
    rr mov, si, cx
    rr mov, ecx, edx
    rr mov, ebx, eax
    call multiply_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    mov ebx, 3
    lea ecx, [log_numerator wrt _TEXT]
    call evaluate_polynomial wrt _TEXT
    push eax
    push edx
    push esi
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    lea ecx, [log_denominator wrt _TEXT]
    mov ebx, 2
    call evaluate_polynomial wrt _TEXT
    pop ecx
    rol esi, 0x10
    rr mov, si, cx
    rol esi, 0x10
    pop ecx
    pop ebx
    call divide_significands wrt _TEXT
    mov ebx, dword [edi]
    mov ecx, dword [edi + 4]
    rol esi, 0x10
    mov si, word [edi + 8]
    rol esi, 0x10
    call multiply_significands wrt _TEXT
    rol esi, 0x10
    mov si, word [esp]
    rol esi, 0x10
    mov ecx, dword [esp + 4]
    mov ebx, dword [esp + 8]
    call multiply_significands wrt _TEXT
    rol esi, 0x10
    pop ecx
    rr mov, si, cx
    rol esi, 0x10
    pop ecx
    pop ebx
    call add_significands wrt _TEXT
    pop ecx
    rr or, ecx, ecx
    je short logarithm_store
    push eax
    push edx
    push esi
    rr mov, edx, edi
    rr mov, eax, ecx
    call extend_integer wrt _TEXT
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    and esi, strict dword 0xffff
    or esi, strict dword 0xbff20000
    mov ecx, 0xde8082e3
    mov ebx, 0x865435c
    call multiply_significands wrt _TEXT
    pop ecx
    rol esi, 0x10
    rr mov, si, cx
    rol esi, 0x10
    pop ecx
    pop ebx
    call add_significands wrt _TEXT
    push eax
    push edx
    push esi
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    and esi, strict dword 0xffff
    or esi, strict dword 0x3ffe0000
    mov ecx, 0xb1800000
    rr sub, ebx, ebx
    call multiply_significands wrt _TEXT
    pop ecx
    rol esi, 0x10
    rr mov, si, cx
    rol esi, 0x10
    pop ecx
    pop ebx
    call add_significands wrt _TEXT

logarithm_store:
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    pop ebx
    pop ecx
    pop edx
    pop esi
    pop edi
    ret
    nop

; Argument reduction selects the sine or cosine series. Skip leading
; high-degree terms when the reduced argument is small.
sine_coefficients:
    real80 0xca963b81856a5359, 0x3fce
    real80 0xd73f9f399dc0f88f, 0xbfd6
    real80 0xb092309d43684be5, 0x3fde
    real80 0xd7322b3faa271c7f, 0xbfe5
    real80 0xb8ef1d2ab6399c7d, 0x3fec
    real80 0xd00d00d00d00d00c, 0xbff2
    real80 0x8888888888888888, 0x3ff8
    real80 0xaaaaaaaaaaaaaaaa, 0xbffc
    real80 0x8000000000000000, 0x3fff

cosine_coefficients:
    real80 0xd73f9f399dc0f88f, 0x3fd2
    real80 0xc9cba54603e4e905, 0xbfda
    real80 0x8f76c77fc6c4bdaa, 0x3fe2
    real80 0x93f27dbbc4fae397, 0xbfe9
    real80 0xd00d00d00d00d00d, 0x3fef
    real80 0xb60b60b60b60b60b, 0xbff5
    real80 0xaaaaaaaaaaaaaaaa, 0x3ffa
    real80 0x8000000000000000, 0xbffe
    real80 0x8000000000000000, 0x3fff

trig_coefficient_skip:
    dw 0, 1, 2, 3, 4, 4, 5, 5, 6

trig_reduce_and_evaluate:
    push ebp
    push edi
    push edx
    push ecx
    push ebx
    rr mov, ebp, esp
    sub esp, 0xc
    rr mov, edi, eax
    rr sub, ecx, ecx
    mov cx, word [eax + 8]
    and cx, strict word 0x7fff
    sub cx, strict word 0x3ffe
    cmp cx, 0x20
    jl short reduce_argument

reduce_argument:
    push ecx
    push esi
    push edi
    mov si, word [eax + 8]
    mov di, 0x3ffe
    mov ecx, 0xc90fdaa2
    mov ebx, 0x2168c235
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call reduce_significands wrt _TEXT
    pop ecx
    mov dword [ecx], eax
    mov dword [ecx + 4], edx
    mov word [ecx + 8], si
    rr mov, eax, edi
    rr mov, edi, ecx
    pop esi
    test byte [edi + 9], 0x80
    je short apply_mode
    push eax
    rr mov, ebx, edi
    rr mov, eax, edi
    push 0x3ffe
    push 0xc90fdaa2
    push 0x2168c235
    call add_extended_stack wrt _TEXT
    pop eax
    dec eax

apply_mode:
    rr mov, ebx, esi
    rr mov, ah, bl
    and bl, 2
    rr add, al, bl
    and al, 7
    push eax
    test al, 1
    je short choose_terms
    push 0xbffe
    push 0xc90fdaa2
    push 0x2168c235
    rr mov, eax, edi
    rr mov, ebx, edi
    call add_extended_stack wrt _TEXT
    xor byte [ebx + 9], 0x80

choose_terms:
    rr sub, ecx, ecx
    mov cx, word [edi + 8]
    sub cx, strict word 0x3ffe
    cmp cx, 0xffe0
    jge short choose_precision
    mov dword [ebp - 0xc], 0
    mov dword [ebp-8], 0x80000000
    mov word [ebp-4], 0x3fff
    jmp near choose_result wrt _TEXT

choose_precision:
    rr or, cx, cx
    js short clamp_terms
    mov cx, 0

clamp_terms:
    neg cx
    cmp cx, 8
    jle short load_skip
    mov cx, 8

load_skip:
    mov cx, word cs:[nosplit ecx*2 + trig_coefficient_skip wrt _TEXT]
    push ecx
    mov eax, dword [ebp - 0x14]
    inc al
    and al, 2
    jne short evaluate_cosine
    cmp ah, 1
    je short evaluate_cosine
    jmp short check_sine

evaluate_cosine:
    push eax
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    shl esi, 0x10
    mov si, word [edi + 8]
    rr mov, ebx, eax
    rr mov, ecx, edx
    call multiply_significands wrt _TEXT
    mov ecx, dword [ebp - 0x18]
    mov ebx, 8
    rr sub, ebx, ecx
    lea ecx, [ecx + ecx*4]
    lea ecx, [nosplit ecx*2 + cosine_coefficients wrt _TEXT]
    call evaluate_polynomial wrt _TEXT
    mov dword [ebp - 0xc], eax
    mov dword [ebp-8], edx
    mov word [ebp-4], si
    pop eax

check_sine:
    cmp al, 0
    je short evaluate_sine
    cmp ah, 1
    je short evaluate_sine
    jmp short choose_result

evaluate_sine:
    rr mov, eax, edi
    mov ecx, dword [ebp - 0x18]
    mov ebx, 8
    rr sub, ebx, ecx
    lea ecx, [ecx + ecx*4]
    rr add, ecx, ecx
    lea edx, [sine_coefficients wrt _TEXT]
    rr add, edx, ecx
    call evaluate_odd_polynomial wrt _TEXT

choose_result:
    mov eax, dword [ebp - 0x14]
    inc al
    and al, 2
    je short load_sine
    mov eax, dword [ebp - 0xc]
    mov edx, dword [ebp-8]
    mov si, word [ebp-4]
    jmp short correct_sign

load_sine:
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]

correct_sign:
    mov ecx, dword [ebp - 0x14]
    test cl, 4
    je short check_tangent
    xor si, strict word 0x8000

check_tangent:
    cmp ch, 1
    jne short trig_store
    rol esi, 0x10
    add cl, 2
    rr mov, bl, cl
    inc bl
    and bl, 2
    je short load_sine_divisor
    and cl, 4
    mov ebx, dword [ebp - 0xc]
    mov ecx, dword [ebp-8]
    mov si, word [ebp-4]
    jmp short correct_divisor_sign

load_sine_divisor:
    and cl, 4
    mov ebx, dword [edi]
    mov ecx, dword [edi + 4]
    mov si, word [edi + 8]

correct_divisor_sign:
    je short check_divisor
    xor esi, strict dword 0x8000

check_divisor:
    rol esi, 0x10
    rr or, ebx, ebx
    jne short divide_for_tangent
    rr or, ecx, ecx
    jne short divide_for_tangent
    test esi, 0x7fff0000
    jne short divide_for_tangent
    rr sub, eax, eax
    mov edx, 0x80000000
    or si, strict word 0x7fff
    jmp short trig_store

divide_for_tangent:
    call divide_significands wrt _TEXT

trig_store:
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    rr mov, esp, ebp
    pop ebx
    pop ecx
    pop edx
    pop edi
    pop ebp
    ret

sine_extended:
    push esi
    rr sub, esi, esi
    call trig_reduce_and_evaluate wrt _TEXT
    pop esi
    ret

cosine_extended:
    push esi
    mov esi, 2
    call trig_reduce_and_evaluate wrt _TEXT
    pop esi
    ret

tangent_extended:
    push esi
    mov esi, 1
    call trig_reduce_and_evaluate wrt _TEXT
    pop esi
    ret
    nop

; Fractional powers of two for the F2XM1 reduction.
exp2_factors:
    real80 0x85aac367cc487b15, 0x3fff
    real80 0x8b95c1e3ea8bd6e7, 0x3fff
    real80 0x9837f0518db8a96f, 0x3fff
    real80 0xb504f333f9de6484, 0x3fff

exp2_minus_one:
    push ebp
    push edi
    push esi
    push edx
    push ecx
    push ebx
    rr mov, edi, eax
    rr sub, esi, esi
    mov cx, word [edi + 8]
    and byte [edi + 9], 0x7f
    cmp word [edi + 8], 0
    jne short check_zero
    cmp dword [edi + 4], 0
    jne short check_zero
    cmp dword [edi], 0

check_zero:
    je short zero_index
    rr or, cx, cx
    jns short split_argument
    dec esi
    push 0xbfff
    push 0x80000000
    push 0
    rr mov, eax, edi
    rr mov, ebx, edi
    call add_extended_stack wrt _TEXT
    xor byte [ebx + 9], 0x80

split_argument:
    mov bx, word [edi + 8]
    add bx, 4
    rr sub, ecx, ecx
    mov edx, dword [edi + 4]
    mov eax, dword [edi]

shift_fraction:
    cmp bx, strict word 0x3fff
    jb short check_high_word
    rr add, eax, eax
    rr adc, edx, edx
    rr adc, ecx, ecx
    dec bx
    jmp short shift_fraction

check_high_word:
    rr or, edx, edx
    jne short check_fraction
    rr or, eax, eax

check_fraction:
    jne short normalize_fraction
    rr sub, ebx, ebx
    jmp short store_fraction

normalize_fraction:
    rr or, edx, edx
    js short restore_fraction_exponent
    rr add, eax, eax
    rr adc, edx, edx
    dec bx
    jmp short normalize_fraction

restore_fraction_exponent:
    sub bx, 4

store_fraction:
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], bx
    jmp short evaluate_fraction

zero_index:
    rr sub, ecx, ecx

evaluate_fraction:
    push esi
    push ecx
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    shl esi, 0x10
    mov si, word [edi + 8]
    rr mov, ebx, eax
    rr mov, ecx, edx
    call multiply_significands wrt _TEXT
    push eax
    push edx
    push esi
    mov ecx, 0xa6829a79
    mov ebx, 0x1bf21f8c
    and esi, strict dword 0xffff
    or esi, strict dword 0x40030000
    call add_significands wrt _TEXT
    rr mov, ebp, esp
    xchg dword [ebp + 8], eax
    xchg dword [ebp + 4], edx
    xchg dword [ebp], esi
    mov ecx, 0xec96f0d6
    mov ebx, 0x9d7bfdb
    and esi, strict dword 0xffff
    or esi, strict dword 0x3ffa0000
    call multiply_significands wrt _TEXT
    mov ecx, 0xe6d5051a
    mov ebx, 0xe536e187
    and esi, strict dword 0xffff
    or esi, strict dword 0x40010000
    call add_significands wrt _TEXT
    mov ebx, dword [edi]
    mov ecx, dword [edi + 4]
    rol esi, 0x10
    mov si, word [edi + 8]
    rol esi, 0x10
    call multiply_significands wrt _TEXT
    push eax
    push edx
    push esi
    xor esi, strict dword 0x8000
    rol esi, 0x10
    mov si, word [ebp]
    rol esi, 0x10
    mov ebx, dword [ebp + 8]
    mov ecx, dword [ebp + 4]
    call add_significands wrt _TEXT
    xchg dword [ebp-4], eax
    xchg dword [ebp-8], edx
    xchg dword [ebp - 0xc], esi
    rol esi, 0x10
    mov si, word [ebp]
    rol esi, 0x10
    mov ebx, dword [ebp + 8]
    mov ecx, dword [ebp + 4]
    call add_significands wrt _TEXT
    rol esi, 0x10
    mov si, word [ebp - 0xc]
    rol esi, 0x10
    pop ecx
    pop ecx
    pop ebx
    call divide_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    add esp, 0xc
    pop ecx
    lea esi, [exp2_factors wrt _TEXT]

check_index:
    rr or, ecx, ecx
    je short exponential_restore_sign
    shr ecx, 1
    jae short advance_factor
    push ecx
    push esi
    mov ax, word [edi + 8]
    mov ecx, dword [edi + 4]
    mov ebx, dword [edi]
    shl eax, 0x10
    mov ax, word cs:[esi + 8]
    mov edx, dword cs:[esi + 4]
    mov esi, dword cs:[esi]
    xchg esi, eax
    call multiply_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    pop esi
    pop ecx

advance_factor:
    lea esi, [esi + 0xa]
    jmp short check_index

exponential_restore_sign:
    pop esi
    add word [edi + 8], si
    rr mov, eax, edi
    push 0xbfff
    push 0x80000000
    push 0
    rr mov, ebx, edi
    call add_extended_stack wrt _TEXT
    pop ebx
    pop ecx
    pop edx
    pop esi
    pop edi
    pop ebp
    ret

; Handle special values first. Normalize the exponent and refine the
; root with a high and a low quotient.
square_root_extended:
    push edi
    push esi
    push edx
    push ecx
    push ebx
    mov cx, word [eax + 8]
    mov edx, dword [eax + 4]
    mov ebx, dword [eax]
    rr or, ebx, ebx
    jne short check_special
    rr or, edx, edx
    jne short check_infinity
    rr add, cx, cx
    je near sqrt_return wrt _TEXT

set_indefinite:
    mov word [eax + 8], 0xffff
    mov dword [eax + 4], 0
    mov dword [eax], 0

quiet_result:
    or byte [eax + 7], 0xc0
    jmp near sqrt_return wrt _TEXT

check_infinity:
    cmp cx, strict word 0x7fff
    je near sqrt_return wrt _TEXT

check_special:
    rr mov, edx, ecx
    and dh, 0x7f
    cmp dx, strict word 0x7fff
    je short quiet_result
    rr add, cx, cx
    jb short quiet_result
    shr cx, 1
    je short normalize_exponent
    mov edx, dword [eax + 4]
    rr add, edx, edx
    jae short set_indefinite

normalize_exponent:
    mov edx, dword [eax + 4]
    rr sub, edi, edi
    push eax
    sub cx, strict word 0x3fff
    sar cx, 1
    jb short store_exponent
    shr edx, 1
    rcr ebx, 1
    rcr edi, 1

store_exponent:
    add cx, strict word 0x3fff
    mov word [eax + 8], cx
    rr mov, ecx, edx
    rr mov, eax, ebx
    rr mov, esi, edx
    stc
    rcr esi, 1
    inc edx
    je short check_maximum_estimate
    dec edx

refine_estimate:
    div esi
    dec esi
    rr cmp, esi, eax
    jbe short divide_low_bits
    inc esi
    rr add, esi, eax
    rcr esi, 1
    rr mov, edx, ecx
    rr mov, eax, ebx
    jmp short refine_estimate

divide_low_bits:
    inc esi
    rr mov, ecx, eax
    rr mov, eax, edi
    div esi
    rr add, esi, ecx
    jmp short combine_quotients

check_maximum_estimate:
    rr cmp, eax, esi
    je short finish_high_word
    xchg edx, eax
    rr mov, eax, edi
    div esi

combine_quotients:
    rr sub, edx, edx
    stc
    rcr esi, 1
    rcr eax, 1
    rr adc, eax, edx

finish_high_word:
    rr adc, edx, esi
    pop esi
    mov dword [esi], eax
    mov dword [esi + 4], edx

sqrt_return:
    pop ebx
    pop ecx
    pop edx
    pop esi
    pop edi
    ret

; Horner evaluation walks packed ten-byte coefficients. The odd form
; evaluates in the square of the argument before the last multiplication.
evaluate_polynomial_in_place:
    push esi
    push ecx
    push eax
    rr mov, ecx, edx
    mov si, word [eax + 8]
    mov edx, dword [eax + 4]
    mov eax, dword [eax]
    call evaluate_polynomial wrt _TEXT
    pop ecx
    mov dword [ecx], eax
    mov dword [ecx + 4], edx
    mov word [ecx + 8], si
    pop ecx
    pop esi
    ret

evaluate_polynomial:
    push ebp
    push edi
    push ecx
    push ebx
    push esi
    push edx
    push eax
    rr mov, ebp, esp
    rr mov, edi, ecx
    mov eax, dword cs:[edi]
    mov edx, dword cs:[edi + 4]
    mov si, word cs:[edi + 8]

horner_step:
    rol esi, 0x10
    mov si, word [ebp + 8]
    rol esi, 0x10
    mov ebx, dword [ebp]
    mov ecx, dword [ebp + 4]
    call multiply_significands wrt _TEXT
    lea edi, [edi + 0xa]
    mov ebx, dword cs:[edi]
    mov ecx, dword cs:[edi + 4]
    rol esi, 0x10
    mov si, word cs:[edi + 8]
    rol esi, 0x10
    call add_significands wrt _TEXT
    dec dword [ebp + 0xc]
    jne short horner_step
    add esp, 0x10
    pop ecx
    pop edi
    pop ebp
    ret

evaluate_odd_polynomial:
    push edi
    push esi
    push ecx
    push ebx
    push edx
    rr mov, edi, eax
    mov eax, dword [edi]
    mov edx, dword [edi + 4]
    mov si, word [edi + 8]
    shl esi, 0x10
    mov si, word [edi + 8]
    rr mov, ebx, eax
    rr mov, ecx, edx
    call multiply_significands wrt _TEXT
    pop ecx
    pop ebx
    call evaluate_polynomial wrt _TEXT
    rol esi, 0x10
    mov ebx, dword [edi]
    mov ecx, dword [edi + 4]
    mov si, word [edi + 8]
    rol esi, 0x10
    call multiply_significands wrt _TEXT
    mov dword [edi], eax
    mov dword [edi + 4], edx
    mov word [edi + 8], si
    pop ecx
    pop esi
    pop edi
    ret
