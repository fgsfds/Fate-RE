; Advance a sprite toward a target, probing alternate headings when blocked.
BITS 32

random_value equ 0x602d0
get_angle equ 0x4c94c
clipmove equ 0x5291f
change_sprite_sector equ 0x50bc3
absolute_long equ 0x602c3
sprite_x equ 0x2040a0
ticks_per_step equ 0x7a994
sector_floor_z equ 0x27c3a8
tile_height equ 0x1f4020
actor_z_offset equ 0x79214
sine_table equ 0x2300a0
cansee equ 0x50d33
update_sector equ 0x542c4
sprite_actor_index equ 0x709dc
avoidance_angle_offset equ 0x822c0
blocked_steps equ 0x826aa
avoidance_steps equ 0x8289f
sector_lotag equ 0x27c3c2


move_sprite_toward_target equ 0x197f8
.clip_direct_step equ 0x198ed
.reset_blocked_steps equ 0x19959
.check_blocked_steps equ 0x19964
.compare_probe_results equ 0x19a99
.choose_negative_offset equ 0x19aaf
.choose_positive_offset equ 0x19abc
.check_avoidance equ 0x19af7
.clip_avoidance_step equ 0x19b3c
.commit_position equ 0x19c07
.return equ 0x19c76

section .keep_19809 align=1 vstart=0x19809
    cwde
    imul esi, eax, 0x2c
    mov di, [nosplit eax*2 + sprite_actor_index]

section .keep_19818 align=1 vstart=0x19818 follows=.keep_19809
    mov dx, [nosplit eax*2 + avoidance_angle_offset]
    add esi, sprite_x
    test dx, dx
    jnz near .check_avoidance

section .keep_19831 align=1 vstart=0x19831 follows=.keep_19818
    mov eax, ebp
    mov ecx, [esi]
    mov ebx, [esi + 0x4]
    sub eax, ecx
    sub edx, ebx

section .keep_19849 align=1 vstart=0x19849 follows=.keep_19831
    lea ebx, [eax + 0x200]
    and ebx, strict dword 0x7ff
    mov edx, [ticks_per_step]
    movsx ebx, word [nosplit ebx*2 + sine_table]
    imul ebx, edx
    xor ecx, ecx
    mov cl, [esp + 0x24]
    shl ebx, byte 0x2
    imul ebx, ecx
    movsx edx, word [nosplit eax*2 + sine_table]
    imul edx, [ticks_per_step]
    shl edx, byte 0x2
    imul edx, ecx

section .keep_1988b align=1 vstart=0x1988b follows=.keep_19849
    mov [esp + 0x1c], eax

section .keep_1989f align=1 vstart=0x1989f follows=.keep_1988b
    mov ecx, [esp + 0xc]

section .keep_198a7 align=1 vstart=0x198a7 follows=.keep_1989f
    mov eax, ebx
    sub ebp, ecx

section .keep_198ae align=1 vstart=0x198ae follows=.keep_198a7
    mov ecx, ebp

section .keep_198b7 align=1 vstart=0x198b7 follows=.keep_198ae
    mov eax, ecx

section .keep_198c2 align=1 vstart=0x198c2 follows=.keep_198b7
    mov ebx, ecx
    shl ebx, byte 0xe
.clamp_y_step:
    mov eax, edx
    mov ecx, [esp + 0x10]

section .keep_198d9 align=1 vstart=0x198d9 follows=.keep_198c2
    sub ecx, ebp

section .keep_198dd align=1 vstart=0x198dd follows=.keep_198d9
    mov eax, ecx

section .keep_198e8 align=1 vstart=0x198e8 follows=.keep_198dd
    mov edx, ecx
    shl edx, byte 0xe

section .keep_19902 align=1 vstart=0x19902 follows=.keep_198e8
    push edx
    lea ecx, [esp + 0x30]

section .keep_1990b align=1 vstart=0x1990b follows=.keep_19902
    push ebx
    lea edx, [esp + 0x20]

section .keep_19919 align=1 vstart=0x19919 follows=.keep_1990b
    mov edx, [esp + 0xc]

section .keep_1991f align=1 vstart=0x1991f follows=.keep_19919
    sub eax, edx

section .keep_19926 align=1 vstart=0x19926 follows=.keep_1991f
    mov edx, [ticks_per_step]
    shl edx, byte 0x3

section .keep_19933 align=1 vstart=0x19933 follows=.keep_19926
    mov ebx, [esp + 0x8]

section .keep_1993a align=1 vstart=0x1993a follows=.keep_19933
    sub eax, ebx

section .keep_19941 align=1 vstart=0x19941 follows=.keep_1993a
    mov edx, [ticks_per_step]
    shl edx, byte 0x3

section .keep_19967 align=1 vstart=0x19967 follows=.keep_19941
    mov al, [eax + blocked_steps]
    and eax, strict dword 0xff
    cmp eax, 0x2
    jl near .check_avoidance
    movsx ecx, word [esi + 0x1c]
    lea edx, [ecx + 0x800]
    and edx, strict dword 0x7ff
    add edx, edx
    movsx edx, word [edx + sine_table]

section .keep_199a1 align=1 vstart=0x199a1 follows=.keep_19967
    lea edx, [ecx + 0x600]

section .keep_199b5 align=1 vstart=0x199b5 follows=.keep_199a1
    mov ebx, eax

section .keep_199c7 align=1 vstart=0x199c7 follows=.keep_199b5
    mov edx, eax
    mov ebp, [esi + 0x8]
    add ecx, edx

section .keep_199d2 align=1 vstart=0x199d2 follows=.keep_199c7
    add eax, ebx
    lea ebx, [esp + 0x18]
    mov [esp + 0x14], eax

section .keep_199e1 align=1 vstart=0x199e1 follows=.keep_199d2
    xor ebx, ebx
    mov eax, [esp + 0x18]
    mov [esp + 0x20], ebx
    test ax, ax
    jl short .probe_opposite_side
    cwde

section .keep_199f2 align=1 vstart=0x199f2 follows=.keep_199e1
    push ebp
    mov ebx, ebp

section .keep_19a09 align=1 vstart=0x19a09 follows=.keep_199f2
    mov [esp + 0x20], eax
.probe_opposite_side:
    movsx ecx, word [esi + 0x1c]
    lea edx, [ecx + 0x400]
    and edx, strict dword 0x7ff
    add edx, edx
    movsx edx, word [edx + sine_table]

section .keep_19a33 align=1 vstart=0x19a33 follows=.keep_19a09
    lea edx, [ecx + 0x200]
    and edx, strict dword 0x7ff
    movsx edx, word [nosplit edx*2 + sine_table]
    mov ebx, eax

section .keep_19a56 align=1 vstart=0x19a56 follows=.keep_19a33
    mov ecx, [esi + 0x4]
    mov edx, eax
    mov ebp, [esi + 0x8]
    add ecx, edx
    mov eax, [esi]
    mov edx, ecx
    add eax, ebx
    lea ebx, [esp + 0x18]
    mov [esp + 0x14], eax
    call update_sector
    mov edx, [esp + 0x18]
    xor eax, eax
    test dx, dx
    jl short .compare_probe_results
    movsx eax, dx
    push eax
    push ebp
    mov ebx, ebp
    push ecx
    mov eax, [esp + 0x20]
    mov edx, [esi + 0x4]
    push eax
    movsx ecx, word [esi + 0x18]
    mov eax, [esi]
    call cansee

section .keep_19aa0 align=1 vstart=0x19aa0 follows=.keep_19a56
    jnz short .check_second_probe

section .keep_19aad align=1 vstart=0x19aad follows=.keep_19aa0
    jnz short .choose_positive_offset

section .keep_19ab4 align=1 vstart=0x19ab4 follows=.keep_19aad
    and ah, 0x1
    add ah, 0x5
    jmp short .store_avoidance_offset

section .keep_19ac1 align=1 vstart=0x19ac1 follows=.keep_19ab4
    and ah, 0x1
    inc ah
    jmp short .store_avoidance_offset
.check_second_probe:
    movsx eax, bx
    cmp eax, 0x1
    jz short .choose_negative_offset
    call random_value
    and ah, 0x1
    inc ah
.store_avoidance_offset:
    and ah, 0x7

section .keep_19aea align=1 vstart=0x19aea follows=.keep_19ac1
    movsx eax, di
    xor ecx, ecx
    mov [nosplit eax*2 + avoidance_steps], cx

section .keep_19b04 align=1 vstart=0x19b04 follows=.keep_19aea
    jz near .commit_position
    mov dx, [ebx + avoidance_steps]

section .keep_19b16 align=1 vstart=0x19b16 follows=.keep_19b04
    inc edx
    mov ebp, [ticks_per_step]
    movsx ecx, dx
    mov [ebx + avoidance_steps], dx

section .keep_19b29 align=1 vstart=0x19b29 follows=.keep_19b16
    inc ebp

section .keep_19b2d align=1 vstart=0x19b2d follows=.keep_19b29
    idiv ebp
    cmp ecx, eax

section .keep_19b33 align=1 vstart=0x19b33 follows=.keep_19b2d
    xor ecx, ecx
    mov [ebx + avoidance_angle_offset], cx

section .keep_19b40 align=1 vstart=0x19b40 follows=.keep_19b33
    mov [esp + 0x1c], eax

section .keep_19b58 align=1 vstart=0x19b58 follows=.keep_19b40
    movsx eax, di
    movsx edx, word [esi + 0x1c]
    movsx eax, word [nosplit eax*2 + avoidance_angle_offset]
    add eax, edx
    lea ebx, [eax + 0x200]
    and ebx, strict dword 0x7ff
    add ebx, ebx
    mov edx, [ticks_per_step]
    movsx ebx, word [ebx + sine_table]
    imul ebx, edx
    xor ecx, ecx
    mov cl, [esp + 0x24]
    shl ebx, byte 0x2
    imul ebx, ecx

section .keep_19b95 align=1 vstart=0x19b95 follows=.keep_19b58
    and edx, strict dword 0x7ff
    add edx, edx

section .keep_19ba3 align=1 vstart=0x19ba3 follows=.keep_19b95
    movsx edx, word [edx + sine_table]
    imul edx, ebp
    shl edx, byte 0x2
    imul edx, ecx

section .keep_19bc8 align=1 vstart=0x19bc8 follows=.keep_19ba3
    push edx

section .keep_19bcd align=1 vstart=0x19bcd follows=.keep_19bc8
    lea ecx, [esp + 0x30]
    push ebx
    lea edx, [esp + 0x20]

section .keep_19beb align=1 vstart=0x19beb follows=.keep_19bcd
    movsx eax, word [nosplit eax*8 + sector_lotag]
    cmp eax, 0x4

section .keep_19bf8 align=1 vstart=0x19bf8 follows=.keep_19beb
    cmp eax, strict dword 0x100
    jnz short .commit_position
.reject_tagged_sector:
    mov dword [esp + 0x1c], 0xffffffff

section .keep_19c58 align=1 vstart=0x19c58 follows=.keep_19bf8
    mov bx, [esi + 0x18]

section .keep_19c60 align=1 vstart=0x19c60 follows=.keep_19c58
    cmp ax, bx
