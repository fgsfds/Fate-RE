; Clip linked automap polygons to the screen window.
BITS 32

rx1 equ 0x1cd160
ry1 equ 0x1d1160
rx2 equ 0x1cb160
ry2 equ 0x1cf160
window_left equ 0x286b9c
window_top equ 0x286b94
window_right equ 0x286b98
window_bottom equ 0x286b90
engine_1c5160 equ 0x1c5160
engine_1c3160 equ 0x1c3160
engine_1d8560 equ 0x1d8560
engine_1c315c equ 0x1c315c
engine_1c515c equ 0x1c515c
ceiling_sprite_restore equ 0x50347

section .clippoly_5b230 align=1 vstart=0x5b230 follows=.text
clippoly_:
; Retained branches use the original virtual targets across sections.
.branch_076 equ 0x5b2a6
.branch_081 equ 0x5b2b1
.branch_0d4 equ 0x5b304
.branch_180 equ 0x5b3b0
.branch_192 equ 0x5b3c2
.branch_1c5 equ 0x5b3f5
.branch_1cd equ 0x5b3fd
.branch_1d6 equ 0x5b406
.branch_1e7 equ 0x5b417
.branch_1f8 equ 0x5b428
.branch_1ff equ 0x5b42f
.branch_209 equ 0x5b439
.branch_210 equ 0x5b440
.branch_25c equ 0x5b48c
.branch_277 equ 0x5b4a7
.branch_29e equ 0x5b4ce
.branch_2c2 equ 0x5b4f2
.branch_2f0 equ 0x5b520
.branch_310 equ 0x5b540
.branch_335 equ 0x5b565
.branch_35a equ 0x5b58a
.branch_394 equ 0x5b5c4
.branch_395 equ 0x5b5c5
.branch_39e equ 0x5b5ce
.branch_3b8 equ 0x5b5e8
.branch_3c3 equ 0x5b5f3
.branch_418 equ 0x5b648
.branch_4c4 equ 0x5b6f4
.branch_4d6 equ 0x5b706
.branch_509 equ 0x5b739
.branch_511 equ 0x5b741
.branch_51a equ 0x5b74a
.branch_52b equ 0x5b75b
.branch_54a equ 0x5b77a
.branch_551 equ 0x5b781
.branch_59d equ 0x5b7cd
.branch_5b8 equ 0x5b7e8
.branch_5df equ 0x5b80f
.branch_603 equ 0x5b833
.branch_631 equ 0x5b861
.branch_651 equ 0x5b881
.branch_676 equ 0x5b8a6
.branch_69b equ 0x5b8cb
.branch_6d5 equ 0x5b905
.branch_6d6 equ 0x5b906
.branch_6df equ 0x5b90f
.branch_6e9 equ 0x5b919
.branch_703 equ 0x5b933
.branch_710 equ 0x5b940
.branch_765 equ 0x5b995
.branch_811 equ 0x5ba41
.branch_823 equ 0x5ba53
.branch_856 equ 0x5ba86
.branch_85e equ 0x5ba8e
.branch_867 equ 0x5ba97
.branch_878 equ 0x5baa8
.branch_897 equ 0x5bac7
.branch_89e equ 0x5bace
.branch_8ea equ 0x5bb1a
.branch_905 equ 0x5bb35
.branch_92c equ 0x5bb5c
.branch_950 equ 0x5bb80
.branch_97e equ 0x5bbae
.branch_99e equ 0x5bbce
.branch_9c3 equ 0x5bbf3
.branch_9e8 equ 0x5bc18
.branch_a22 equ 0x5bc52
.branch_a23 equ 0x5bc53
.branch_a2c equ 0x5bc5c
.branch_a46 equ 0x5bc76
.branch_a53 equ 0x5bc83
.branch_aa8 equ 0x5bcd8
.branch_b54 equ 0x5bd84
.branch_b66 equ 0x5bd96
.branch_b99 equ 0x5bdc9
.branch_ba1 equ 0x5bdd1
.branch_baa equ 0x5bdda
.branch_bbb equ 0x5bdeb
.branch_bda equ 0x5be0a
.branch_be1 equ 0x5be11
.branch_c2d equ 0x5be5d
.branch_c48 equ 0x5be78
.branch_c6f equ 0x5be9f
.branch_c93 equ 0x5bec3
.branch_cc1 equ 0x5bef1
.branch_ce1 equ 0x5bf11
.branch_d06 equ 0x5bf36
.branch_d2b equ 0x5bf5b
.branch_d65 equ 0x5bf95
.branch_d66 equ 0x5bf96
.branch_d6f equ 0x5bf9f
.branch_d79 equ 0x5bfa9
.branch_d7d equ 0x5bfad

    push ebx
    push ecx
    push esi
    push edi
    push ebp
    sub esp, 0x50
    push eax
    push edx

section .clippoly_5b290 align=1 vstart=0x5b290 follows=.clippoly_5b230
    je near .branch_6e9

section .clippoly_5b2d6 align=1 vstart=0x5b2d6 follows=.clippoly_5b290
    jge short .branch_0d4

section .clippoly_5b30a align=1 vstart=0x5b30a follows=.clippoly_5b2d6
    jge near .branch_192

section .clippoly_5b33c align=1 vstart=0x5b33c follows=.clippoly_5b30a
    imul ebx
    idiv ecx

section .clippoly_5b36b align=1 vstart=0x5b36b follows=.clippoly_5b33c
    mov ebx, dword [eax + ry1]

section .clippoly_5b37b align=1 vstart=0x5b37b follows=.clippoly_5b36b
    imul ebx
    idiv ecx

section .clippoly_5b397 align=1 vstart=0x5b397 follows=.clippoly_5b37b
    jge short .branch_180

section .clippoly_5b3c9 align=1 vstart=0x5b3c9 follows=.clippoly_5b397
    mov ebx, edi

section .clippoly_5b3cd align=1 vstart=0x5b3cd follows=.clippoly_5b3c9
    jge near .branch_081

section .clippoly_5b3e0 align=1 vstart=0x5b3e0 follows=.clippoly_5b3cd
    jg short .branch_1c5

section .clippoly_5b3f3 align=1 vstart=0x5b3f3 follows=.clippoly_5b3e0
    jmp short .branch_1cd

section .clippoly_5b408 align=1 vstart=0x5b408 follows=.clippoly_5b3f3
    jge short .branch_1e7

section .clippoly_5b412 align=1 vstart=0x5b412 follows=.clippoly_5b408
    jge short .branch_1e7

section .clippoly_5b415 align=1 vstart=0x5b415 follows=.clippoly_5b412
    jmp short .branch_1d6

section .clippoly_5b41b align=1 vstart=0x5b41b follows=.clippoly_5b415
    jl near .branch_076

section .clippoly_5b426 align=1 vstart=0x5b426 follows=.clippoly_5b41b
    jg short .branch_1ff

section .clippoly_5b42a align=1 vstart=0x5b42a follows=.clippoly_5b426
    jmp near .branch_d7d

section .clippoly_5b434 align=1 vstart=0x5b434 follows=.clippoly_5b42a
    jmp near .branch_39e
    xor edi, edi
    jmp near .branch_395
    lea eax, [ebx + ebx]
    lea ecx, [edi + edi]
    mov dword [esp + 0x2c], eax
    mov dword [esp + 0x48], ecx
    movsx edx, word [eax + engine_1d8560]
    movsx ecx, word [ecx + engine_1d8560]
    mov eax, dword [edx*4 + engine_1c3160]
    mov esi, dword [ecx*4 + engine_1c3160]
    shl eax, 2
    mov dword [esp + 8], esi
    mov dword [esp + 0x14], eax
    mov esi, dword [edx*4 + rx2]
    mov ebp, dword [eax + rx2]
    mov eax, esi
    sub eax, ebp
    test eax, eax
    jns short .branch_25c
    neg eax
    mov ebp, eax
    mov eax, dword [esp + 0x14]
    mov esi, dword [edx*4 + ry2]
    sub esi, dword [eax + ry2]
    mov eax, esi
    test eax, eax
    jns short .branch_277
    neg eax
    lea esi, [eax + ebp]
    mov eax, dword [ecx*4 + rx2]
    mov ebp, dword [esp + 8]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx2]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_29e
    neg eax
    mov dword [esp + 0x10], eax
    mov eax, dword [ecx*4 + ry2]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + ry2]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_2c2
    neg eax
    mov dword [esp + 0xc], eax
    mov eax, dword [esp + 0x10]
    add eax, dword [esp + 0xc]
    add esi, eax
    mov eax, dword [edx*4 + rx2]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx2]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_2f0
    neg eax
    mov dword [esp + 0xc], eax
    mov edx, dword [edx*4 + ry2]
    mov eax, dword [ebp*4 + ry2]
    sub edx, eax
    mov eax, edx
    mov ebp, dword [esp + 0xc]
    test eax, eax
    jns short .branch_310
    neg eax
    add ebp, eax
    mov eax, dword [ecx*4 + rx2]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    mov edx, dword [esp + 0x54]
    mov eax, dword [eax + rx2]
    sub edx, eax
    mov eax, edx
    test eax, eax
    jns short .branch_335
    neg eax
    mov edx, eax
    mov eax, dword [ecx*4 + ry2]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    mov ecx, dword [esp + 0x54]
    mov eax, dword [eax + ry2]
    sub ecx, eax
    mov eax, ecx
    test eax, eax
    jns short .branch_35a
    neg eax
    add eax, edx
    add ebp, eax
    cmp ebp, esi
    jge short .branch_394
    mov ecx, dword [esp + 0x48]
    mov edx, dword [esp + 0x2c]
    movsx ecx, word [ecx + engine_1d8560]
    movsx edx, word [edx + engine_1d8560]
    mov eax, dword [ecx*4 + engine_1c3160]
    mov esi, dword [edx*4 + engine_1c3160]
    mov dword [edx*4 + engine_1c3160], eax
    mov dword [ecx*4 + engine_1c3160], esi
    inc edi
    cmp edi, ebx
    jl near .branch_210
    inc ebx
    cmp ebx, dword [esp + 0x4c]
    jl near .branch_209
    xor edx, edx
    xor ebx, ebx
    mov dword [esp + 4], edx
    mov dword [esp + 0x28], edx
    mov dword [esp + 0x4c], edx
    mov ebp, dword [esp + 0x1c]
    sub ebp, dword [ebx*4 + ry2]
    mov ecx, ebx
    shl ecx, 2
    mov eax, 0xffffffff
    mov edi, dword [ecx + engine_1c3160]
    mov esi, ebp
    mov ebp, dword [esp + 0x1c]
    mov edx, dword [edi*4 + ry2]
    mov dword [ecx + engine_1c3160], eax
    sub ebp, edx
    test esi, esi
    jge short .branch_418
    mov edx, dword [esp + 4]
    mov eax, dword [ecx + rx2]
    mov dword [edx*4 + rx1], eax
    mov eax, dword [ecx + ry2]
    mov dword [edx*4 + ry1], eax
    lea eax, [edx + 1]
    mov dword [esp + 4], eax
    mov dword [edx*4 + engine_1c5160], eax
    mov eax, esi
    xor eax, ebp
    test eax, eax
    jge near .branch_4d6
    mov eax, esi
    sub eax, ebp
    shl ebx, 2
    mov dword [esp + 0x10], eax
    mov eax, edi
    mov dword [esp + 0x54], ebx
    shl eax, 2
    mov ebx, dword [ebx + rx2]
    mov dword [esp + 0x14], eax
    mov eax, dword [eax + rx2]
    mov ecx, dword [esp + 0x10]
    sub eax, ebx
    mov ebx, esi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x54]
    mov ecx, dword [edx + rx2]
    mov edx, dword [esp + 4]
    shl edx, 2
    add eax, ecx
    mov dword [esp + 0xc], edx
    mov dword [edx + rx1], eax
    mov edx, dword [esp + 0x14]
    mov eax, dword [esp + 0x54]
    mov edx, dword [edx + ry2]
    mov ebx, dword [eax + ry2]
    mov eax, edx
    mov ecx, dword [esp + 0x10]
    sub eax, ebx
    mov ebx, esi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x54]
    mov ecx, dword [edx + ry2]
    mov edx, dword [esp + 0xc]
    add eax, ecx
    mov dword [edx + ry1], eax
    test esi, esi
    jge short .branch_4c4
    mov eax, dword [esp + 0x4c]
    mov edx, dword [esp + 4]
    lea esi, [eax + 1]
    mov word [nosplit eax*2 + engine_1d8560], dx
    mov dword [esp + 0x4c], esi
    mov edx, dword [esp + 4]
    lea eax, [edx + 1]
    mov dword [esp + 4], eax
    mov dword [edx*4 + engine_1c5160], eax
    mov eax, dword [edi*4 + engine_1c3160]
    mov ebx, edi
    test eax, eax
    jge near .branch_3c3
    mov eax, dword [esp + 0x28]
    mov edx, dword [esp + 4]
    add eax, 3
    cmp eax, edx
    jg short .branch_509
    mov eax, edx
    mov edx, dword [esp + 0x28]
    mov dword [esp + 0x28], eax
    mov dword [eax*4 + engine_1c515c], edx
    jmp short .branch_511
    mov eax, dword [esp + 0x28]
    mov dword [esp + 4], eax
    mov ebx, 1
    mov ecx, dword [esp + 0x50]
    cmp ebx, ecx
    jge short .branch_52b
    cmp dword [ebx*4 + engine_1c3160], 0
    jge short .branch_52b
    inc ebx
    jmp short .branch_51a
    cmp ebx, dword [esp + 0x50]
    jl near .branch_3b8
    cmp dword [esp + 4], 2
    jle near .branch_1f8
    mov ebx, 1
    jmp near .branch_6df
    xor edi, edi
    jmp near .branch_6d6
    lea eax, [ebx + ebx]
    lea ecx, [edi + edi]
    mov dword [esp + 0x38], eax
    mov dword [esp + 0x3c], ecx
    movsx edx, word [eax + engine_1d8560]
    movsx ecx, word [ecx + engine_1d8560]
    mov eax, dword [edx*4 + engine_1c5160]
    mov esi, dword [ecx*4 + engine_1c5160]
    shl eax, 2
    mov dword [esp + 8], esi
    mov dword [esp + 0x14], eax
    mov esi, dword [edx*4 + rx1]
    mov ebp, dword [eax + rx1]
    mov eax, esi
    sub eax, ebp
    test eax, eax
    jns short .branch_59d
    neg eax
    mov ebp, eax
    mov eax, dword [esp + 0x14]
    mov esi, dword [edx*4 + ry1]
    sub esi, dword [eax + ry1]
    mov eax, esi
    test eax, eax
    jns short .branch_5b8
    neg eax
    lea esi, [eax + ebp]
    mov eax, dword [ecx*4 + rx1]
    mov ebp, dword [esp + 8]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx1]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_5df
    neg eax
    mov dword [esp + 0x10], eax
    mov eax, dword [ecx*4 + ry1]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + ry1]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_603
    neg eax
    mov dword [esp + 0xc], eax
    mov eax, dword [esp + 0x10]
    add eax, dword [esp + 0xc]
    add esi, eax
    mov eax, dword [edx*4 + rx1]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx1]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_631
    neg eax
    mov dword [esp + 0xc], eax
    mov edx, dword [edx*4 + ry1]
    mov eax, dword [ebp*4 + ry1]
    sub edx, eax
    mov eax, edx
    mov ebp, dword [esp + 0xc]
    test eax, eax
    jns short .branch_651
    neg eax
    add ebp, eax
    mov eax, dword [ecx*4 + rx1]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    mov edx, dword [esp + 0x54]
    mov eax, dword [eax + rx1]
    sub edx, eax
    mov eax, edx
    test eax, eax
    jns short .branch_676
    neg eax
    mov edx, eax
    mov eax, dword [ecx*4 + ry1]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    mov ecx, dword [esp + 0x54]
    mov eax, dword [eax + ry1]
    sub ecx, eax
    mov eax, ecx
    test eax, eax
    jns short .branch_69b
    neg eax
    add eax, edx
    add ebp, eax
    cmp ebp, esi
    jge short .branch_6d5
    mov ecx, dword [esp + 0x3c]
    mov edx, dword [esp + 0x38]
    movsx ecx, word [ecx + engine_1d8560]
    movsx edx, word [edx + engine_1d8560]
    mov eax, dword [ecx*4 + engine_1c5160]
    mov esi, dword [edx*4 + engine_1c5160]
    mov dword [edx*4 + engine_1c5160], eax
    mov dword [ecx*4 + engine_1c5160], esi
    inc edi
    cmp edi, ebx
    jl near .branch_551
    inc ebx
    cmp ebx, dword [esp + 0x4c]
    jl near .branch_54a
    test byte [esp], 5
    je near .branch_d79
    xor esi, esi
    xor ebx, ebx
    mov dword [esp + 0x50], esi
    mov dword [esp + 0x28], esi
    mov dword [esp + 0x4c], esi
    mov eax, dword [esp + 0x24]
    mov ebp, dword [ebx*4 + rx1]
    sub ebp, eax
    mov ecx, ebx
    shl ecx, 2
    mov edx, 0xffffffff
    mov edi, dword [ecx + engine_1c5160]
    mov eax, dword [esp + 0x24]
    mov esi, ebp
    mov ebp, dword [edi*4 + rx1]
    mov dword [ecx + engine_1c5160], edx
    sub ebp, eax
    test esi, esi
    jge short .branch_765
    mov edx, dword [esp + 0x50]
    mov eax, dword [ecx + rx1]
    mov dword [edx*4 + rx2], eax
    mov eax, dword [ecx + ry1]
    mov dword [edx*4 + ry2], eax
    lea eax, [edx + 1]
    mov dword [esp + 0x50], eax
    mov dword [edx*4 + engine_1c3160], eax
    mov eax, esi
    xor eax, ebp
    test eax, eax
    jge near .branch_823
    mov eax, esi
    sub eax, ebp
    shl ebx, 2
    mov dword [esp + 0x10], eax
    mov eax, edi
    mov dword [esp + 0x54], ebx
    shl eax, 2
    mov ebx, dword [ebx + rx1]
    mov dword [esp + 0x14], eax
    mov eax, dword [eax + rx1]
    mov ecx, dword [esp + 0x10]
    sub eax, ebx
    mov ebx, esi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x54]
    mov ecx, dword [edx + rx1]
    mov edx, dword [esp + 0x50]
    shl edx, 2
    add eax, ecx
    mov dword [esp + 0xc], edx
    mov dword [edx + rx2], eax
    mov edx, dword [esp + 0x14]
    mov eax, dword [esp + 0x54]
    mov edx, dword [edx + ry1]
    mov ebx, dword [eax + ry1]
    mov eax, edx
    mov ecx, dword [esp + 0x10]
    sub eax, ebx
    mov ebx, esi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x54]
    mov ecx, dword [edx + ry1]
    mov edx, dword [esp + 0xc]
    add eax, ecx
    mov dword [edx + ry2], eax
    test esi, esi
    jge short .branch_811
    mov eax, dword [esp + 0x4c]
    mov edx, dword [esp + 0x50]
    lea esi, [eax + 1]
    mov word [nosplit eax*2 + engine_1d8560], dx
    mov dword [esp + 0x4c], esi
    mov edx, dword [esp + 0x50]
    lea eax, [edx + 1]
    mov dword [esp + 0x50], eax
    mov dword [edx*4 + engine_1c3160], eax
    mov eax, dword [edi*4 + engine_1c5160]
    mov ebx, edi
    test eax, eax
    jge near .branch_710
    mov eax, dword [esp + 0x28]
    mov edx, dword [esp + 0x50]
    add eax, 3
    cmp eax, edx
    jg short .branch_856
    mov eax, edx
    mov edx, dword [esp + 0x28]
    mov dword [esp + 0x28], eax
    mov dword [eax*4 + engine_1c315c], edx
    jmp short .branch_85e
    mov eax, dword [esp + 0x28]
    mov dword [esp + 0x50], eax
    mov ebx, 1
    mov ecx, dword [esp + 4]
    cmp ebx, ecx
    jge short .branch_878
    cmp dword [ebx*4 + engine_1c5160], 0
    jge short .branch_878
    inc ebx
    jmp short .branch_867
    cmp ebx, dword [esp + 4]
    jl near .branch_703
    cmp dword [esp + 0x50], 2
    jle near .branch_1f8
    mov ebx, 1
    jmp near .branch_a2c
    xor edi, edi
    jmp near .branch_a23
    lea eax, [ebx + ebx]
    lea edx, [edi + edi]
    mov dword [esp + 0x44], eax
    mov dword [esp + 0x34], edx
    movsx ecx, word [eax + engine_1d8560]
    movsx edx, word [edx + engine_1d8560]
    mov eax, dword [ecx*4 + engine_1c3160]
    mov esi, dword [edx*4 + engine_1c3160]
    shl eax, 2
    mov dword [esp + 8], esi
    mov dword [esp + 0x14], eax
    mov esi, dword [ecx*4 + rx2]
    mov ebp, dword [eax + rx2]
    mov eax, esi
    sub eax, ebp
    test eax, eax
    jns short .branch_8ea
    neg eax
    mov ebp, eax
    mov eax, dword [esp + 0x14]
    mov esi, dword [ecx*4 + ry2]
    sub esi, dword [eax + ry2]
    mov eax, esi
    test eax, eax
    jns short .branch_905
    neg eax
    lea esi, [eax + ebp]
    mov eax, dword [edx*4 + rx2]
    mov ebp, dword [esp + 8]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx2]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_92c
    neg eax
    mov dword [esp + 0x10], eax
    mov eax, dword [edx*4 + ry2]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + ry2]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_950
    neg eax
    mov dword [esp + 0xc], eax
    mov eax, dword [esp + 0x10]
    add eax, dword [esp + 0xc]
    add esi, eax
    mov eax, dword [ecx*4 + rx2]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx2]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_97e
    neg eax
    mov dword [esp + 0xc], eax
    mov ecx, dword [ecx*4 + ry2]
    mov eax, dword [ebp*4 + ry2]
    sub ecx, eax
    mov eax, ecx
    mov ebp, dword [esp + 0xc]
    test eax, eax
    jns short .branch_99e
    neg eax
    add ebp, eax
    mov eax, dword [edx*4 + rx2]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    mov ecx, dword [esp + 0x54]
    mov eax, dword [eax + rx2]
    sub ecx, eax
    mov eax, ecx
    test eax, eax
    jns short .branch_9c3
    neg eax
    mov ecx, eax
    mov eax, dword [edx*4 + ry2]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    mov edx, dword [esp + 0x54]
    mov eax, dword [eax + ry2]
    sub edx, eax
    mov eax, edx
    test eax, eax
    jns short .branch_9e8
    neg eax
    add eax, ecx
    add ebp, eax
    cmp ebp, esi
    jge short .branch_a22
    mov edx, dword [esp + 0x34]
    mov ecx, dword [esp + 0x44]
    movsx edx, word [edx + engine_1d8560]
    movsx ecx, word [ecx + engine_1d8560]
    mov eax, dword [edx*4 + engine_1c3160]
    mov esi, dword [ecx*4 + engine_1c3160]
    mov dword [ecx*4 + engine_1c3160], eax
    mov dword [edx*4 + engine_1c3160], esi
    inc edi
    cmp edi, ebx
    jl near .branch_89e
    inc ebx
    cmp ebx, dword [esp + 0x4c]
    jl near .branch_897
    xor edx, edx
    xor ebx, ebx
    mov dword [esp + 4], edx
    mov dword [esp + 0x28], edx
    mov dword [esp + 0x4c], edx
    mov ecx, dword [esp + 0x18]
    mov ebp, dword [ebx*4 + ry2]
    sub ebp, ecx
    mov ecx, ebx
    mov esi, 0xffffffff
    shl ecx, 2
    mov eax, dword [esp + 0x18]
    mov edi, dword [ecx + engine_1c3160]
    mov dword [ecx + engine_1c3160], esi
    mov esi, ebp
    mov ebp, dword [edi*4 + ry2]
    sub ebp, eax
    test esi, esi
    jge short .branch_aa8
    mov edx, dword [esp + 4]
    mov eax, dword [ecx + rx2]
    mov dword [edx*4 + rx1], eax
    mov eax, dword [ecx + ry2]
    mov dword [edx*4 + ry1], eax
    lea eax, [edx + 1]
    mov dword [esp + 4], eax
    mov dword [edx*4 + engine_1c5160], eax
    mov eax, esi
    xor eax, ebp
    test eax, eax
    jge near .branch_b66
    mov eax, esi
    sub eax, ebp
    shl ebx, 2
    mov dword [esp + 0x14], eax
    mov eax, edi
    mov dword [esp + 0xc], ebx
    shl eax, 2
    mov ebx, dword [ebx + rx2]
    mov dword [esp + 0x54], eax
    mov eax, dword [eax + rx2]
    mov ecx, dword [esp + 0x14]
    sub eax, ebx
    mov ebx, esi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0xc]
    mov ecx, dword [edx + rx2]
    mov edx, dword [esp + 4]
    shl edx, 2
    add eax, ecx
    mov dword [esp + 0x10], edx
    mov dword [edx + rx1], eax
    mov edx, dword [esp + 0x54]
    mov eax, dword [esp + 0xc]
    mov edx, dword [edx + ry2]
    mov ebx, dword [eax + ry2]
    mov eax, edx
    mov ecx, dword [esp + 0x14]
    sub eax, ebx
    mov ebx, esi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0xc]
    mov ecx, dword [edx + ry2]
    mov edx, dword [esp + 0x10]
    add eax, ecx
    mov dword [edx + ry1], eax
    test esi, esi
    jge short .branch_b54
    mov eax, dword [esp + 0x4c]
    mov edx, dword [esp + 4]
    lea esi, [eax + 1]
    mov word [nosplit eax*2 + engine_1d8560], dx
    mov dword [esp + 0x4c], esi
    mov edx, dword [esp + 4]
    lea eax, [edx + 1]
    mov dword [esp + 4], eax
    mov dword [edx*4 + engine_1c5160], eax
    mov eax, dword [edi*4 + engine_1c3160]
    mov ebx, edi
    test eax, eax
    jge near .branch_a53
    mov eax, dword [esp + 0x28]
    mov edx, dword [esp + 4]
    add eax, 3
    cmp eax, edx
    jg short .branch_b99
    mov eax, edx
    mov edx, dword [esp + 0x28]
    mov dword [esp + 0x28], eax
    mov dword [eax*4 + engine_1c515c], edx
    jmp short .branch_ba1
    mov eax, dword [esp + 0x28]
    mov dword [esp + 4], eax
    mov ebx, 1
    mov ecx, dword [esp + 0x50]
    cmp ebx, ecx
    jge short .branch_bbb
    cmp dword [ebx*4 + engine_1c3160], 0
    jge short .branch_bbb
    inc ebx
    jmp short .branch_baa
    cmp ebx, dword [esp + 0x50]
    jl near .branch_a46
    cmp dword [esp + 4], 2
    jle near .branch_1f8
    mov ebx, 1
    jmp near .branch_d6f
    xor edi, edi
    jmp near .branch_d66
    lea eax, [ebx + ebx]
    lea ecx, [edi + edi]
    mov dword [esp + 0x40], eax
    mov dword [esp + 0x30], ecx
    movsx edx, word [eax + engine_1d8560]
    movsx ecx, word [ecx + engine_1d8560]
    mov eax, dword [edx*4 + engine_1c5160]
    mov esi, dword [ecx*4 + engine_1c5160]
    shl eax, 2
    mov dword [esp + 8], esi
    mov dword [esp + 0x10], eax
    mov esi, dword [edx*4 + rx1]
    mov ebp, dword [eax + rx1]
    mov eax, esi
    sub eax, ebp
    test eax, eax
    jns short .branch_c2d
    neg eax
    mov ebp, eax
    mov eax, dword [esp + 0x10]
    mov esi, dword [edx*4 + ry1]
    sub esi, dword [eax + ry1]
    mov eax, esi
    test eax, eax
    jns short .branch_c48
    neg eax
    lea esi, [eax + ebp]
    mov eax, dword [ecx*4 + rx1]
    mov ebp, dword [esp + 8]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx1]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_c6f
    neg eax
    mov dword [esp + 0x14], eax
    mov eax, dword [ecx*4 + ry1]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + ry1]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_c93
    neg eax
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x14]
    add eax, dword [esp + 0x54]
    add esi, eax
    mov eax, dword [edx*4 + rx1]
    mov dword [esp + 0x54], eax
    mov eax, dword [ebp*4 + rx1]
    sub dword [esp + 0x54], eax
    mov eax, dword [esp + 0x54]
    test eax, eax
    jns short .branch_cc1
    neg eax
    mov dword [esp + 0x54], eax
    mov edx, dword [edx*4 + ry1]
    mov eax, dword [ebp*4 + ry1]
    sub edx, eax
    mov eax, edx
    mov ebp, dword [esp + 0x54]
    test eax, eax
    jns short .branch_ce1
    neg eax
    add ebp, eax
    mov eax, dword [ecx*4 + rx1]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x10]
    mov edx, dword [esp + 0x54]
    mov eax, dword [eax + rx1]
    sub edx, eax
    mov eax, edx
    test eax, eax
    jns short .branch_d06
    neg eax
    mov edx, eax
    mov eax, dword [ecx*4 + ry1]
    mov dword [esp + 0x54], eax
    mov eax, dword [esp + 0x10]
    mov ecx, dword [esp + 0x54]
    mov eax, dword [eax + ry1]
    sub ecx, eax
    mov eax, ecx
    test eax, eax
    jns short .branch_d2b
    neg eax
    add eax, edx
    add ebp, eax
    cmp ebp, esi
    jge short .branch_d65
    mov ecx, dword [esp + 0x30]
    mov edx, dword [esp + 0x40]
    movsx ecx, word [ecx + engine_1d8560]
    movsx edx, word [edx + engine_1d8560]
    mov eax, dword [ecx*4 + engine_1c5160]
    mov esi, dword [edx*4 + engine_1c5160]
    mov dword [edx*4 + engine_1c5160], eax
    mov dword [ecx*4 + engine_1c5160], esi
    inc edi
    cmp edi, ebx
    jl near .branch_be1
    inc ebx
    cmp ebx, dword [esp + 0x4c]
    jl near .branch_bda
    mov esi, dword [esp + 4]
    mov eax, esi
    add esp, 0x58
    jmp near ceiling_sprite_restore
