; Render the planes and visible walls in a wall bunch.
BITS 32

sector equ 0x27c3a0
wall equ 0x2310a0
picanm equ 0x1ed3a0
picsiz equ 0x1e5fe0
pow2long equ 0x14031
tilesizy equ 0x1f4020
pow2char equ 0x14029
dwall equ 0x1a63e0
globalhoriz equ 0x286ae4
globalpal equ 0x286adc
globalpicnum equ 0x289144
globalshade equ 0x286a88
globalxpanning equ 0x286abc
globalyscale equ 0x286ab4
globalzd equ 0x286a8c
globvis equ 0x286ab8
lwall equ 0x199150
swall equ 0x1a18e0
uwall equ 0x19aa60
globalorientation equ 0x286a84
globalypanning equ 0x286ac0
sintable equ 0x2300a0
bunchfirst equ 0x1d7560
bunchlast equ 0x1d9560
scan_next equ 0x1d8560
scan_sector equ 0x1dbde0
scan_wall_index equ 0x1c2160
xb2 equ 0x1c3160
xb1 equ 0x1c5160
upper_plane_edge equ 0x19e6e0
lower_plane_edge equ 0x19f360
upper_clip_edge equ 0x1a3e60
lower_clip_edge equ 0x1a7ce0
engine_286b8c equ 0x286b8c
engine_286af4 equ 0x286af4
engine_286aa0 equ 0x286aa0
engine_289146 equ 0x289146
engine_286b88 equ 0x286b88
engine_286a85 equ 0x286a85
engine_289150 equ 0x289150
engine_2310ac equ 0x2310ac
engine_27c3ac equ 0x27c3ac
engine_2310ae equ 0x2310ae
engine_2891da equ 0x2891da
engine_286b08 equ 0x286b08
engine_286b04 equ 0x286b04
engine_289148 equ 0x289148
engine_19ffdc equ 0x19ffdc
engine_1dcde0 equ 0x1dcde0
engine_286b14 equ 0x286b14
engine_1a4adc equ 0x1a4adc
engine_1a4ae0 equ 0x1a4ae0
engine_19ffe0 equ 0x19ffe0
engine_1ed1a0 equ 0x1ed1a0
engine_27c3ae equ 0x27c3ae
engine_140b1 equ 0x140b1
engine_28914e equ 0x28914e
engine_28912a equ 0x28912a
engine_14187 equ 0x14187
engine_2863cc equ 0x2863cc
engine_289124 equ 0x289124
engine_289128 equ 0x289128
engine_289122 equ 0x289122
engine_286a9c equ 0x286a9c
engine_286ad8 equ 0x286ad8
engine_289134 equ 0x289134
engine_1d555c equ 0x1d555c
engine_1db5df equ 0x1db5df
engine_1d5560 equ 0x1d5560
engine_28914c equ 0x28914c
engine_19b6e0 equ 0x19b6e0
engine_1a8960 equ 0x1a8960
engine_1da560 equ 0x1da560
engine_1db5e0 equ 0x1db5e0
engine_1ecd20 equ 0x1ecd20
wallmost equ 0x5e824
grouscan equ 0x5f1f8
ceilscan equ 0x478b5
animateoffs equ 0x50758
wallscan equ 0x48586
florscan equ 0x47f0c
prepwall equ 0x4751e
scansector equ 0x44bd6
transmaskvline_restore equ 0x4abbe

; The remaining instructions retain their original virtual addresses.
bunch_calculate_plane_bounds equ 0x45661
bunch_test_plane_scan equ 0x456ac
bunch_branch_0f9 equ 0x45709
bunch_branch_133 equ 0x45743
bunch_branch_16e equ 0x4577e
bunch_branch_19f equ 0x457af
bunch_branch_1d9 equ 0x457e9
bunch_branch_213 equ 0x45823
bunch_branch_24b equ 0x4585b
bunch_branch_2c1 equ 0x458d1
bunch_branch_2fe equ 0x4590e
bunch_branch_34b equ 0x4595b
bunch_branch_35b equ 0x4596b
bunch_branch_373 equ 0x45983
bunch_branch_3a6 equ 0x459b6
bunch_branch_3b5 equ 0x459c5
bunch_branch_3c1 equ 0x459d1
bunch_branch_3e2 equ 0x459f2
bunch_branch_3ef equ 0x459ff
bunch_branch_40a equ 0x45a1a
bunch_branch_439 equ 0x45a49
bunch_branch_44b equ 0x45a5b
bunch_branch_476 equ 0x45a86
bunch_branch_4f9 equ 0x45b09
bunch_branch_4fb equ 0x45b0b
bunch_branch_55c equ 0x45b6c
bunch_branch_55f equ 0x45b6f
bunch_branch_579 equ 0x45b89
bunch_branch_57e equ 0x45b8e
bunch_branch_58d equ 0x45b9d
bunch_branch_599 equ 0x45ba9
bunch_branch_63b equ 0x45c4b
bunch_branch_63d equ 0x45c4d
bunch_branch_6a5 equ 0x45cb5
bunch_branch_6a8 equ 0x45cb8
bunch_branch_6c4 equ 0x45cd4
bunch_branch_6c9 equ 0x45cd9
bunch_branch_6d3 equ 0x45ce3
bunch_select_floor_renderer equ 0x45cec
bunch_branch_734 equ 0x45d44
bunch_branch_76e equ 0x45d7e
bunch_branch_7a9 equ 0x45db9
bunch_branch_7da equ 0x45dea
bunch_branch_814 equ 0x45e24
bunch_branch_84e equ 0x45e5e
bunch_branch_886 equ 0x45e96
bunch_branch_8fc equ 0x45f0c
bunch_branch_939 equ 0x45f49
bunch_branch_986 equ 0x45f96
bunch_branch_996 equ 0x45fa6
bunch_branch_9af equ 0x45fbf
bunch_branch_9e2 equ 0x45ff2
bunch_branch_9f1 equ 0x46001
bunch_branch_9fd equ 0x4600d
bunch_branch_a1e equ 0x4602e
bunch_branch_a2b equ 0x4603b
bunch_branch_a46 equ 0x46056
bunch_branch_a75 equ 0x46085
bunch_branch_a87 equ 0x46097
bunch_branch_ab2 equ 0x460c2
bunch_branch_b33 equ 0x46143
bunch_branch_b35 equ 0x46145
bunch_branch_b96 equ 0x461a6
bunch_branch_b99 equ 0x461a9
bunch_branch_bb3 equ 0x461c3
bunch_branch_bb8 equ 0x461c8
bunch_branch_bc7 equ 0x461d7
bunch_branch_bd3 equ 0x461e3
bunch_branch_c75 equ 0x46285
bunch_branch_c77 equ 0x46287
bunch_branch_cdf equ 0x462ef
bunch_branch_ce2 equ 0x462f2
bunch_branch_cfe equ 0x4630e
bunch_branch_d03 equ 0x46313
bunch_branch_d0d equ 0x4631d
bunch_branch_d16 equ 0x46326
bunch_process_wall equ 0x46336
bunch_branch_d51 equ 0x46361
bunch_branch_d64 equ 0x46374
bunch_branch_d68 equ 0x46378
bunch_branch_d70 equ 0x46380
bunch_branch_e28 equ 0x46438
bunch_branch_e5b equ 0x4646b
bunch_branch_e85 equ 0x46495
bunch_branch_e8b equ 0x4649b
bunch_branch_ec2 equ 0x464d2
bunch_branch_f02 equ 0x46512
bunch_branch_f3c equ 0x4654c
bunch_branch_f82 equ 0x46592
bunch_branch_fd4 equ 0x465e4
bunch_branch_feb equ 0x465fb
bunch_branch_102b equ 0x4663b
bunch_branch_103f equ 0x4664f
bunch_branch_1069 equ 0x46679
bunch_branch_1093 equ 0x466a3
bunch_branch_1094 equ 0x466a4
bunch_branch_10bb equ 0x466cb
bunch_branch_10f9 equ 0x46709
bunch_branch_10fe equ 0x4670e
bunch_branch_1125 equ 0x46735
bunch_branch_112b equ 0x4673b
bunch_branch_115a equ 0x4676a
bunch_branch_117c equ 0x4678c
bunch_branch_11ae equ 0x467be
bunch_branch_11e7 equ 0x467f7
bunch_branch_11e8 equ 0x467f8
bunch_branch_1279 equ 0x46889
bunch_branch_1297 equ 0x468a7
bunch_branch_12b4 equ 0x468c4
bunch_branch_12b8 equ 0x468c8
bunch_branch_1318 equ 0x46928
bunch_branch_1344 equ 0x46954
bunch_branch_1394 equ 0x469a4
bunch_branch_13d0 equ 0x469e0
bunch_branch_140a equ 0x46a1a
bunch_branch_1452 equ 0x46a62
bunch_branch_1469 equ 0x46a79
bunch_branch_14aa equ 0x46aba
bunch_branch_14c7 equ 0x46ad7
bunch_branch_14ec equ 0x46afc
bunch_branch_1514 equ 0x46b24
bunch_branch_1549 equ 0x46b59
bunch_branch_154a equ 0x46b5a
bunch_branch_1563 equ 0x46b73
bunch_branch_157b equ 0x46b8b
bunch_branch_15e0 equ 0x46bf0
bunch_branch_15e6 equ 0x46bf6
bunch_branch_15ed equ 0x46bfd
bunch_branch_15fa equ 0x46c0a
bunch_branch_161c equ 0x46c2c
bunch_branch_164e equ 0x46c5e
bunch_branch_168e equ 0x46c9e
bunch_branch_168f equ 0x46c9f
bunch_branch_1720 equ 0x46d30
bunch_branch_1741 equ 0x46d51
bunch_branch_175e equ 0x46d6e
bunch_branch_1762 equ 0x46d72
bunch_branch_17cc equ 0x46ddc
bunch_branch_17e1 equ 0x46df1
bunch_branch_1834 equ 0x46e44
bunch_branch_1874 equ 0x46e84
bunch_branch_18b2 equ 0x46ec2
bunch_branch_18de equ 0x46eee
bunch_branch_191e equ 0x46f2e
bunch_branch_1939 equ 0x46f49
bunch_branch_1966 equ 0x46f76
bunch_branch_199e equ 0x46fae
bunch_branch_19f0 equ 0x47000
bunch_branch_1a07 equ 0x47017
bunch_branch_1a47 equ 0x47057
bunch_branch_1a64 equ 0x47074
bunch_branch_1a89 equ 0x47099
bunch_branch_1ab1 equ 0x470c1
bunch_branch_1aea equ 0x470fa
bunch_branch_1aeb equ 0x470fb
bunch_branch_1b04 equ 0x47114
bunch_branch_1b1c equ 0x4712c
bunch_branch_1b81 equ 0x47191
bunch_branch_1b87 equ 0x47197
bunch_branch_1b8e equ 0x4719e
bunch_branch_1b9b equ 0x471ab
bunch_branch_1bdb equ 0x471eb
bunch_branch_1c1b equ 0x4722b
bunch_branch_1c55 equ 0x47265
bunch_branch_1c9b equ 0x472ab
bunch_branch_1ced equ 0x472fd
bunch_branch_1d04 equ 0x47314
bunch_branch_1d44 equ 0x47354
bunch_branch_1d58 equ 0x47368
bunch_branch_1d82 equ 0x47392
bunch_branch_1dac equ 0x473bc
bunch_branch_1dad equ 0x473bd
bunch_branch_1e18 equ 0x47428
bunch_branch_1e8d equ 0x4749d
bunch_branch_1e93 equ 0x474a3
bunch_branch_1eb1 equ 0x474c1
bunch_branch_1eb2 equ 0x474c2
bunch_branch_1eb6 equ 0x474c6
bunch_branch_1eea equ 0x474fa
bunch_branch_1ef6 equ 0x47506
bunch_branch_1f06 equ 0x47516

section .bunch_45610 align=1 vstart=0x45610 follows=.text
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    sub esp, 0x58
    push eax

section .bunch_4565f align=1 vstart=0x4565f follows=.bunch_45610
    jmp short bunch_test_plane_scan

section .bunch_456b2 align=1 vstart=0x456b2 follows=.bunch_4565f
    jge short bunch_calculate_plane_bounds

section .bunch_456c2 align=1 vstart=0x456c2 follows=.bunch_456b2
    je near bunch_select_floor_renderer

section .bunch_456da align=1 vstart=0x456da follows=.bunch_456c2
    jne short bunch_branch_0f9

section .bunch_45704 align=1 vstart=0x45704 follows=.bunch_456da
    jmp near bunch_select_floor_renderer

section .bunch_45716 align=1 vstart=0x45716 follows=.bunch_45704
    jne short bunch_branch_133

section .bunch_4573e align=1 vstart=0x4573e follows=.bunch_45716
    jmp near bunch_select_floor_renderer
    mov eax, dword [globalhoriz]
    mov ebx, dword [engine_286b8c]
    mov dword [esp + 0xc], eax
    cmp ebx, 0x10000
    je short bunch_branch_16e
    mov eax, dword [engine_286af4]
    mov edx, dword [esp + 0xc]
    sar eax, 1
    sub edx, eax
    mov eax, edx
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [engine_286af4]
    sar edx, 1
    add eax, edx
    mov dword [globalhoriz], eax
    mov edx, dword [esp + 0x24]
    xor eax, eax
    mov al, byte [edx + 0x15]
    xor ecx, ecx
    mov dword [globalpal], eax
    mov dword [globalorientation], ecx
    mov ax, word [edx + 0x10]
    mov word [globalpicnum], ax
    cwde
    test eax, 0xfffff000
    je short bunch_branch_19f
    xor edx, edx
    mov word [globalpicnum], dx
    mov eax, dword [esp + 0x24]
    movsx eax, byte [eax + 0x14]
    mov dword [globalshade], eax
    mov eax, dword [engine_286aa0]
    mov dword [globvis], eax
    mov eax, dword [esp + 0x24]
    mov dh, byte [eax + 0x20]
    test dh, dh
    je short bunch_branch_1d9
    mov al, dh
    xor ebx, ebx
    add al, 0x10
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax
    mov edx, dword [esp + 0x24]
    xor eax, eax
    mov al, byte [edx + 0x16]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x17]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_213
    movsx edx, word [esp + 0x1c]
    call animateoffs
    add word [globalpicnum], ax
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + tilesizy]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short bunch_branch_24b
    inc word [engine_289146]
    mov eax, 0x20
    mov si, word [engine_289146]
    movsx edx, word [globalpicnum]
    mov edi, dword [engine_286b88]
    sub eax, esi
    movsx edx, word [nosplit edx*2 + tilesizy]
    mov word [engine_289146], ax
    sar edx, 1
    movsx ecx, ax
    mov eax, dword [globalypanning]
    add edx, edi
    shl eax, 0x18
    shl edx, cl
    movsx ecx, word [engine_289146]
    add edx, eax
    mov eax, 8
    sub ecx, 0x13
    mov bh, byte [engine_286a85]
    shl eax, cl
    mov dword [globalzd], edx
    mov dword [globalyscale], eax
    test bh, 1
    je short bunch_branch_2c1
    mov ebp, eax
    mov eax, edx
    neg ebp
    neg eax
    mov dword [globalyscale], ebp
    mov dword [globalzd], eax
    movsx eax, word [globalpicnum]
    mov al, byte [eax + picsiz]
    and al, 0xf
    mov edx, 0xb
    and eax, 0xff
    sub edx, eax
    movsx eax, word [engine_289150]
    sub edx, eax
    mov eax, dword [esp]
    mov esi, 0xffffffff
    movsx eax, word [nosplit eax*2 + bunchfirst]
    mov dword [esp + 8], edx
    jmp near bunch_branch_599
    movsx eax, word [nosplit ebx*2 + scan_wall_index]
    mov ebx, eax
    shl ebx, 5
    mov dword [esp + 0x28], eax
    movsx eax, word [ebx + engine_2310ac]
    mov dword [esp + 0x20], eax
    cmp eax, -1
    je short bunch_branch_34b
    mov ecx, eax
    shl eax, 2
    add eax, ecx
    mov ax, word [eax*8 + engine_27c3ac]
    xor ah, ah
    and al, 1
    cwde
    test eax, eax
    je short bunch_branch_34b
    mov ax, word [ebx + engine_2310ae]
    xor ah, ah
    and al, 0x20
    cwde
    test eax, eax
    jle near bunch_branch_476
    cmp esi, -1
    jne short bunch_branch_35b
    mov esi, dword [esp + 0x40]
    mov esi, dword [esi*4 + xb1]
    mov edi, dword [esp + 0x40]
    mov al, byte [engine_2891da]
    shl edi, 2
    test al, al
    jne short bunch_branch_3b5
    mov edi, dword [edi + xb1]
    jmp short bunch_branch_3a6
    mov ecx, dword [engine_286b08]
    mov eax, edi
    mov ebx, dword [engine_286b04]
    sub eax, ecx
    imul ebx
    shrd eax, edx, 0x17
    movsx edx, word [engine_289148]
    add edx, eax
    mov cl, byte [esp + 8]
    and edx, 0x7ff
    inc edi
    sar edx, cl
    mov dword [edi*4 + engine_19ffdc], edx
    mov eax, dword [esp + 0x40]
    cmp edi, dword [eax*4 + xb2]
    jle short bunch_branch_373
    jmp short bunch_branch_3ef
    mov cl, byte [esp + 8]
    mov edi, dword [edi + xb1]
    jmp short bunch_branch_3e2
    movsx eax, word [engine_289148]
    movsx edx, word [nosplit edi*2 + engine_1dcde0]
    add edx, eax
    and edx, 0x7ff
    inc edi
    sar edx, cl
    mov dword [edi*4 + engine_19ffdc], edx
    mov edx, dword [esp + 0x40]
    cmp edi, dword [edx*4 + xb2]
    jle short bunch_branch_3c1
    xor eax, eax
    mov edi, dword [esp + 0x40]
    mov al, byte [engine_2891da]
    shl edi, 2
    cmp eax, 2
    jne short bunch_branch_44b
    mov edi, dword [edi + xb1]
    jmp short bunch_branch_439
    movsx eax, word [nosplit edi*2 + engine_1dcde0]
    add eax, 0x200
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    mov ebx, dword [engine_286b14]
    cwde
    inc edi
    imul ebx
    shrd eax, edx, 0xe
    mov dword [edi*4 + engine_1a4adc], eax
    mov eax, dword [esp + 0x40]
    cmp edi, dword [eax*4 + xb2]
    jle short bunch_branch_40a
    jmp near bunch_branch_58d
    mov edx, dword [engine_286b14]
    mov ebp, dword [edi + xb1]
    mov eax, dword [edi + xb2]
    mov edi, ebp
    sub eax, ebp
    shl edi, 2
    lea ecx, [eax + 1]
    add edi, engine_1a4ae0
    mov eax, edx
    rep stosd
    jmp near bunch_branch_58d
    test esi, esi
    jl near bunch_branch_58d
    movsx eax, word [globalpicnum]
    mov dword [esp + 0x38], eax
    mov al, byte [eax + picsiz]
    and al, 0xf
    and eax, 0xff
    mov dword [esp + 0x34], eax
    mov edi, dword [esp + 0x40]
    mov cl, byte [esp + 0x34]
    mov eax, dword [edx + engine_19ffe0]
    mov edi, dword [edi*4 + xb1]
    sar eax, cl
    mov ebx, dword [esp + 0x38]
    mov ax, word [nosplit eax*2 + engine_1ed1a0]
    mov ebp, dword [edi*4 + engine_19ffdc]
    add ebx, eax
    mov eax, dword [edx + engine_19ffe0]
    xor eax, ebp
    sar eax, cl
    mov word [globalpicnum], bx
    test eax, eax
    jne short bunch_branch_4f9
    push engine_19ffe0
    mov ecx, upper_clip_edge
    mov ebx, upper_plane_edge
    push engine_1a4ae0
    lea edx, [edi - 1]
    mov eax, esi
    jmp near bunch_branch_579
    mov edi, esi
    mov eax, dword [esp + 0x40]
    lea edx, [esi - 1]
    cmp esi, dword [eax*4 + xb1]
    jge short bunch_branch_55f
    mov cl, byte [esp + 0x34]
    mov eax, dword [esi*4 + engine_19ffe0]
    sar eax, cl
    mov ebx, dword [esp + 0x38]
    movsx eax, word [nosplit eax*2 + engine_1ed1a0]
    add ebx, eax
    movsx eax, word [globalpicnum]
    mov dword [esp + 4], ebx
    cmp eax, ebx
    je short bunch_branch_55c
    push engine_19ffe0
    mov ecx, upper_clip_edge
    push engine_1a4ae0
    mov ebx, upper_plane_edge
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 4]
    mov edi, esi
    mov word [globalpicnum], ax
    inc esi
    jmp short bunch_branch_4fb
    cmp edi, esi
    jge short bunch_branch_57e
    push engine_19ffe0
    mov ecx, upper_clip_edge
    push engine_1a4ae0
    mov ebx, upper_plane_edge
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 0x38]
    mov esi, 0xffffffff
    mov word [globalpicnum], ax
    mov eax, dword [esp + 0x40]
    movsx eax, word [nosplit eax*2 + scan_next]
    mov dword [esp + 0x40], eax
    mov edx, esi
    mov ebx, dword [esp + 0x40]
    shl edx, 2
    test ebx, ebx
    jge near bunch_branch_2fe
    test esi, esi
    jl near bunch_branch_6d3
    movsx eax, word [globalpicnum]
    mov dword [esp + 0x38], eax
    mov al, byte [eax + picsiz]
    and al, 0xf
    and eax, 0xff
    mov dword [esp + 0x34], eax
    mov cl, byte [esp + 0x34]
    mov eax, dword [edx + engine_19ffe0]
    sar eax, cl
    mov ebx, dword [esp + 0x38]
    mov ax, word [nosplit eax*2 + engine_1ed1a0]
    add ebx, eax
    mov eax, dword [esp]
    movsx edi, word [nosplit eax*2 + bunchlast]
    shl edi, 2
    mov word [globalpicnum], bx
    mov ebx, dword [edi + xb2]
    mov eax, dword [edx + engine_19ffe0]
    xor eax, dword [ebx*4 + engine_19ffe0]
    mov cl, byte [esp + 0x34]
    sar eax, cl
    test eax, eax
    jne short bunch_branch_63b
    push engine_19ffe0
    mov ecx, upper_clip_edge
    mov edx, ebx
    push engine_1a4ae0
    mov eax, esi
    mov ebx, upper_plane_edge
    jmp near bunch_branch_6c4
    mov edi, esi
    mov eax, dword [esp]
    movsx eax, word [nosplit eax*2 + bunchlast]
    cmp esi, dword [eax*4 + xb2]
    jg short bunch_branch_6a8
    mov cl, byte [esp + 0x34]
    mov eax, dword [esi*4 + engine_19ffe0]
    sar eax, cl
    mov edx, dword [esp + 0x38]
    movsx eax, word [nosplit eax*2 + engine_1ed1a0]
    add edx, eax
    movsx eax, word [globalpicnum]
    mov dword [esp + 4], edx
    cmp eax, edx
    je short bunch_branch_6a5
    push engine_19ffe0
    mov ecx, upper_clip_edge
    mov ebx, upper_plane_edge
    push engine_1a4ae0
    lea edx, [esi - 1]
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 4]
    mov edi, esi
    mov word [globalpicnum], ax
    inc esi
    jmp short bunch_branch_63d
    cmp edi, esi
    jg short bunch_branch_6c9
    push engine_19ffe0
    mov ecx, upper_clip_edge
    mov ebx, upper_plane_edge
    push engine_1a4ae0
    mov edx, esi
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 0x38]
    mov word [globalpicnum], ax
    mov eax, dword [esp + 0xc]
    mov dword [globalhoriz], eax

section .bunch_45cfa align=1 vstart=0x45cfa follows=.bunch_4573e
    je near bunch_branch_d16

section .bunch_45d12 align=1 vstart=0x45d12 follows=.bunch_45cfa
    jne short bunch_branch_734

section .bunch_45d3f align=1 vstart=0x45d3f follows=.bunch_45d12
    jmp near bunch_branch_d16

section .bunch_45d51 align=1 vstart=0x45d51 follows=.bunch_45d3f
    jne short bunch_branch_76e

section .bunch_45d79 align=1 vstart=0x45d79 follows=.bunch_45d51
    jmp near bunch_branch_d16
    mov eax, dword [globalhoriz]
    mov ebx, dword [engine_286b8c]
    mov dword [esp + 0xc], eax
    cmp ebx, 0x10000
    je short bunch_branch_7a9
    mov eax, dword [engine_286af4]
    mov edx, dword [esp + 0xc]
    sar eax, 1
    sub edx, eax
    mov eax, edx
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [engine_286af4]
    sar edx, 1
    add eax, edx
    mov dword [globalhoriz], eax
    mov edx, dword [esp + 0x24]
    xor eax, eax
    mov al, byte [edx + 0x1d]
    xor ecx, ecx
    mov dword [globalpal], eax
    mov dword [globalorientation], ecx
    mov ax, word [edx + 0x18]
    mov word [globalpicnum], ax
    cwde
    test eax, 0xfffff000
    je short bunch_branch_7da
    xor edi, edi
    mov word [globalpicnum], di
    mov eax, dword [esp + 0x24]
    movsx eax, byte [eax + 0x1c]
    mov dword [globalshade], eax
    mov eax, dword [engine_286aa0]
    mov dword [globvis], eax
    mov eax, dword [esp + 0x24]
    mov dl, byte [eax + 0x20]
    test dl, dl
    je short bunch_branch_814
    mov al, dl
    xor ebx, ebx
    add al, 0x10
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax
    mov edx, dword [esp + 0x24]
    xor eax, eax
    mov al, byte [edx + 0x1e]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x1f]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_84e
    movsx edx, word [esp + 0x1c]
    call animateoffs
    add word [globalpicnum], ax
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + tilesizy]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short bunch_branch_886
    inc word [engine_289146]
    mov eax, 0x20
    mov cx, word [engine_289146]
    movsx edx, word [globalpicnum]
    mov edi, dword [engine_286b88]
    sub eax, ecx
    movsx edx, word [nosplit edx*2 + tilesizy]
    mov word [engine_289146], ax
    sar edx, 1
    movsx ecx, ax
    mov eax, dword [globalypanning]
    add edx, edi
    shl eax, 0x18
    shl edx, cl
    movsx ecx, word [engine_289146]
    add edx, eax
    mov eax, 8
    sub ecx, 0x13
    mov bh, byte [engine_286a85]
    shl eax, cl
    mov dword [globalzd], edx
    mov dword [globalyscale], eax
    test bh, 1
    je short bunch_branch_8fc
    mov ebp, eax
    mov eax, edx
    neg ebp
    neg eax
    mov dword [globalyscale], ebp
    mov dword [globalzd], eax
    movsx eax, word [globalpicnum]
    mov al, byte [eax + picsiz]
    and al, 0xf
    mov edx, 0xb
    and eax, 0xff
    sub edx, eax
    movsx eax, word [engine_289150]
    sub edx, eax
    mov eax, dword [esp]
    mov esi, 0xffffffff
    movsx eax, word [nosplit eax*2 + bunchfirst]
    mov dword [esp + 8], edx
    jmp near bunch_branch_bd3
    movsx eax, word [nosplit ebx*2 + scan_wall_index]
    mov ebx, eax
    shl ebx, 5
    mov dword [esp + 0x28], eax
    movsx eax, word [ebx + engine_2310ac]
    mov dword [esp + 0x20], eax
    cmp eax, -1
    je short bunch_branch_986
    mov ecx, eax
    shl eax, 2
    add eax, ecx
    mov ax, word [eax*8 + engine_27c3ae]
    xor ah, ah
    and al, 1
    cwde
    test eax, eax
    je short bunch_branch_986
    mov ax, word [ebx + engine_2310ae]
    xor ah, ah
    and al, 0x20
    cwde
    test eax, eax
    jle near bunch_branch_ab2
    cmp esi, -1
    jne short bunch_branch_996
    mov esi, dword [esp + 0x40]
    mov esi, dword [esi*4 + xb1]
    mov edi, dword [esp + 0x40]
    mov cl, byte [engine_2891da]
    shl edi, 2
    test cl, cl
    jne short bunch_branch_9f1
    mov edi, dword [edi + xb1]
    jmp short bunch_branch_9e2
    mov ecx, dword [engine_286b08]
    mov eax, edi
    mov ebx, dword [engine_286b04]
    sub eax, ecx
    imul ebx
    shrd eax, edx, 0x17
    movsx edx, word [engine_289148]
    add edx, eax
    mov cl, byte [esp + 8]
    and edx, 0x7ff
    inc edi
    sar edx, cl
    mov dword [edi*4 + engine_19ffdc], edx
    mov edx, dword [esp + 0x40]
    cmp edi, dword [edx*4 + xb2]
    jle short bunch_branch_9af
    jmp short bunch_branch_a2b
    mov cl, byte [esp + 8]
    mov edi, dword [edi + xb1]
    jmp short bunch_branch_a1e
    movsx edx, word [engine_289148]
    movsx eax, word [nosplit edi*2 + engine_1dcde0]
    add edx, eax
    and edx, 0x7ff
    inc edi
    sar edx, cl
    mov dword [edi*4 + engine_19ffdc], edx
    mov eax, dword [esp + 0x40]
    cmp edi, dword [eax*4 + xb2]
    jle short bunch_branch_9fd
    xor eax, eax
    mov edi, dword [esp + 0x40]
    mov al, byte [engine_2891da]
    shl edi, 2
    cmp eax, 2
    jne short bunch_branch_a87
    mov edi, dword [edi + xb1]
    jmp short bunch_branch_a75
    movsx eax, word [nosplit edi*2 + engine_1dcde0]
    add eax, 0x200
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    mov ebx, dword [engine_286b14]
    cwde
    inc edi
    imul ebx
    shrd eax, edx, 0xe
    mov dword [edi*4 + engine_1a4adc], eax
    mov eax, dword [esp + 0x40]
    cmp edi, dword [eax*4 + xb2]
    jle short bunch_branch_a46
    jmp near bunch_branch_bc7
    mov edx, dword [engine_286b14]
    mov ebp, dword [edi + xb1]
    mov eax, dword [edi + xb2]
    mov edi, ebp
    sub eax, ebp
    shl edi, 2
    lea ecx, [eax + 1]
    add edi, engine_1a4ae0
    mov eax, edx
    rep stosd
    jmp near bunch_branch_bc7
    test esi, esi
    jl near bunch_branch_bc7
    movsx eax, word [globalpicnum]
    mov dword [esp + 0x38], eax
    mov al, byte [eax + picsiz]
    and al, 0xf
    and eax, 0xff
    mov dword [esp + 0x34], eax
    mov cl, byte [esp + 0x34]
    mov eax, dword [edx + engine_19ffe0]
    sar eax, cl
    mov ebx, dword [esp + 0x38]
    mov ax, word [nosplit eax*2 + engine_1ed1a0]
    add ebx, eax
    mov eax, dword [esp + 0x40]
    mov edi, dword [eax*4 + xb1]
    mov eax, dword [edx + engine_19ffe0]
    xor eax, dword [edi*4 + engine_19ffdc]
    sar eax, cl
    mov word [globalpicnum], bx
    test eax, eax
    jne short bunch_branch_b33
    push engine_19ffe0
    mov ecx, lower_clip_edge
    mov ebx, lower_plane_edge
    push engine_1a4ae0
    lea edx, [edi - 1]
    mov eax, esi
    jmp near bunch_branch_bb3
    mov edi, esi
    mov eax, dword [esp + 0x40]
    lea edx, [esi - 1]
    cmp esi, dword [eax*4 + xb1]
    jge short bunch_branch_b99
    mov cl, byte [esp + 0x34]
    mov ebp, dword [esi*4 + engine_19ffe0]
    sar ebp, cl
    mov ebx, dword [esp + 0x38]
    movsx eax, word [nosplit ebp*2 + engine_1ed1a0]
    add ebx, eax
    movsx eax, word [globalpicnum]
    mov dword [esp + 4], ebx
    cmp eax, ebx
    je short bunch_branch_b96
    push engine_19ffe0
    mov ecx, lower_clip_edge
    push engine_1a4ae0
    mov ebx, lower_plane_edge
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 4]
    mov edi, esi
    mov word [globalpicnum], ax
    inc esi
    jmp short bunch_branch_b35
    cmp edi, esi
    jge short bunch_branch_bb8
    push engine_19ffe0
    mov ecx, lower_clip_edge
    push engine_1a4ae0
    mov ebx, lower_plane_edge
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 0x38]
    mov esi, 0xffffffff
    mov word [globalpicnum], ax
    mov eax, dword [esp + 0x40]
    movsx eax, word [nosplit eax*2 + scan_next]
    mov dword [esp + 0x40], eax
    mov edx, esi
    mov ebx, dword [esp + 0x40]
    shl edx, 2
    test ebx, ebx
    jge near bunch_branch_939
    test esi, esi
    jl near bunch_branch_d0d
    movsx eax, word [globalpicnum]
    mov dword [esp + 0x38], eax
    mov al, byte [eax + picsiz]
    and al, 0xf
    and eax, 0xff
    mov dword [esp + 0x34], eax
    mov cl, byte [esp + 0x34]
    mov eax, dword [edx + engine_19ffe0]
    sar eax, cl
    mov ebx, dword [esp + 0x38]
    mov ax, word [nosplit eax*2 + engine_1ed1a0]
    add ebx, eax
    mov eax, dword [esp]
    movsx edi, word [nosplit eax*2 + bunchlast]
    shl edi, 2
    mov word [globalpicnum], bx
    mov ebx, dword [edi + xb2]
    mov eax, dword [edx + engine_19ffe0]
    xor eax, dword [ebx*4 + engine_19ffe0]
    mov cl, byte [esp + 0x34]
    sar eax, cl
    test eax, eax
    jne short bunch_branch_c75
    push engine_19ffe0
    mov ecx, lower_clip_edge
    mov edx, ebx
    push engine_1a4ae0
    mov eax, esi
    mov ebx, lower_plane_edge
    jmp near bunch_branch_cfe
    mov edi, esi
    mov eax, dword [esp]
    movsx eax, word [nosplit eax*2 + bunchlast]
    cmp esi, dword [eax*4 + xb2]
    jg short bunch_branch_ce2
    mov cl, byte [esp + 0x34]
    mov eax, dword [esi*4 + engine_19ffe0]
    sar eax, cl
    mov edx, dword [esp + 0x38]
    movsx eax, word [nosplit eax*2 + engine_1ed1a0]
    add edx, eax
    movsx eax, word [globalpicnum]
    mov dword [esp + 4], edx
    cmp eax, edx
    je short bunch_branch_cdf
    push engine_19ffe0
    mov ecx, lower_clip_edge
    mov ebx, lower_plane_edge
    push engine_1a4ae0
    lea edx, [esi - 1]
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 4]
    mov edi, esi
    mov word [globalpicnum], ax
    inc esi
    jmp short bunch_branch_c77
    cmp edi, esi
    jg short bunch_branch_d03
    push engine_19ffe0
    mov ecx, lower_clip_edge
    mov ebx, lower_plane_edge
    push engine_1a4ae0
    mov edx, esi
    mov eax, edi
    call wallscan
    mov eax, dword [esp + 0x38]
    mov word [globalpicnum], ax
    mov eax, dword [esp + 0xc]
    mov dword [globalhoriz], eax
    mov eax, dword [esp]
    movsx eax, word [nosplit eax*2 + bunchfirst]
    jmp near bunch_branch_1ef6
    mov ebp, dword [ebx*4 + xb2]
    mov eax, dword [ebx*4 + xb1]
    mov dx, word [nosplit ebp*2 + upper_plane_edge]
    mov si, word [nosplit ebp*2 + lower_clip_edge]
    mov dword [esp + 0x30], eax
    cmp dx, si
    jl short bunch_branch_d70
    mov esi, eax
    jmp short bunch_branch_d64
    mov ax, word [nosplit esi*2 + upper_plane_edge]
    cmp ax, word [nosplit esi*2 + lower_clip_edge]
    jl short bunch_branch_d68
    inc esi
    cmp esi, ebp
    jl short bunch_branch_d51
    cmp esi, ebp
    jge near bunch_branch_1eea
    mov eax, dword [esp + 0x40]
    movsx eax, word [nosplit eax*2 + scan_wall_index]
    mov edx, wall
    mov dword [esp + 0x28], eax
    shl eax, 5
    add edx, eax
    movsx eax, word [edx + 0xc]
    mov dword [esp + 0x3c], edx
    mov dword [esp + 0x20], eax
    mov edx, eax
    shl eax, 2
    add eax, edx
    mov edx, sector
    shl eax, 3
    add edx, eax
    mov eax, dword [engine_140b1]
    xor ecx, ecx
    mov dword [esp + 0x14], eax
    movsx eax, word [engine_28914e]
    mov dword [esp + 0x18], ecx
    mov dword [esp + 0x10], eax
    movsx eax, word [engine_28912a]
    mov dword [esp + 0x2c], edx
    cmp eax, 2
    jne near bunch_branch_e8b
    mov esi, dword [esp + 0x30]
    mov eax, dword [engine_14187]
    cmp eax, esi
    jl near bunch_branch_e8b
    cmp ebp, eax
    jl near bunch_branch_e8b
    add eax, eax
    mov ebx, dword [engine_2863cc]
    movsx edx, word [eax + upper_clip_edge]
    cmp edx, ebx
    jl short bunch_branch_e28
    mov eax, dword [esp + 0x1c]
    mov word [engine_289124], ax
    mov eax, dword [esp + 0x28]
    mov word [engine_289128], ax
    mov eax, 1
    mov word [engine_289122], ax
    mov word [engine_28912a], ax
    jmp short bunch_branch_e8b
    movsx eax, word [eax + lower_plane_edge]
    cmp eax, ebx
    jg short bunch_branch_e5b
    mov eax, dword [esp + 0x1c]
    mov esi, 2
    mov edi, 1
    mov word [engine_289124], ax
    mov word [engine_289122], si
    mov eax, dword [esp + 0x28]
    mov word [engine_28912a], di
    jmp short bunch_branch_e85
    cmp dword [esp + 0x20], 0
    jge short bunch_branch_e8b
    mov eax, dword [esp + 0x1c]
    mov ecx, 1
    xor ebx, ebx
    mov word [engine_289124], ax
    mov word [engine_289122], bx
    mov eax, dword [esp + 0x28]
    mov word [engine_28912a], cx
    mov word [engine_289128], ax
    cmp dword [esp + 0x20], 0
    jge near bunch_branch_10bb
    mov eax, dword [esp + 0x3c]
    movsx eax, word [eax + 0xe]
    mov dword [globalorientation], eax
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0x10]
    mov word [globalpicnum], ax
    cwde
    test eax, 0xfffff000
    je short bunch_branch_ec2
    xor ecx, ecx
    mov word [globalpicnum], cx
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x18]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x19]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_f02
    movsx edx, word [esp + 0x28]
    add edx, 0x4000
    call animateoffs
    add word [globalpicnum], ax
    mov eax, dword [esp + 0x3c]
    movsx eax, byte [eax + 0x14]
    mov dword [globalshade], eax
    mov eax, dword [engine_286a9c]
    mov dword [globvis], eax
    mov eax, dword [esp + 0x24]
    mov bh, byte [eax + 0x20]
    test bh, bh
    je short bunch_branch_f3c
    mov al, bh
    add al, 0x10
    xor ebx, ebx
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x15]
    mov dword [globalpal], eax
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + tilesizy]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short bunch_branch_f82
    inc word [engine_289146]
    mov eax, 0x20
    mov dx, word [engine_289146]
    sub eax, edx
    mov word [engine_289146], ax
    mov edx, dword [esp + 0x3c]
    movsx ecx, word [engine_289146]
    xor eax, eax
    sub ecx, 0x13
    mov al, byte [edx + 0x17]
    shl eax, cl
    mov cl, byte [globalorientation]
    mov dword [globalyscale], eax
    test cl, 4
    jne short bunch_branch_fd4
    mov edx, dword [esp + 0x24]
    mov eax, dword [engine_286ad8]
    mov ebx, dword [edx + 4]
    mov ecx, dword [globalyscale]
    sub eax, ebx
    imul eax, ecx
    jmp short bunch_branch_feb
    mov edx, dword [esp + 0x24]
    mov eax, dword [engine_286ad8]
    mov edi, dword [edx + 8]
    mov edx, dword [globalyscale]
    sub eax, edi
    imul eax, edx
    shl eax, 8
    mov dword [globalzd], eax
    mov eax, dword [globalypanning]
    mov esi, dword [globalzd]
    shl eax, 0x18
    add esi, eax
    mov ch, byte [engine_286a85]
    mov dword [globalzd], esi
    test ch, 1
    je short bunch_branch_102b
    mov edi, dword [globalyscale]
    mov eax, esi
    neg edi
    neg eax
    mov dword [globalyscale], edi
    mov dword [globalzd], eax
    cmp dword [esp + 0x18], 0
    jne short bunch_branch_103f
    mov edx, dword [esp + 0x3c]
    mov eax, dword [esp + 0x40]
    call prepwall
    push lwall
    mov ecx, lower_plane_edge
    mov ebx, upper_clip_edge
    mov eax, dword [esp + 0x34]
    push swall
    mov edx, ebp
    mov esi, dword [esp + 0x38]
    call wallscan
    mov ebx, 1
    jmp short bunch_branch_1094
    lea edi, [esi + esi]
    mov ax, word [edi + upper_plane_edge]
    cmp ax, word [edi + lower_clip_edge]
    jg short bunch_branch_1093
    xor ecx, ecx
    mov word [edi + upper_plane_edge], bx
    mov word [edi + lower_clip_edge], cx
    sub word [engine_289134], bx
    inc esi
    cmp esi, ebp
    jle short bunch_branch_1069
    mov eax, dword [engine_140b1]
    inc eax
    mov edx, dword [esp + 0x40]
    xor cl, cl
    mov dword [eax*4 + engine_1d555c], edx
    mov byte [eax + engine_1db5df], cl
    mov dword [engine_140b1], eax
    jmp near bunch_branch_1e18
    mov eax, dword [esp + 0x2c]
    mov edx, dword [esp + 0x2c]
    mov eax, dword [eax + 4]
    cmp eax, dword [edx + 8]
    jne short bunch_branch_1125
    mov eax, dword [esp + 0x2c]
    movsx edx, word [edx + 0xc]
    movsx eax, word [eax + 0xe]
    or eax, edx
    test al, 2
    je short bunch_branch_10f9
    mov eax, dword [esp + 0x2c]
    mov edx, dword [esp + 0x2c]
    mov ax, word [eax + 0x12]
    mov bx, word [edx + 0x1a]
    cmp ax, bx
    sete al
    mov byte [esp + 0x50], al
    jmp short bunch_branch_10fe
    mov byte [esp + 0x50], 1
    cmp byte [esp + 0x50], 0
    je short bunch_branch_112b
    mov eax, dword [engine_140b1]
    mov edx, dword [esp + 0x40]
    mov dword [eax*4 + engine_1d5560], edx
    inc eax
    xor dl, dl
    mov dword [engine_140b1], eax
    mov byte [eax + engine_1db5df], dl
    jmp short bunch_branch_112b
    xor ch, ch
    mov byte [esp + 0x50], ch
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 0x10
    cwde
    test eax, eax
    je short bunch_branch_115a
    mov dx, word [engine_28914c]
    mov ebx, dword [esp + 0x40]
    movsx eax, dx
    inc edx
    mov word [nosplit eax*2 + engine_19b6e0], bx
    mov word [engine_28914c], dx
    mov al, byte [esp + 0x58]
    and al, 1
    and eax, 0xff
    je short bunch_branch_117c
    mov eax, dword [esp + 0x2c]
    mov ax, word [eax + 0xc]
    xor ah, ah
    and al, 1
    cwde
    test eax, eax
    jne near bunch_branch_15fa
    mov eax, dword [esp + 0x2c]
    mov edx, dword [esp + 0x24]
    mov eax, dword [eax + 4]
    cmp eax, dword [edx + 4]
    jg near bunch_branch_1279
    xor edx, edx
    mov eax, dword [esp + 0x2c]
    mov dl, byte [esp + 0x58]
    movsx eax, word [eax + 0xc]
    or eax, edx
    test al, 2
    jne near bunch_branch_1279
    mov esi, dword [esp + 0x30]
    jmp short bunch_branch_11e8
    lea edi, [esi + esi]
    mov ax, word [edi + upper_plane_edge]
    mov bx, word [edi + lower_clip_edge]
    cmp ax, bx
    jg short bunch_branch_11e7
    mov ax, word [edi + upper_clip_edge]
    cmp ax, word [edi + upper_plane_edge]
    jle short bunch_branch_11e7
    mov word [edi + upper_plane_edge], ax
    cmp ax, bx
    jle short bunch_branch_11e7
    dec word [engine_289134]
    inc esi
    cmp esi, ebp
    jle short bunch_branch_11ae
    mov eax, dword [esp + 0x2c]
    mov edx, dword [esp + 0x24]
    mov eax, dword [eax + 4]
    cmp eax, dword [edx + 4]
    jge near bunch_branch_15fa
    cmp byte [esp + 0x50], 0
    jne near bunch_branch_15fa
    mov ecx, dword [esp + 0x30]
    mov eax, ebp
    sub eax, ecx
    inc eax
    movsx edx, word [engine_28914e]
    mov dword [esp + 0x44], eax
    add eax, edx
    cmp eax, 0xc800
    jge near bunch_branch_15fa
    mov cl, 1
    mov edi, engine_1a8960
    mov esi, dword [esp + 0x30]
    mov eax, dword [engine_140b1]
    mov bx, word [engine_28914e]
    add edx, edx
    mov word [nosplit eax*2 + engine_1da560], bx
    mov byte [eax + engine_1db5e0], cl
    inc eax
    add edi, edx
    add esi, esi
    mov ebx, dword [esp + 0x40]
    mov ecx, dword [esp + 0x44]
    mov dword [engine_140b1], eax
    add esi, upper_plane_edge
    add ecx, ecx
    mov dword [eax*4 + engine_1d555c], ebx
    jmp near bunch_branch_15e0
    mov ebx, dword [esp + 0x20]
    mov edx, dword [esp + 0x40]
    mov eax, dwall
    xor ecx, ecx
    call wallmost
    mov eax, dword [esp + 0x30]
    mov dword [esp + 0x44], eax
    jmp short bunch_branch_12b8
    lea esi, [ebx + ebx]
    mov ax, word [esi + dwall]
    mov cx, word [esi + lower_plane_edge]
    cmp ax, cx
    jle short bunch_branch_12b4
    mov word [esi + dwall], cx
    inc dword [esp + 0x44]
    mov ebx, dword [esp + 0x44]
    cmp ebp, ebx
    jge short bunch_branch_1297
    movsx eax, word [engine_28912a]
    cmp eax, 2
    jne short bunch_branch_1318
    mov ecx, dword [esp + 0x30]
    mov eax, dword [engine_14187]
    cmp eax, ecx
    jl short bunch_branch_1318
    cmp ebp, eax
    jl short bunch_branch_1318
    mov edi, dword [engine_2863cc]
    movsx eax, word [nosplit eax*2 + dwall]
    cmp eax, edi
    jl short bunch_branch_1318
    mov eax, dword [esp + 0x1c]
    mov ecx, 1
    xor ebx, ebx
    mov word [engine_289124], ax
    mov word [engine_289122], bx
    mov eax, dword [esp + 0x28]
    mov word [engine_28912a], cx
    mov word [engine_289128], ax
    mov eax, dword [esp + 0x3c]
    movsx eax, word [eax + 0xe]
    mov dword [globalorientation], eax
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0x10]
    mov word [globalpicnum], ax
    cwde
    test eax, 0xfffff000
    je short bunch_branch_1344
    xor esi, esi
    mov word [globalpicnum], si
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x18]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x19]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + tilesizy]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short bunch_branch_1394
    inc word [engine_289146]
    mov eax, 0x20
    mov dx, word [engine_289146]
    sub eax, edx
    mov word [engine_289146], ax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_13d0
    movsx edx, word [esp + 0x28]
    add edx, 0x4000
    call animateoffs
    add word [globalpicnum], ax
    mov eax, dword [esp + 0x3c]
    movsx eax, byte [eax + 0x14]
    mov dword [globalshade], eax
    mov eax, dword [engine_286a9c]
    mov dword [globvis], eax
    mov eax, dword [esp + 0x24]
    mov bh, byte [eax + 0x20]
    test bh, bh
    je short bunch_branch_140a
    mov al, bh
    add al, 0x10
    xor ebx, ebx
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x15]
    movsx ecx, word [engine_289146]
    mov dword [globalpal], eax
    xor eax, eax
    sub ecx, 0x13
    mov al, byte [edx + 0x17]
    shl eax, cl
    mov cl, byte [globalorientation]
    mov dword [globalyscale], eax
    test cl, 4
    jne short bunch_branch_1452
    mov edx, dword [esp + 0x2c]
    mov eax, dword [engine_286ad8]
    mov edi, dword [edx + 4]
    mov edx, dword [globalyscale]
    sub eax, edi
    imul eax, edx
    jmp short bunch_branch_1469
    mov edx, dword [esp + 0x24]
    mov eax, dword [engine_286ad8]
    mov ecx, dword [edx + 4]
    mov esi, dword [globalyscale]
    sub eax, ecx
    imul eax, esi
    shl eax, 8
    mov dword [globalzd], eax
    mov eax, dword [globalypanning]
    mov ebx, dword [globalzd]
    shl eax, 0x18
    add ebx, eax
    mov ch, byte [engine_286a85]
    mov dword [globalzd], ebx
    test ch, 1
    je short bunch_branch_14aa
    mov ecx, dword [globalyscale]
    mov esi, ebx
    neg ecx
    neg esi
    mov dword [globalyscale], ecx
    mov dword [globalzd], esi
    cmp dword [esp + 0x18], 0
    jne short bunch_branch_14c7
    mov eax, 1
    mov edx, dword [esp + 0x3c]
    mov dword [esp + 0x18], eax
    mov eax, dword [esp + 0x40]
    call prepwall
    push lwall
    mov ecx, dwall
    mov ebx, upper_clip_edge
    mov eax, dword [esp + 0x34]
    push swall
    mov edx, ebp
    mov esi, dword [esp + 0x38]
    call wallscan
    jmp short bunch_branch_154a
    lea edi, [esi + esi]
    mov ax, word [edi + upper_plane_edge]
    cmp ax, word [edi + lower_clip_edge]
    jg short bunch_branch_1549
    mov ax, word [edi + upper_clip_edge]
    mov bx, word [edi + dwall]
    cmp ax, bx
    jg short bunch_branch_1514
    mov eax, ebx
    cwde
    mov dword [esp + 0x44], eax
    lea edi, [esi + esi]
    mov edx, dword [esp + 0x44]
    movsx eax, word [edi + upper_plane_edge]
    cmp eax, edx
    jge short bunch_branch_1549
    mov eax, dword [esp + 0x44]
    mov cx, word [edi + lower_clip_edge]
    mov word [edi + upper_plane_edge], ax
    cmp ax, cx
    jle short bunch_branch_1549
    dec word [engine_289134]
    inc esi
    cmp esi, ebp
    jle short bunch_branch_14ec
    mov edx, dword [esp + 0x2c]
    mov eax, dword [engine_286ad8]
    cmp eax, dword [edx + 4]
    jge short bunch_branch_1563
    cmp byte [esp + 0x50], 0
    je short bunch_branch_157b
    xor edx, edx
    mov eax, dword [esp + 0x2c]
    mov dl, byte [esp + 0x58]
    movsx eax, word [eax + 0xc]
    or eax, edx
    test al, 2
    je near bunch_branch_15fa
    mov ecx, dword [esp + 0x30]
    mov eax, ebp
    sub eax, ecx
    inc eax
    movsx edx, word [engine_28914e]
    mov dword [esp + 0x44], eax
    add eax, edx
    cmp eax, 0xc800
    jge short bunch_branch_15fa
    mov ecx, dword [esp + 0x44]
    mov edi, engine_1a8960
    mov esi, dword [esp + 0x30]
    mov eax, dword [engine_140b1]
    mov bx, word [engine_28914e]
    add edx, edx
    mov word [nosplit eax*2 + engine_1da560], bx
    inc eax
    add ecx, ecx
    add edi, edx
    add esi, esi
    mov ebx, dword [esp + 0x40]
    mov dword [engine_140b1], eax
    mov dword [eax*4 + engine_1d555c], ebx
    mov bl, 1
    add esi, upper_plane_edge
    mov byte [eax + engine_1db5df], bl
    test cl, 1
    je short bunch_branch_15e6
    movsb
    shr ecx, 2
    jae short bunch_branch_15ed
    movsw
    rep movsd
    mov eax, dword [esp + 0x44]
    add word [engine_28914e], ax
    mov al, byte [esp + 0x4c]
    and al, 1
    and eax, 0xff
    je short bunch_branch_161c
    mov eax, dword [esp + 0x2c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 1
    cwde
    test eax, eax
    jne near bunch_branch_1b9b
    mov eax, dword [esp + 0x2c]
    mov edx, dword [esp + 0x24]
    mov eax, dword [eax + 8]
    cmp eax, dword [edx + 8]
    jl near bunch_branch_1720
    xor edx, edx
    mov eax, dword [esp + 0x2c]
    mov dl, byte [esp + 0x4c]
    movsx eax, word [eax + 0xe]
    or eax, edx
    test al, 2
    jne near bunch_branch_1720
    mov esi, dword [esp + 0x30]
    jmp short bunch_branch_168f
    lea edi, [esi + esi]
    mov ax, word [edi + upper_plane_edge]
    mov dx, word [edi + lower_clip_edge]
    cmp ax, dx
    jg short bunch_branch_168e
    mov ax, word [edi + lower_plane_edge]
    cmp ax, dx
    jge short bunch_branch_168e
    mov word [edi + lower_clip_edge], ax
    mov ax, word [edi + upper_plane_edge]
    cmp ax, word [edi + lower_clip_edge]
    jle short bunch_branch_168e
    dec word [engine_289134]
    inc esi
    cmp esi, ebp
    jle short bunch_branch_164e
    mov eax, dword [esp + 0x2c]
    mov edx, dword [esp + 0x24]
    mov eax, dword [eax + 8]
    cmp eax, dword [edx + 8]
    jle near bunch_branch_1b9b
    cmp byte [esp + 0x50], 0
    jne near bunch_branch_1b9b
    mov ecx, dword [esp + 0x30]
    mov eax, ebp
    sub eax, ecx
    inc eax
    movsx edx, word [engine_28914e]
    mov dword [esp + 0x44], eax
    add eax, edx
    cmp eax, 0xc800
    jge near bunch_branch_1b9b
    mov cl, 2
    mov edi, engine_1a8960
    mov esi, dword [esp + 0x30]
    mov eax, dword [engine_140b1]
    mov bx, word [engine_28914e]
    add edx, edx
    mov word [nosplit eax*2 + engine_1da560], bx
    mov byte [eax + engine_1db5e0], cl
    inc eax
    add edi, edx
    add esi, esi
    mov ebx, dword [esp + 0x40]
    mov ecx, dword [esp + 0x44]
    mov dword [engine_140b1], eax
    add esi, lower_clip_edge
    add ecx, ecx
    mov dword [eax*4 + engine_1d555c], ebx
    jmp near bunch_branch_1b81
    mov ecx, 1
    mov ebx, dword [esp + 0x20]
    mov edx, dword [esp + 0x40]
    mov eax, uwall
    call wallmost
    mov eax, dword [esp + 0x30]
    mov dword [esp + 0x44], eax
    jmp short bunch_branch_1762
    lea esi, [edi + edi]
    mov ax, word [esi + uwall]
    mov dx, word [esi + upper_clip_edge]
    cmp ax, dx
    jge short bunch_branch_175e
    mov word [esi + uwall], dx
    inc dword [esp + 0x44]
    mov edi, dword [esp + 0x44]
    cmp ebp, edi
    jge short bunch_branch_1741
    movsx eax, word [engine_28912a]
    cmp eax, 2
    jne short bunch_branch_17e1
    mov edx, dword [esp + 0x30]
    mov eax, dword [engine_14187]
    cmp eax, edx
    jl short bunch_branch_17e1
    cmp ebp, eax
    jl short bunch_branch_17e1
    mov ecx, dword [engine_2863cc]
    movsx eax, word [nosplit eax*2 + uwall]
    cmp eax, ecx
    jg short bunch_branch_17e1
    mov eax, dword [esp + 0x1c]
    mov word [engine_289124], ax
    mov eax, dword [esp + 0x28]
    mov word [engine_289128], ax
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 2
    cwde
    test eax, eax
    jle short bunch_branch_17cc
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0xa]
    mov word [engine_289128], ax
    xor ecx, ecx
    mov esi, 1
    mov word [engine_289122], cx
    mov word [engine_28912a], si
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 2
    cwde
    test eax, eax
    jle near bunch_branch_18b2
    mov eax, dword [esp + 0x3c]
    movsx eax, word [eax + 0xa]
    mov edx, wall
    mov dword [esp + 0x28], eax
    shl eax, 5
    add edx, eax
    movsx eax, word [edx + 0xe]
    mov dword [globalorientation], eax
    mov ax, word [edx + 0x10]
    mov word [globalpicnum], ax
    cwde
    mov dword [esp + 0x3c], edx
    test eax, 0xfffff000
    je short bunch_branch_1834
    xor ebx, ebx
    mov word [globalpicnum], bx
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x18]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x19]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_1874
    movsx edx, word [esp + 0x28]
    add edx, 0x4000
    call animateoffs
    add word [globalpicnum], ax
    mov eax, dword [esp + 0x3c]
    movsx eax, byte [eax + 0x14]
    mov edx, dword [esp + 0x3c]
    mov dword [globalshade], eax
    xor eax, eax
    mov al, byte [edx + 0x15]
    mov dword [globalpal], eax
    mov eax, dword [esp + 0x40]
    movsx eax, word [nosplit eax*2 + scan_wall_index]
    mov edx, wall
    mov dword [esp + 0x28], eax
    shl eax, 5
    add edx, eax
    mov dword [esp + 0x3c], edx
    jmp near bunch_branch_1939
    mov eax, dword [esp + 0x3c]
    movsx eax, word [eax + 0xe]
    mov dword [globalorientation], eax
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0x10]
    mov word [globalpicnum], ax
    cwde
    test eax, 0xfffff000
    je short bunch_branch_18de
    xor edi, edi
    mov word [globalpicnum], di
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x18]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x19]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_191e
    movsx edx, word [esp + 0x28]
    add edx, 0x4000
    call animateoffs
    add word [globalpicnum], ax
    mov eax, dword [esp + 0x3c]
    movsx eax, byte [eax + 0x14]
    mov edx, dword [esp + 0x3c]
    mov dword [globalshade], eax
    xor eax, eax
    mov al, byte [edx + 0x15]
    mov dword [globalpal], eax
    mov eax, dword [engine_286a9c]
    mov dword [globvis], eax
    mov eax, dword [esp + 0x24]
    mov bh, byte [eax + 0x20]
    test bh, bh
    je short bunch_branch_1966
    mov al, bh
    add al, 0x10
    xor ebx, ebx
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + tilesizy]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short bunch_branch_199e
    inc word [engine_289146]
    mov eax, 0x20
    mov di, word [engine_289146]
    sub eax, edi
    mov word [engine_289146], ax
    mov edx, dword [esp + 0x3c]
    movsx ecx, word [engine_289146]
    xor eax, eax
    sub ecx, 0x13
    mov al, byte [edx + 0x17]
    shl eax, cl
    mov cl, byte [globalorientation]
    mov dword [globalyscale], eax
    test cl, 4
    jne short bunch_branch_19f0
    mov edx, dword [esp + 0x2c]
    mov eax, dword [engine_286ad8]
    mov ebx, dword [edx + 8]
    mov ecx, dword [globalyscale]
    sub eax, ebx
    imul eax, ecx
    jmp short bunch_branch_1a07
    mov edx, dword [esp + 0x24]
    mov eax, dword [engine_286ad8]
    mov edi, dword [edx + 4]
    mov edx, dword [globalyscale]
    sub eax, edi
    imul eax, edx
    shl eax, 8
    mov dword [globalzd], eax
    mov eax, dword [globalypanning]
    mov esi, dword [globalzd]
    shl eax, 0x18
    add esi, eax
    mov ch, byte [engine_286a85]
    mov dword [globalzd], esi
    test ch, 1
    je short bunch_branch_1a47
    mov edi, dword [globalyscale]
    mov eax, esi
    neg edi
    neg eax
    mov dword [globalyscale], edi
    mov dword [globalzd], eax
    cmp dword [esp + 0x18], 0
    jne short bunch_branch_1a64
    mov edx, dword [esp + 0x3c]
    mov eax, dword [esp + 0x40]
    mov ebx, 1
    call prepwall
    mov dword [esp + 0x18], ebx
    push lwall
    mov ecx, lower_plane_edge
    mov ebx, uwall
    mov eax, dword [esp + 0x34]
    push swall
    mov edx, ebp
    mov esi, dword [esp + 0x38]
    call wallscan
    jmp short bunch_branch_1aeb
    lea edi, [esi + esi]
    mov ax, word [edi + upper_plane_edge]
    cmp ax, word [edi + lower_clip_edge]
    jg short bunch_branch_1aea
    mov ax, word [edi + lower_plane_edge]
    mov dx, word [edi + uwall]
    cmp ax, dx
    jl short bunch_branch_1ab1
    mov eax, edx
    cwde
    mov dword [esp + 0x44], eax
    lea edi, [esi + esi]
    mov edx, dword [esp + 0x44]
    movsx eax, word [edi + lower_clip_edge]
    cmp eax, edx
    jle short bunch_branch_1aea
    mov eax, dword [esp + 0x44]
    mov word [edi + lower_clip_edge], ax
    mov ax, word [edi + upper_plane_edge]
    cmp ax, word [edi + lower_clip_edge]
    jle short bunch_branch_1aea
    dec word [engine_289134]
    inc esi
    cmp esi, ebp
    jle short bunch_branch_1a89
    mov edx, dword [esp + 0x2c]
    mov eax, dword [engine_286ad8]
    cmp eax, dword [edx + 8]
    jle short bunch_branch_1b04
    cmp byte [esp + 0x50], 0
    je short bunch_branch_1b1c
    xor edx, edx
    mov eax, dword [esp + 0x2c]
    mov dl, byte [esp + 0x4c]
    movsx eax, word [eax + 0xe]
    or eax, edx
    test al, 2
    je near bunch_branch_1b9b
    mov edi, dword [esp + 0x30]
    mov eax, ebp
    sub eax, edi
    inc eax
    movsx edx, word [engine_28914e]
    mov dword [esp + 0x44], eax
    add eax, edx
    cmp eax, 0xc800
    jge short bunch_branch_1b9b
    mov ecx, dword [esp + 0x44]
    mov edi, engine_1a8960
    mov esi, dword [esp + 0x30]
    mov eax, dword [engine_140b1]
    mov bx, word [engine_28914e]
    add edx, edx
    mov word [nosplit eax*2 + engine_1da560], bx
    inc eax
    add ecx, ecx
    add edi, edx
    add esi, esi
    mov ebx, dword [esp + 0x40]
    mov dword [engine_140b1], eax
    mov dword [eax*4 + engine_1d555c], ebx
    mov bl, 2
    add esi, lower_clip_edge
    mov byte [eax + engine_1db5df], bl
    test cl, 1
    je short bunch_branch_1b87
    movsb
    shr ecx, 2
    jae short bunch_branch_1b8e
    movsw
    rep movsd
    mov eax, dword [esp + 0x44]
    add word [engine_28914e], ax
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 0x20
    cwde
    test eax, eax
    jle near bunch_branch_1e18
    mov eax, dword [esp + 0x3c]
    movsx eax, word [eax + 0xe]
    mov dword [globalorientation], eax
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0x12]
    mov word [globalpicnum], ax
    cwde
    test eax, 0xfffff000
    je short bunch_branch_1bdb
    xor eax, eax
    mov word [globalpicnum], ax
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x18]
    mov dword [globalxpanning], eax
    xor eax, eax
    mov al, byte [edx + 0x19]
    mov dword [globalypanning], eax
    movsx eax, word [globalpicnum]
    test byte [eax*4 + picanm], 0xc0
    je short bunch_branch_1c1b
    movsx edx, word [esp + 0x28]
    add edx, 0x4000
    call animateoffs
    add word [globalpicnum], ax
    mov eax, dword [esp + 0x3c]
    movsx eax, byte [eax + 0x14]
    mov dword [globalshade], eax
    mov eax, dword [engine_286a9c]
    mov dword [globvis], eax
    mov eax, dword [esp + 0x24]
    mov dl, byte [eax + 0x20]
    test dl, dl
    je short bunch_branch_1c55
    mov al, dl
    xor ebx, ebx
    add al, 0x10
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax
    mov edx, dword [esp + 0x3c]
    xor eax, eax
    mov al, byte [edx + 0x15]
    mov dword [globalpal], eax
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + tilesizy]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short bunch_branch_1c9b
    inc word [engine_289146]
    mov eax, 0x20
    mov cx, word [engine_289146]
    sub eax, ecx
    mov word [engine_289146], ax
    mov edx, dword [esp + 0x3c]
    movsx ecx, word [engine_289146]
    xor eax, eax
    sub ecx, 0x13
    mov al, byte [edx + 0x17]
    shl eax, cl
    mov dh, byte [globalorientation]
    mov dword [globalyscale], eax
    test dh, 4
    jne short bunch_branch_1ced
    mov edx, dword [esp + 0x2c]
    mov eax, dword [engine_286ad8]
    mov ebx, dword [edx + 4]
    mov ecx, dword [globalyscale]
    sub eax, ebx
    imul eax, ecx
    jmp short bunch_branch_1d04
    mov edx, dword [esp + 0x24]
    mov eax, dword [engine_286ad8]
    mov edi, dword [edx + 4]
    mov edx, dword [globalyscale]
    sub eax, edi
    imul eax, edx
    shl eax, 8
    mov dword [globalzd], eax
    mov eax, dword [globalypanning]
    mov esi, dword [globalzd]
    shl eax, 0x18
    add esi, eax
    mov bl, byte [engine_286a85]
    mov dword [globalzd], esi
    test bl, 1
    je short bunch_branch_1d44
    mov edi, dword [globalyscale]
    mov eax, esi
    neg edi
    neg eax
    mov dword [globalyscale], edi
    mov dword [globalzd], eax
    cmp dword [esp + 0x18], 0
    jne short bunch_branch_1d58
    mov edx, dword [esp + 0x3c]
    mov eax, dword [esp + 0x40]
    call prepwall
    push lwall
    mov ecx, lower_plane_edge
    mov ebx, upper_clip_edge
    mov eax, dword [esp + 0x34]
    push swall
    mov edx, ebp
    mov esi, dword [esp + 0x38]
    call wallscan
    mov ebx, 1
    jmp short bunch_branch_1dad
    lea edi, [esi + esi]
    mov ax, word [edi + upper_plane_edge]
    cmp ax, word [edi + lower_clip_edge]
    jg short bunch_branch_1dac
    xor ecx, ecx
    mov word [edi + upper_plane_edge], bx
    mov word [edi + lower_clip_edge], cx
    sub word [engine_289134], bx
    inc esi
    cmp esi, ebp
    jle short bunch_branch_1d82
    mov eax, dword [engine_140b1]
    inc eax
    mov edx, dword [esp + 0x40]
    xor bh, bh
    mov dword [eax*4 + engine_1d555c], edx
    mov byte [eax + engine_1db5df], bh
    movsx edx, word [engine_28912a]
    mov dword [engine_140b1], eax
    cmp edx, 2
    jne short bunch_branch_1e18
    mov ebx, dword [esp + 0x30]
    mov eax, dword [engine_14187]
    cmp eax, ebx
    jl short bunch_branch_1e18
    cmp ebp, eax
    jl short bunch_branch_1e18
    mov eax, dword [esp + 0x1c]
    mov esi, 4
    mov edi, 1
    mov word [engine_289124], ax
    mov word [engine_289122], si
    mov eax, dword [esp + 0x28]
    mov word [engine_28912a], di
    mov word [engine_289128], ax
    cmp word [engine_289134], 0
    jl near bunch_branch_1f06
    mov eax, dword [esp + 0x20]
    sar eax, 3
    xor edx, edx
    mov dl, byte [eax + engine_1ecd20]
    mov eax, dword [esp + 0x20]
    and eax, 7
    mov al, byte [eax + pow2char]
    and eax, 0xff
    test edx, eax
    jne near bunch_branch_1eea
    cmp dword [esp + 0x20], 0
    jl near bunch_branch_1eea
    mov eax, dword [esp + 0x3c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 0x20
    cwde
    test eax, eax
    jne near bunch_branch_1eea
    mov dx, word [nosplit ebp*2 + upper_plane_edge]
    cmp dx, word [nosplit ebp*2 + lower_clip_edge]
    jge short bunch_branch_1e8d
    movsx eax, word [esp + 0x20]
    call scansector
    jmp short bunch_branch_1eea
    mov esi, dword [esp + 0x30]
    jmp short bunch_branch_1eb2
    mov ax, word [nosplit esi*2 + upper_plane_edge]
    cmp ax, word [nosplit esi*2 + lower_clip_edge]
    jge short bunch_branch_1eb1
    movsx eax, word [esp + 0x20]
    call scansector
    jmp short bunch_branch_1eb6
    inc esi
    cmp esi, ebp
    jl short bunch_branch_1e93
    cmp esi, ebp
    jne short bunch_branch_1eea
    mov eax, dword [esp + 0x14]
    mov dword [engine_140b1], eax
    mov eax, dword [esp + 0x10]
    mov word [engine_28914e], ax
    mov eax, dword [esp + 0x14]
    inc eax
    mov edx, dword [esp + 0x40]
    xor ch, ch
    mov dword [eax*4 + engine_1d555c], edx
    mov byte [eax + engine_1db5df], ch
    mov dword [engine_140b1], eax
    mov eax, dword [esp + 0x40]
    movsx eax, word [nosplit eax*2 + scan_next]
    mov dword [esp + 0x40], eax
    mov ebx, dword [esp + 0x40]
    test ebx, ebx
    jge near bunch_process_wall
    add esp, 0x5c
    jmp near transmaskvline_restore
