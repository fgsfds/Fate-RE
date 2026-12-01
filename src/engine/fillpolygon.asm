; Fill the projected polygon using opaque, masked or translucent spans.
BITS 32

chainplace equ 0x286b4c
chainstat equ 0x14003
frameplace equ 0x286b74
row_offset equ 0x286bb0
pow2char equ 0x14029
rx1 equ 0x1cd160
ry1 equ 0x1d1160
globalshade equ 0x286a88
transarea equ 0x14008
asm1 equ 0x286aa4
asm2 equ 0x286aa8
globalbufplc equ 0x286a90
globalx1 equ 0x286a80
globaly2 equ 0x286a58
presentation_width equ 0x287e90
presentation_height equ 0x287e8c
engine_1a8960 equ 0x1a8960
engine_1e4d20 equ 0x1e4d20
engine_1e2a60 equ 0x1e2a60
engine_1c5160 equ 0x1c5160
engine_286bac equ 0x286bac
engine_286ad0 equ 0x286ad0
engine_286ad4 equ 0x286ad4
engine_2891d7 equ 0x2891d7
setuphlineasm4 equ 0x74110
hlineasm4 equ 0x74150
mhline equ 0x74a80
mhlineskipmodify equ 0x74ad0
thline equ 0x74bf0
thlineskipmodify equ 0x74c40
faketimerhandler equ 0x31ec4
transmaskvline_restore equ 0x4abbe

section .fillpolygon_5bfb7 align=1 vstart=0x5bfb7 follows=.text
fillpolygon_:
; Retained branches use the original virtual targets across sections.
.branch_023 equ 0x5bfda
.branch_03b equ 0x5bff2
.branch_04c equ 0x5c003
.branch_054 equ 0x5c00b
.branch_079 equ 0x5c030
.branch_08e equ 0x5c045
.branch_0a4 equ 0x5c05b
.branch_0cb equ 0x5c082
.branch_0dd equ 0x5c094
.branch_168 equ 0x5c11f
.branch_19a equ 0x5c151
.branch_1a2 equ 0x5c159
.branch_1cb equ 0x5c182
.branch_1fb equ 0x5c1b2
.branch_203 equ 0x5c1ba
.branch_207 equ 0x5c1be
.branch_298 equ 0x5c24f
.branch_2a3 equ 0x5c25a
.branch_2bd equ 0x5c274
.branch_2dd equ 0x5c294
.branch_2e5 equ 0x5c29c
.branch_2f9 equ 0x5c2b0
.branch_315 equ 0x5c2cc
.branch_316 equ 0x5c2cd
.branch_3f9 equ 0x5c3b0
.branch_414 equ 0x5c3cb
.branch_484 equ 0x5c43b
.branch_491 equ 0x5c448
.branch_49b equ 0x5c452
.branch_4d7 equ 0x5c48e
.branch_52f equ 0x5c4e6
.branch_5c3 equ 0x5c57a
.branch_633 equ 0x5c5ea
.branch_689 equ 0x5c640
.branch_6ff equ 0x5c6b6
.branch_717 equ 0x5c6ce
.branch_729 equ 0x5c6e0
.branch_765 equ 0x5c71c
.branch_785 equ 0x5c73c
.branch_789 equ 0x5c740
.branch_7cf equ 0x5c786

    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    sub esp, 0x58

section .fillpolygon_5bfd8 align=1 vstart=0x5bfd8 follows=.fillpolygon_5bfb7
    jmp short .branch_054

section .fillpolygon_5bfee align=1 vstart=0x5bfee follows=.fillpolygon_5bfd8
    jl short .branch_03b

section .fillpolygon_5bfff align=1 vstart=0x5bfff follows=.fillpolygon_5bfee
    jg short .branch_04c

section .fillpolygon_5c011 align=1 vstart=0x5c011 follows=.fillpolygon_5bfff
    jge short .branch_023

section .fillpolygon_5c029 align=1 vstart=0x5c029 follows=.fillpolygon_5c011
    jge short .branch_079

section .fillpolygon_5c03c align=1 vstart=0x5c03c follows=.fillpolygon_5c029
    jl short .branch_08e

section .fillpolygon_5c059 align=1 vstart=0x5c059 follows=.fillpolygon_5c03c
    jmp short .branch_0cb

section .fillpolygon_5c088 align=1 vstart=0x5c088 follows=.fillpolygon_5c059
    jle short .branch_0a4

section .fillpolygon_5c08f align=1 vstart=0x5c08f follows=.fillpolygon_5c088
    jmp near .branch_207

section .fillpolygon_5c0be align=1 vstart=0x5c0be follows=.fillpolygon_5c08f
    je near .branch_203

section .fillpolygon_5c0ea align=1 vstart=0x5c0ea follows=.fillpolygon_5c0be
    idiv ebx

section .fillpolygon_5c0f0 align=1 vstart=0x5c0f0 follows=.fillpolygon_5c0ea
    jle short .branch_1a2

section .fillpolygon_5c109 align=1 vstart=0x5c109 follows=.fillpolygon_5c0f0
    imul ebx
    shrd eax, edx, 0x10

section .fillpolygon_5c11d align=1 vstart=0x5c11d follows=.fillpolygon_5c109
    jmp short .branch_19a

section .fillpolygon_5c155 align=1 vstart=0x5c155 follows=.fillpolygon_5c11d
    jg short .branch_168
    jmp short .branch_203

section .fillpolygon_5c16c align=1 vstart=0x5c16c follows=.fillpolygon_5c155
    imul ebx
    shrd eax, edx, 0x10

section .fillpolygon_5c180 align=1 vstart=0x5c180 follows=.fillpolygon_5c16c
    jmp short .branch_1fb

section .fillpolygon_5c1b8 align=1 vstart=0x5c1b8 follows=.fillpolygon_5c180
    jg short .branch_1cb

section .fillpolygon_5c1c4 align=1 vstart=0x5c1c4 follows=.fillpolygon_5c1b8
    jge near .branch_0dd
    mov ebx, dword [engine_286bac]
    mov eax, dword [globalx1]
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [engine_286bac]
    mov dword [globalx1], eax
    mov eax, dword [globaly2]
    mov ecx, dword [esp]
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [presentation_height]
    inc ecx
    sar ebx, 1
    sub ecx, ebx
    mov dword [globaly2], eax
    imul eax, ecx
    mov ebp, dword [globalx1]
    mov ebx, ecx
    imul ebx, ebp
    mov edx, dword [engine_286ad0]
    mov dword [esp + 0x28], ecx
    mov ecx, dword [engine_286ad4]
    add edx, ebx
    add ecx, eax
    mov ah, byte [chainstat]
    mov dword [engine_286ad0], edx
    mov dword [engine_286ad4], ecx
    test ah, ah
    je short .branch_298
    mov ebx, dword [asm2]
    mov eax, dword [asm1]
    shl ebx, 2
    shl eax, 2
    jmp short .branch_2a3
    mov ebx, dword [asm2]
    mov eax, dword [asm1]
    call setuphlineasm4
    mov esi, engine_1a8960
    mov eax, dword [esp]
    mov dword [esp + 0x30], esi
    mov dword [esp + 0x24], eax
    jmp near .branch_7cf
    mov edi, dword [esp + 0x30]
    mov eax, dword [eax*4 + engine_1e4d20]
    sub eax, edi
    sar eax, 1
    lea ebx, [edi + 0x2a]
    dec eax
    mov dword [esp + 0x34], ebx
    mov dword [esp + 0x1c], eax
    jmp near .branch_789
    mov eax, ebp
    xor esi, esi
    xor edi, edi
    jmp short .branch_316
    mov edx, dword [esp + 0x30]
    lea ebp, [eax + eax]
    add ebp, edx
    mov cx, word [ebp]
    cmp cx, word [ebx]
    jge short .branch_2f9
    mov esi, eax
    mov ebx, dword [esp + 0x34]
    lea ecx, [eax + eax]
    mov ebp, dword [esp + 0x34]
    add ecx, ebx
    lea ebx, [edi + edi]
    add ebx, ebp
    mov cx, word [ecx]
    cmp cx, word [ebx]
    jge short .branch_315
    mov edi, eax
    dec eax
    mov ebp, dword [esp + 0x30]
    lea ebx, [esi + esi]
    add ebx, ebp
    test eax, eax
    jg short .branch_2e5
    movsx eax, word [ebx]
    mov ecx, dword [esp + 0x1c]
    mov dword [esp + 0x4c], eax
    mov eax, ebp
    mov ax, word [eax + ecx*2]
    mov edx, dword [esp + 0x34]
    mov word [ebx], ax
    lea eax, [edi + edi]
    add eax, edx
    movsx ebx, word [eax]
    dec ebx
    mov dword [esp + 0x48], ebx
    mov ebx, edx
    mov bx, word [ebx + ecx*2]
    mov word [eax], bx
    mov eax, dword [esp + 0x4c]
    cmp eax, dword [esp + 0x48]
    jg near .branch_785
    mov ebx, dword [presentation_width]
    inc eax
    sar ebx, 1
    sub eax, ebx
    mov ecx, dword [asm1]
    mov dword [esp + 0x2c], eax
    imul eax, ecx
    mov esi, dword [asm2]
    mov ebp, dword [esp + 0x2c]
    imul ebp, esi
    mov edx, dword [esp + 0x4c]
    mov ebx, dword [engine_286ad0]
    mov edi, dword [engine_286ad4]
    add ebx, eax
    mov eax, dword [esp + 0x48]
    mov dword [esp + 0x50], ebx
    sub ebp, edi
    sub eax, edx
    xor ebx, ebx
    mov dword [esp + 0x18], eax
    mov eax, dword [esp + 0x24]
    mov bl, byte [engine_2891d7]
    shl eax, 2
    cmp ebx, 1
    jge near .branch_4d7
    cmp byte [chainstat], 0
    je near .branch_49b
    mov eax, ecx
    shl eax, 2
    mov dword [asm1], eax
    mov eax, esi
    mov ebx, dword [esp + 0x4c]
    shl eax, 2
    mov dword [esp + 0x2c], ecx
    mov dword [asm2], eax
    mov eax, dword [esp + 0x48]
    add ebx, 4
    inc eax
    mov dword [esp + 0x28], esi
    cmp eax, ebx
    jl short .branch_3f9
    mov eax, ebx
    mov dword [esp + 0x20], eax
    mov eax, dword [esp + 0x24]
    mov ecx, dword [chainplace]
    mov eax, dword [eax*4 + row_offset]
    add eax, ecx
    mov dword [esp + 0x44], eax
    mov eax, dword [esp + 0x4c]
    cmp eax, dword [esp + 0x20]
    jge short .branch_484
    and eax, 3
    mov al, byte [eax + pow2char]
    mov edx, 0x3c5
    mov edi, dword [esp + 0x4c]
    mov esi, dword [esp + 0x50]
    and eax, 0xff
    mov ebx, 0xffffffff
    out dx, al
    mov eax, dword [esp + 0x44]
    sar edi, 2
    mov edx, dword [esp + 0x4c]
    add edi, eax
    mov eax, dword [esp + 0x48]
    mov ecx, dword [globalshade]
    sub eax, edx
    shl ecx, 8
    sar eax, 2
    mov edx, ebp
    call hlineasm4
    mov eax, dword [esp + 0x2c]
    mov ebx, dword [esp + 0x50]
    mov esi, dword [esp + 0x4c]
    mov ecx, dword [esp + 0x28]
    inc esi
    add ebx, eax
    add ebp, ecx
    mov dword [esp + 0x50], ebx
    mov dword [esp + 0x4c], esi
    jmp short .branch_414
    mov eax, dword [esp + 0x2c]
    mov dword [asm1], eax
    mov eax, dword [esp + 0x28]
    mov dword [asm2], eax
    jmp near .branch_785
    mov ebx, dword [esp + 0x4c]
    mov esi, dword [esp + 0x50]
    mov ecx, dword [globalshade]
    mov eax, dword [eax + row_offset]
    mov edx, ebp
    add eax, ebx
    mov ebx, dword [frameplace]
    shl ecx, 8
    add ebx, eax
    mov eax, dword [esp + 0x18]
    mov dword [esp + 0x44], ebx
    mov edi, ebx
    mov ebx, 0xffffffff
    call hlineasm4
    jmp near .branch_785
    cmp byte [chainstat], 0
    je near .branch_729
    mov edi, dword [chainplace]
    mov ebx, ecx
    mov dword [esp + 0x3c], ecx
    mov dword [esp + 0x38], esi
    mov eax, dword [eax + row_offset]
    shl ebx, 2
    add eax, edi
    mov dword [asm1], ebx
    mov dword [esp + 0x44], eax
    mov eax, dword [esp + 0x4c]
    mov ebx, esi
    add eax, 3
    shl ebx, 2
    mov dword [esp + 0x40], eax
    mov eax, dword [esp + 0x48]
    mov edx, dword [esp + 0x40]
    mov dword [asm2], ebx
    cmp eax, edx
    jge short .branch_52f
    mov dword [esp + 0x40], eax
    mov ebx, dword [esp + 0x4c]
    mov ecx, dword [esp + 0x3c]
    mov esi, dword [esp + 0x4c]
    mov edx, dword [esp + 0x44]
    xor eax, eax
    inc ebx
    mov al, byte [engine_2891d7]
    mov dword [esp + 0x14], ebx
    mov ebx, dword [esp + 0x38]
    mov edi, esi
    add ebx, ebp
    sar edi, 2
    mov dword [esp + 0x10], ebx
    mov ebx, dword [esp + 0x50]
    add edi, edx
    add ebx, ecx
    mov ecx, dword [esp + 0x48]
    mov dword [esp + 0xc], ebx
    sub ecx, esi
    mov ebx, esi
    sar ecx, 2
    and ebx, 3
    shl ecx, 0x10
    cmp eax, 1
    jne near .branch_633
    mov edx, dword [esp + 0x40]
    mov dword [esp + 0x54], esi
    cmp esi, edx
    jg short .branch_5c3
    mov al, byte [ebx + pow2char]
    mov edx, 0x3c5
    and eax, 0xff
    mov ebx, dword [esp + 0x50]
    out dx, al
    mov esi, ebp
    mov eax, dword [globalbufplc]
    xor edx, edx
    call mhline
    mov eax, dword [esp + 0xc]
    mov dword [esp + 0x50], eax
    mov eax, dword [esp + 0x14]
    mov ebp, dword [esp + 0x10]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    cmp eax, dword [esp + 0x40]
    jg near .branch_717
    and eax, 3
    mov al, byte [eax + pow2char]
    mov edx, 0x3c5
    mov edi, dword [esp + 0x54]
    mov ecx, dword [esp + 0x48]
    and eax, 0xff
    mov ebx, dword [esp + 0x50]
    out dx, al
    mov esi, ebp
    mov eax, dword [esp + 0x44]
    sar edi, 2
    mov edx, dword [esp + 0x54]
    add edi, eax
    sub ecx, edx
    mov eax, dword [globalbufplc]
    sar ecx, 2
    xor edx, edx
    shl ecx, 0x10
    call mhlineskipmodify
    mov eax, dword [esp + 0x3c]
    mov ebx, dword [esp + 0x50]
    mov esi, dword [esp + 0x54]
    mov ecx, dword [esp + 0x38]
    inc esi
    add ebx, eax
    add ebp, ecx
    mov dword [esp + 0x50], ebx
    mov dword [esp + 0x54], esi
    jmp short .branch_5c3
    mov eax, 4
    mov edx, 0x3ce
    out dx, al
    mov dword [esp + 0x54], esi
    mov eax, esi
    cmp eax, dword [esp + 0x40]
    jg short .branch_689
    mov al, byte [ebx + pow2char]
    mov edx, 0x3c5
    and eax, 0xff
    out dx, al
    mov edx, 0x3cf
    mov eax, ebx
    mov esi, ebp
    out dx, al
    mov ebx, dword [esp + 0x50]
    mov eax, dword [globalbufplc]
    xor edx, edx
    call thline
    mov eax, dword [esp + 0xc]
    mov dword [esp + 0x50], eax
    mov eax, dword [esp + 0x14]
    mov ebp, dword [esp + 0x10]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    cmp eax, dword [esp + 0x40]
    jg short .branch_6ff
    mov ebx, eax
    and ebx, 3
    mov al, byte [ebx + pow2char]
    mov edx, 0x3c5
    mov edi, dword [esp + 0x54]
    and eax, 0xff
    mov esi, dword [esp + 0x44]
    out dx, al
    mov edx, 0x3cf
    mov eax, ebx
    mov ecx, dword [esp + 0x48]
    out dx, al
    sar edi, 2
    mov edx, dword [esp + 0x54]
    mov ebx, dword [esp + 0x50]
    mov eax, dword [globalbufplc]
    add edi, esi
    sub ecx, edx
    mov esi, ebp
    sar ecx, 2
    xor edx, edx
    shl ecx, 0x10
    call thlineskipmodify
    mov eax, dword [esp + 0x3c]
    mov ebx, dword [esp + 0x50]
    mov esi, dword [esp + 0x54]
    mov ecx, dword [esp + 0x38]
    inc esi
    add ebx, eax
    add ebp, ecx
    mov dword [esp + 0x50], ebx
    mov dword [esp + 0x54], esi
    jmp short .branch_689
    mov eax, dword [esp + 0x48]
    mov ebx, dword [esp + 0x4c]
    mov ecx, dword [transarea]
    sub eax, ebx
    add ecx, eax
    mov dword [transarea], ecx
    mov eax, dword [esp + 0x3c]
    mov dword [asm1], eax
    mov eax, dword [esp + 0x38]
    jmp near .branch_491
    mov ecx, dword [esp + 0x4c]
    mov eax, dword [eax + row_offset]
    add eax, ecx
    mov ecx, dword [frameplace]
    add ecx, eax
    mov dword [esp + 0x44], ecx
    mov ecx, dword [esp + 0x18]
    shl ecx, 0x10
    cmp ebx, 1
    jne short .branch_765
    mov edi, dword [esp + 0x44]
    mov ebx, dword [esp + 0x50]
    mov eax, dword [globalbufplc]
    mov esi, ebp
    xor edx, edx
    call mhline
    jmp short .branch_785
    mov edi, dword [esp + 0x44]
    mov ebx, dword [esp + 0x50]
    mov eax, dword [globalbufplc]
    mov esi, ebp
    xor edx, edx
    call thline
    mov eax, dword [esp + 0x18]
    add dword [transarea], eax
    dec dword [esp + 0x1c]
    mov ebp, dword [esp + 0x1c]
    test ebp, ebp
    jge near .branch_2dd
    mov ecx, dword [esp + 0x30]
    mov esi, dword [esp + 0x24]
    mov eax, dword [globalx1]
    mov edx, dword [engine_286ad0]
    mov ebx, dword [engine_286ad4]
    add ecx, 0x54
    inc esi
    add edx, eax
    mov eax, dword [globaly2]
    mov dword [engine_286ad0], edx
    mov dword [esp + 0x30], ecx
    add ebx, eax
    mov dword [esp + 0x24], esi
    mov dword [engine_286ad4], ebx
    mov eax, dword [esp + 0x24]
    cmp eax, dword [esp + 8]
    jle near .branch_2bd
    call faketimerhandler
    add esp, 0x58
    jmp near transmaskvline_restore
