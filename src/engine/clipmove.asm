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
    movsx ecx, word [line_index]
    lea edx, [goal_y]
    lea eax, [goal_x]
    mov ebx, ecx
    call keepaway
    mov eax, [goal_x]
    mov ebx, [hit_x]
    mov esi, [goal_y]
    sub eax, ebx
    mov ebp, [hit_y]
    shl eax, 14
    sub esi, ebp
    mov [x_vector], eax
    movsx eax, word [remaining]
    shl esi, 14
    cmp eax, 3
    jne short clipmove_record_line
    movsx eax, word [nosplit ecx*2+line_hits]
    mov [result], eax
    movsx eax, word [remaining]
    mov edx, [line_index]
    mov [nosplit eax*2+trace_hits], dx
    mov eax, [hit_x]
    mov [edi], eax
    mov edx, [y_ptr]
    mov eax, [hit_y]
    mov ebx, [remaining]
    mov [edx], eax
    mov eax, [x_vector]
    dec ebx
    or eax, esi
    mov [remaining], ebx
    test eax, eax
    je short clipmove_find_sector
    cmp word [line_index], 0
    jl short clipmove_find_sector
    test bx, bx
    jg near clipmove_trace
    xor ecx, ecx
    jmp short clipmove_test_candidate
    lea esi, [ecx+ecx]
    mov edx, [y_ptr]
    mov eax, [edi]
    movsx ebx, word [esi+clip_sectors]
    mov edx, [edx]
    call inside
    cmp eax, 1
    jne short clipmove_next_candidate
    mov edx, [sector_ptr]
    mov ax, [esi+clip_sectors]
    mov [edx], ax
    jmp near clipmove_result
    inc ecx
    movsx eax, word [clip_sector_count]
    cmp ecx, eax
    jl short clipmove_candidate
    mov eax, [sector_ptr]
    mov word [eax], -1
    movsx ecx, word [numsectors]
    mov esi, 0x7fffffff
    jmp near clipmove_next_sector
    mov edx, [y_ptr]
    movsx ebp, cx
    mov eax, [edi]
    mov ebx, ebp
    mov edx, [edx]
    call inside
    cmp eax, 1
    jne near clipmove_next_sector
    mov eax, ecx
    shl eax, 2
    add eax, ecx
    shl eax, 3
    mov dx, [eax+ceil_flags]
    xor dh, dh
    and dl, 2
    movsx edx, dx
    test edx, edx
    je short clipmove_flat_ceil
    mov ebx, [y_ptr]
    mov eax, ebp
    mov edx, [edi]
    mov ebx, [ebx]
    call ceil_slope
    mov edx, [z_ptr]
    mov ebx, [edx]
    sub eax, ebx
    mov ebx, eax
    jmp short clipmove_check_ceil
    mov ebx, [eax+ceil_base]
    mov eax, [z_ptr]
    sub ebx, [eax]
    test ebx, ebx
    jle short clipmove_check_floor
    cmp ebx, esi
    jge short clipmove_next_sector
    jmp short clipmove_closer
    mov eax, ecx
    shl eax, 2
    add eax, ecx
    shl eax, 3
    mov dx, [eax+floor_flags]
    xor dh, dh
    and dl, 2
    movsx edx, dx
    test edx, edx
    je short clipmove_flat_floor
    mov ebx, [y_ptr]
    movsx eax, cx
    mov edx, [edi]
    mov ebx, [ebx]
    call floor_slope
    mov ebx, [z_ptr]
    mov ebx, [ebx]
    sub ebx, eax
    jmp short clipmove_check_distance
    mov ebx, [z_ptr]
    mov ebp, [eax+floor_base]
    mov ebx, [ebx]
    sub ebx, ebp
    test ebx, ebx
    jg short clipmove_outside_height
    mov eax, [sector_ptr]
    mov [eax], cx
    jmp short clipmove_result
    cmp ebx, esi
    jge short clipmove_next_sector
    mov eax, [sector_ptr]
    mov esi, ebx
    mov [eax], cx
    dec ecx
    test ecx, ecx
    jge near clipmove_sector
    mov eax, [result]
    add esp, 48
    pop ebp
    pop edi
    pop esi
    ret 24
