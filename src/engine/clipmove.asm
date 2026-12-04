; Build Engine & Tools Copyright (c) 1993-1997 Ken Silverman.
; See BUILDLIC.TXT. Adapted for FATE's original clipmove.
BITS 32
getcliplines equ 0x52c88
raytrace equ 0x53cd5
keepaway equ 0x53c2e
inside equ 0x4c88f
ceil_slope equ 0x5de70
floor_slope equ 0x5df75

line_x2 equ 0x190360
line_x1 equ 0x190b60
line_y2 equ 0x196b50
line_y1 equ 0x197350
line_hits equ 0x196750
trace_hits equ 0x191748
clip_sectors equ 0x195f50
clip_sector_count equ 0x28912e
numsectors equ 0x289154
ceil_flags equ 0x27c3ac
floor_flags equ 0x27c3ae
ceil_base equ 0x27c3a4
floor_base equ 0x27c3a8

; Stack layout after the saved registers and local frame are allocated.
%define hit_y esp
%define hit_x esp+4
%define goal_y esp+8
%define goal_x esp+12
%define result esp+16
%define sector_ptr esp+20
%define z_ptr esp+24
%define y_ptr esp+28
%define original_vy esp+32
%define original_vx esp+36
%define line_index esp+40
%define remaining esp+44
%define x_vector esp+64
%define y_vector esp+68

; The remaining instructions retain their original virtual addresses.
clipmove_trace equ 0x529b0
clipmove_direction equ 0x52a5c
clipmove_prior equ 0x52a7a
clipmove_check_prior equ 0x52ac1
clipmove_record_line equ 0x52b0d
clipmove_store_position equ 0x52b1e
clipmove_find_sector equ 0x52b51
clipmove_candidate equ 0x52b55
clipmove_next_candidate equ 0x52b84
clipmove_test_candidate equ 0x52b85
clipmove_sector equ 0x52baa
clipmove_flat_ceil equ 0x52bfd
clipmove_check_ceil equ 0x52c09
clipmove_check_floor equ 0x52c13
clipmove_flat_floor equ 0x52c4a
clipmove_check_distance equ 0x52c58
clipmove_outside_height equ 0x52c65
clipmove_closer equ 0x52c69
clipmove_next_sector equ 0x52c72
clipmove_result equ 0x52c7b
clipmove_return equ 0x52c7f

section .clipmove_5291f align=1 vstart=0x5291f follows=.text
    push esi
    push edi
    push ebp
    sub esp, 48

section .clipmove_5293d align=1 vstart=0x5293d follows=.clipmove_5291f
    je near clipmove_return

section .clipmove_52970 align=1 vstart=0x52970 follows=.clipmove_5293d
    mov ebx, [esp+84]
    push ebx
    mov ecx, [esp+84]
    mov ebp, [esp+80]
    push ecx
    mov eax, [esp+32]
    mov [esp+20], edx
    push ebp
    movsx eax, word [eax]
    push eax
    mov ebx, [esp+44]
    mov ecx, [esp+32]
    push edx
    mov edx, [esp+52]
    mov ebx, [ebx]
    mov eax, [edi]
    mov edx, [edx]

section .clipmove_529d9 align=1 vstart=0x529d9 follows=.clipmove_52970
    jl near clipmove_store_position

section .clipmove_52a0e align=1 vstart=0x52a0e follows=.clipmove_529d9
    jle short clipmove_direction

section .clipmove_52a35 align=1 vstart=0x52a35 follows=.clipmove_52a0e
    idiv ebx

section .clipmove_52a3b align=1 vstart=0x52a3b follows=.clipmove_52a35
    imul ebx
    shrd eax, edx, 20

section .clipmove_52a4d align=1 vstart=0x52a4d follows=.clipmove_52a3b
    imul ebx
    shrd eax, edx, 20

section .clipmove_52a78 align=1 vstart=0x52a78 follows=.clipmove_52a4d
    jmp short clipmove_check_prior

section .clipmove_52aba align=1 vstart=0x52aba follows=.clipmove_52a78
    jl near clipmove_result
    inc edx
    cmp edx, 3
    jle short clipmove_prior

section .clipmove_52aff align=1 vstart=0x52aff follows=.clipmove_52aba
    jne short clipmove_record_line

section .clipmove_52b3e align=1 vstart=0x52b3e follows=.clipmove_52aff
    je short clipmove_find_sector

section .clipmove_52b46 align=1 vstart=0x52b46 follows=.clipmove_52b3e
    jl short clipmove_find_sector

section .clipmove_52b4b align=1 vstart=0x52b4b follows=.clipmove_52b46
    jg near clipmove_trace

section .clipmove_52b53 align=1 vstart=0x52b53 follows=.clipmove_52b4b
    jmp short clipmove_test_candidate

section .clipmove_52b6f align=1 vstart=0x52b6f follows=.clipmove_52b53
    jne short clipmove_next_candidate

section .clipmove_52b7f align=1 vstart=0x52b7f follows=.clipmove_52b6f
    jmp near clipmove_result

section .clipmove_52b8e align=1 vstart=0x52b8e follows=.clipmove_52b7f
    jl short clipmove_candidate

section .clipmove_52ba5 align=1 vstart=0x52ba5 follows=.clipmove_52b8e
    jmp near clipmove_next_sector

section .clipmove_52bbf align=1 vstart=0x52bbf follows=.clipmove_52ba5
    jne near clipmove_next_sector

section .clipmove_52be0 align=1 vstart=0x52be0 follows=.clipmove_52bbf
    je short clipmove_flat_ceil

section .clipmove_52bfb align=1 vstart=0x52bfb follows=.clipmove_52be0
    jmp short clipmove_check_ceil

section .clipmove_52c0b align=1 vstart=0x52c0b follows=.clipmove_52bfb
    jle short clipmove_check_floor

section .clipmove_52c0f align=1 vstart=0x52c0f follows=.clipmove_52c0b
    jge short clipmove_next_sector
    jmp short clipmove_closer

section .clipmove_52c2e align=1 vstart=0x52c2e follows=.clipmove_52c0f
    je short clipmove_flat_floor

section .clipmove_52c48 align=1 vstart=0x52c48 follows=.clipmove_52c2e
    jmp short clipmove_check_distance

section .clipmove_52c5a align=1 vstart=0x52c5a follows=.clipmove_52c48
    jg short clipmove_outside_height

section .clipmove_52c63 align=1 vstart=0x52c63 follows=.clipmove_52c5a
    jmp short clipmove_result

section .clipmove_52c67 align=1 vstart=0x52c67 follows=.clipmove_52c63
    jge short clipmove_next_sector

section .clipmove_52c75 align=1 vstart=0x52c75 follows=.clipmove_52c67
    jge near clipmove_sector

section .clipmove_52c7f align=1 vstart=0x52c7f follows=.clipmove_52c75
    add esp, 48
    pop ebp
    pop edi
    pop esi
    ret 24
