; Find the nearest floor and ceiling around a movement position.
BITS 32

clipsectorlist equ 0x195f50
clipsectnum equ 0x28912e
sector equ 0x27c3a0
wall equ 0x2310a0
editstatus equ 0x14185
headspritesect equ 0x28891e
sprite equ 0x2040a0
tilesizy equ 0x1f4020
picanm equ 0x1ed3a0
sintable equ 0x2300a0
tilesizx equ 0x1f2020
nextspritesect equ 0x1f9ca0
getzsofslope equ 0x5e07a
clipinsideboxline equ 0x4c1b2
clipmove_return equ 0x52c82

; The remaining instructions retain their original virtual addresses.
range_branch_049 equ 0x56342
range_branch_0d9 equ 0x563d2
range_branch_115 equ 0x5640e
range_branch_14c equ 0x56445
range_branch_160 equ 0x56459
range_branch_176 equ 0x5646f
range_branch_186 equ 0x5647f
range_branch_1be equ 0x564b7
range_branch_1c2 equ 0x564bb
range_branch_1da equ 0x564d3
range_branch_1de equ 0x564d7
range_branch_216 equ 0x5650f
range_branch_235 equ 0x5652e
range_branch_284 equ 0x5657d
range_branch_2a7 equ 0x565a0
range_branch_2b9 equ 0x565b2
range_branch_2c9 equ 0x565c2
range_branch_2d1 equ 0x565ca
range_branch_300 equ 0x565f9
range_branch_319 equ 0x56612
range_branch_332 equ 0x5662b
range_branch_347 equ 0x56640
range_branch_35c equ 0x56655
range_branch_36b equ 0x56664
range_branch_36f equ 0x56668
range_branch_384 equ 0x5667d
range_branch_388 equ 0x56681
range_branch_3f3 equ 0x566ec
range_branch_3ff equ 0x566f8
range_get_sprite_head equ 0x56729
range_process_sprite equ 0x5673e
range_branch_46a equ 0x56763
range_branch_48e equ 0x56787
range_branch_4c5 equ 0x567be
range_branch_4f8 equ 0x567f1
range_branch_50e equ 0x56807
range_branch_54c equ 0x56845
range_branch_582 equ 0x5687b
range_branch_59f equ 0x56898
range_branch_5cd equ 0x568c6
range_branch_6cf equ 0x569c8
range_branch_705 equ 0x569fe
range_branch_723 equ 0x56a1c
range_branch_76a equ 0x56a63
range_branch_7bf equ 0x56ab8
range_branch_7cf equ 0x56ac8
range_branch_9f4 equ 0x56ced
range_branch_a03 equ 0x56cfc
range_branch_a3c equ 0x56d35
range_branch_a48 equ 0x56d41
range_branch_a94 equ 0x56d8d
range_branch_aa3 equ 0x56d9c
range_branch_aeb equ 0x56de4
range_branch_afa equ 0x56df3
range_branch_b2e equ 0x56e27
range_advance_sprite equ 0x56e51
range_branch_b64 equ 0x56e5d
range_test_sprite_sector equ 0x56e71
range_restore_stack equ 0x56e84

section .range_562f9 align=1 vstart=0x562f9 follows=.text
    push esi
    push edi
    push ebp
    sub esp, 0x7c
    push eax
    push edx
    push ebx

section .range_56307 align=1 vstart=0x56307 follows=.range_562f9
    jge short range_branch_049

section .range_5633d align=1 vstart=0x5633d follows=.range_56307
    jmp near range_restore_stack

section .range_56409 align=1 vstart=0x56409 follows=.range_5633d
    jmp near range_branch_3ff

section .range_56418 align=1 vstart=0x56418 follows=.range_56409
    jl near range_branch_3f3

section .range_5643b align=1 vstart=0x5643b follows=.range_56418
    jge short range_branch_14c

section .range_5643f align=1 vstart=0x5643f follows=.range_5643b
    jl near range_branch_3f3

section .range_5644f align=1 vstart=0x5644f follows=.range_5643f
    jle short range_branch_160

section .range_56453 align=1 vstart=0x56453 follows=.range_5644f
    jg near range_branch_3f3

section .range_56465 align=1 vstart=0x56465 follows=.range_56453
    jge short range_branch_176

section .range_56469 align=1 vstart=0x56469 follows=.range_56465
    jl near range_branch_3f3

section .range_56475 align=1 vstart=0x56475 follows=.range_56469
    jle short range_branch_186

section .range_56479 align=1 vstart=0x56479 follows=.range_56475
    jg near range_branch_3f3

section .range_564a7 align=1 vstart=0x564a7 follows=.range_56479
    jl near range_branch_3f3

section .range_564af align=1 vstart=0x564af follows=.range_564a7
    jle short range_branch_1be

section .range_564b5 align=1 vstart=0x564b5 follows=.range_564af
    jmp short range_branch_1c2

section .range_564cb align=1 vstart=0x564cb follows=.range_564b5
    jle short range_branch_1da

section .range_564d1 align=1 vstart=0x564d1 follows=.range_564cb
    jmp short range_branch_1de

section .range_564ee align=1 vstart=0x564ee follows=.range_564d1
    jge near range_branch_3f3

section .range_564fc align=1 vstart=0x564fc follows=.range_564ee
    jne short range_branch_216

section .range_56509 align=1 vstart=0x56509 follows=.range_564fc
    jne near range_branch_3f3

section .range_5651b align=1 vstart=0x5651b follows=.range_56509
    jne short range_branch_235

section .range_56528 align=1 vstart=0x56528 follows=.range_5651b
    jne near range_branch_3f3

section .range_56551 align=1 vstart=0x56551 follows=.range_56528
    jne short range_branch_2a7

section .range_56561 align=1 vstart=0x56561 follows=.range_56551
    jne short range_branch_284

section .range_56577 align=1 vstart=0x56577 follows=.range_56561
    jle near range_branch_3f3

section .range_5658b align=1 vstart=0x5658b follows=.range_56577
    jne short range_branch_2a7

section .range_5659a align=1 vstart=0x5659a follows=.range_5658b
    jle near range_branch_3f3

section .range_565b0 align=1 vstart=0x565b0 follows=.range_5659a
    jmp short range_branch_2c9

section .range_565bc align=1 vstart=0x565bc follows=.range_565b0
    je short range_branch_2d1

section .range_565c8 align=1 vstart=0x565c8 follows=.range_565bc
    jge short range_branch_2b9

section .range_565cf align=1 vstart=0x565cf follows=.range_565c8
    jge short range_branch_300

section .range_56608 align=1 vstart=0x56608 follows=.range_565cf
    jle short range_branch_319

section .range_5660c align=1 vstart=0x5660c follows=.range_56608
    jl near range_branch_3f3

section .range_56621 align=1 vstart=0x56621 follows=.range_5660c
    jge short range_branch_332

section .range_56625 align=1 vstart=0x56625 follows=.range_56621
    jg near range_branch_3f3

section .range_56636 align=1 vstart=0x56636 follows=.range_56625
    jge short range_branch_347

section .range_5663a align=1 vstart=0x5663a follows=.range_56636
    jl near range_branch_3f3

section .range_5664b align=1 vstart=0x5664b follows=.range_5663a
    jle short range_branch_35c

section .range_5664f align=1 vstart=0x5664f follows=.range_5664b
    jg near range_branch_3f3

section .range_5665c align=1 vstart=0x5665c follows=.range_5664f
    jle short range_branch_36b

section .range_56662 align=1 vstart=0x56662 follows=.range_5665c
    jmp short range_branch_36f

section .range_56675 align=1 vstart=0x56675 follows=.range_56662
    jle short range_branch_384

section .range_5667b align=1 vstart=0x5667b follows=.range_56675
    jmp short range_branch_388

section .range_56689 align=1 vstart=0x56689 follows=.range_5667b
    jge short range_branch_3f3

section .range_566d6 align=1 vstart=0x566d6 follows=.range_56689
    jge short range_branch_3f3

section .range_56700 align=1 vstart=0x56700 follows=.range_566d6
    jl near range_branch_115

section .range_56718 align=1 vstart=0x56718 follows=.range_56700
    jg near range_branch_0d9

section .range_56724 align=1 vstart=0x56724 follows=.range_56718
    jmp near range_test_sprite_sector

section .range_56739 align=1 vstart=0x56739 follows=.range_56724
    jmp near range_branch_b64

section .range_56758 align=1 vstart=0x56758 follows=.range_56739
    jne short range_branch_46a

section .range_56761 align=1 vstart=0x56761 follows=.range_56758
    jne short range_branch_48e

section .range_5676f align=1 vstart=0x5676f follows=.range_56761
    jne near range_advance_sprite

section .range_56781 align=1 vstart=0x56781 follows=.range_5676f
    je near range_advance_sprite

section .range_567a7 align=1 vstart=0x567a7 follows=.range_56781
    jb short range_branch_4c5
    jbe near range_branch_59f
    cmp bx, 0x20
    je near range_branch_723
    jmp near range_branch_afa

section .range_567c1 align=1 vstart=0x567c1 follows=.range_567a7
    jne near range_branch_afa

section .range_567ed align=1 vstart=0x567ed follows=.range_567c1
    jns short range_branch_4f8

section .range_567f3 align=1 vstart=0x567f3 follows=.range_567ed
    jg near range_branch_afa

section .range_56803 align=1 vstart=0x56803 follows=.range_567f3
    jns short range_branch_50e

section .range_56809 align=1 vstart=0x56809 follows=.range_56803
    jg near range_branch_afa

section .range_5683b align=1 vstart=0x5683b follows=.range_56809
    je short range_branch_54c

section .range_56853 align=1 vstart=0x56853 follows=.range_5683b
    je short range_branch_582

section .range_56893 align=1 vstart=0x56893 follows=.range_56853
    jmp near range_branch_afa
    movsx ebx, word [ebp + 0xe]
    mov eax, dword [ebx*4 + picanm]
    sar eax, 8
    and eax, 0xff
    movsx edx, al
    movsx eax, byte [ebp + 0x16]
    add eax, edx
    mov edx, dword [esp + 0x7c]
    xor dh, dh
    and dl, 4
    movsx edx, dx
    test edx, edx
    jle short range_branch_5cd
    neg eax
    movsx edx, word [ebp + 0x1c]
    mov dword [esp + 0x74], edx
    xor edx, edx
    mov dl, byte [ebp + 0x14]
    mov dword [esp + 0x30], edx
    mov edx, dword [esp + 0x74]
    and edx, 0x7ff
    mov esi, dword [esp + 0x30]
    movsx edx, word [nosplit edx*2 + sintable]
    imul esi, edx
    mov edx, dword [esp + 0x74]
    add edx, 0x600
    and edx, 0x7ff
    mov dword [esp + 0x3c], esi
    mov esi, dword [esp + 0x30]
    movsx edx, word [nosplit edx*2 + sintable]
    imul esi, edx
    movsx edx, word [nosplit ebx*2 + tilesizx]
    mov dword [esp + 0x30], edx
    sar edx, 1
    mov edi, dword [esp + 0x70]
    add edx, eax
    mov eax, dword [esp + 0x3c]
    mov ebx, edx
    mov dword [esp + 0x74], edx
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [esp + 0x30]
    sub edi, eax
    mov eax, dword [esp + 0x3c]
    mov dword [esp + 0x70], edi
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [esp + 0x74]
    add edi, eax
    mov eax, esi
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [esp + 0x30]
    sub ecx, eax
    mov eax, esi
    mov dword [esp + 0x6c], esi
    imul ebx
    shrd eax, edx, 0x10
    lea esi, [ecx + eax]
    mov eax, dword [esp + 0xa8]
    inc eax
    push eax
    push esi
    mov ebx, dword [esp + 0x78]
    push edi
    mov edx, dword [esp + 0x10]
    mov eax, dword [esp + 0x14]
    call clipinsideboxline
    test eax, eax
    je near range_branch_afa
    mov eax, dword [ebp + 8]
    mov dword [esp + 0x2c], eax
    movsx eax, word [ebp + 0xe]
    movsx edx, word [nosplit eax*2 + tilesizy]
    xor eax, eax
    mov al, byte [ebp + 0x15]
    imul eax, edx
    add eax, eax
    mov dword [esp + 0x74], eax
    mov eax, dword [esp + 0x7c]
    xor ah, ah
    and al, 0x80
    cwde
    test eax, eax
    je short range_branch_6cf
    mov eax, dword [esp + 0x74]
    add dword [esp + 0x2c], eax
    movsx eax, word [ebp + 0xe]
    shl eax, 2
    test byte [eax + picanm+2], 0xff
    je short range_branch_705
    mov eax, dword [eax + picanm]
    sar eax, 0x10
    and eax, 0xff
    movsx edx, al
    xor eax, eax
    mov al, byte [ebp + 0x15]
    imul eax, edx
    mov ebx, dword [esp + 0x2c]
    shl eax, 2
    sub ebx, eax
    mov dword [esp + 0x2c], ebx
    mov eax, dword [esp + 0x74]
    mov edx, dword [esp + 0x2c]
    add eax, eax
    mov ch, 1
    sub edx, eax
    mov byte [esp + 0x84], ch
    mov dword [esp + 0x28], edx
    jmp near range_branch_afa
    mov eax, dword [ebp + 8]
    mov dword [esp + 0x2c], eax
    mov dword [esp + 0x28], eax
    mov eax, dword [esp + 0x7c]
    xor ah, ah
    and al, 0x40
    cwde
    test eax, eax
    je short range_branch_76a
    mov eax, dword [esp + 0x7c]
    xor ah, ah
    and al, 8
    cwde
    test eax, eax
    sete al
    mov edi, dword [esp + 0x2c]
    mov edx, eax
    mov eax, dword [esp]
    and edx, 0xff
    cmp eax, edi
    setg al
    and eax, 0xff
    cmp eax, edx
    je near range_advance_sprite
    movsx ebx, word [ebp + 0xe]
    mov eax, dword [ebx*4 + picanm]
    sar eax, 8
    mov edx, dword [ebx*4 + picanm]
    and eax, 0xff
    sar edx, 0x10
    mov dword [esp + 0x40], eax
    and edx, 0xff
    mov al, byte [esp + 0x40]
    mov dword [esp + 0x40], edx
    movsx esi, al
    movsx eax, byte [ebp + 0x16]
    mov dl, byte [esp + 0x40]
    add eax, esi
    movsx esi, dl
    movsx edx, byte [ebp + 0x17]
    add edx, esi
    mov esi, dword [esp + 0x7c]
    and esi, 4
    movsx esi, si
    test esi, esi
    jle short range_branch_7bf
    neg eax
    mov esi, dword [esp + 0x7c]
    and esi, 8
    movsx esi, si
    test esi, esi
    jle short range_branch_7cf
    neg edx
    movsx esi, word [ebp + 0x1c]
    mov dword [esp + 0x24], esi
    add esi, 0x200
    and esi, 0x7ff
    movsx esi, word [nosplit esi*2 + sintable]
    mov dword [esp + 0x20], esi
    mov esi, dword [esp + 0x24]
    movsx esi, word [nosplit esi*2 + sintable]
    mov dword [esp + 0x1c], esi
    movsx esi, word [nosplit ebx*2 + tilesizx]
    movsx ebx, word [nosplit ebx*2 + tilesizy]
    mov dword [esp + 0x14], ebx
    xor ebx, ebx
    mov bl, byte [ebp + 0x15]
    mov dword [esp + 0x18], esi
    mov dword [esp + 0xc], ebx
    mov ebx, dword [esp + 0x18]
    sar ebx, 1
    movzx esi, byte [ebp + 0x14]
    add eax, ebx
    mov ebx, esi
    imul ebx, eax
    mov eax, dword [esp + 0x14]
    sar eax, 1
    add eax, edx
    mov edx, dword [esp + 0xc]
    imul edx, eax
    mov dword [esp + 0x10], esi
    mov esi, dword [esp + 0x20]
    mov dword [esp + 0x3c], ebx
    mov eax, dword [esp + 0x1c]
    mov edi, edx
    mov dword [esp + 0x6c], edx
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10
    mov edx, dword [esp + 8]
    mov ebx, dword [esp + 0x70]
    mov esi, dword [esp + 0x20]
    mov edi, dword [esp + 0x3c]
    sub eax, edx
    neg esi
    add ebx, eax
    mov eax, dword [esp + 0x1c]
    mov dword [esp + 0x70], ebx
    mov ebx, dword [esp + 0x6c]
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10
    sub eax, dword [esp + 4]
    mov edi, dword [esp + 0x10]
    add ecx, eax
    mov eax, dword [esp + 0x18]
    imul eax, edi
    mov dword [esp + 0x30], eax
    mov ebx, eax
    mov eax, dword [esp + 0x1c]
    mov edi, dword [esp + 0x70]
    imul ebx
    shrd eax, edx, 0x10
    sub edi, eax
    mov eax, dword [esp + 0x20]
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [esp + 0xc]
    lea esi, [ecx + eax]
    mov eax, dword [esp + 0x14]
    imul eax, edx
    mov dword [esp + 0x30], eax
    mov ebx, eax
    mov eax, dword [esp + 0x20]
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, eax
    mov dword [esp + 0x74], eax
    neg ebx
    mov dword [esp + 0x74], ebx
    lea eax, [ebx + edi]
    mov dword [esp + 0x34], eax
    mov eax, dword [esp + 0x70]
    add eax, ebx
    mov ebx, dword [esp + 0x30]
    mov dword [esp + 0x60], eax
    mov eax, dword [esp + 0x1c]
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, eax
    mov dword [esp + 0x74], eax
    neg ebx
    mov dword [esp + 0x74], ebx
    lea eax, [ebx + esi]
    mov dword [esp + 0x64], eax
    lea eax, [ebx + ecx]
    mov dword [esp + 0x38], eax
    mov eax, dword [esp + 0xa8]
    add eax, 4
    mov dword [esp + 0x40], eax
    movsx eax, word [ebp + 0x1c]
    add eax, 0x100
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    mov ebx, dword [esp + 0x40]
    cwde
    imul ebx
    shrd eax, edx, 0xe
    mov dword [esp + 0x40], eax
    movsx eax, word [ebp + 0x1c]
    sub eax, 0x100
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    cwde
    mov ebp, dword [esp + 0x70]
    imul ebx
    shrd eax, edx, 0xe
    mov edx, dword [esp + 0x40]
    mov ebx, dword [esp + 0x34]
    sub edi, eax
    add ecx, eax
    add ebp, edx
    sub ebx, edx
    add esi, edx
    mov dword [esp + 0x70], ebp
    mov dword [esp + 0x34], ebx
    mov ebp, dword [esp + 0x60]
    mov ebx, dword [esp + 0x64]
    add ebp, eax
    sub ebx, eax
    mov dword [esp + 0x60], ebp
    mov dword [esp + 0x64], ebx
    mov ebp, dword [esp + 0x38]
    mov eax, ecx
    sub ebp, edx
    xor eax, esi
    mov dword [esp + 0x38], ebp
    test eax, eax
    jge short range_branch_a03
    mov eax, dword [esp + 0x70]
    xor eax, edi
    test eax, eax
    jge short range_branch_9f4
    mov eax, dword [esp + 0x70]
    imul eax, esi
    mov edx, edi
    imul edx, ecx
    cmp eax, edx
    setl al
    mov ah, al
    cmp ecx, esi
    setl al
    mov bh, byte [esp + 0x84]
    xor al, ah
    xor bh, al
    mov byte [esp + 0x84], bh
    jmp short range_branch_a03
    cmp dword [esp + 0x70], 0
    jl short range_branch_a03
    xor byte [esp + 0x84], 1
    mov eax, dword [esp + 0x64]
    xor eax, esi
    test eax, eax
    jge short range_branch_a48
    mov eax, dword [esp + 0x34]
    xor eax, edi
    test eax, eax
    jge short range_branch_a3c
    mov edx, dword [esp + 0x64]
    imul edi, edx
    mov eax, dword [esp + 0x34]
    imul eax, esi
    cmp edi, eax
    setl al
    mov ah, al
    cmp esi, edx
    setl al
    xor al, ah
    xor byte [esp + 0x84], al
    jmp short range_branch_a48
    test edi, edi
    jl short range_branch_a48
    xor byte [esp + 0x84], 1
    mov eax, dword [esp + 0x64]
    mov esi, dword [esp + 0x38]
    xor eax, esi
    test eax, eax
    jge short range_branch_aa3
    mov eax, dword [esp + 0x34]
    mov edi, dword [esp + 0x60]
    xor eax, edi
    test eax, eax
    jge short range_branch_a94
    mov eax, dword [esp + 0x34]
    imul eax, esi
    mov ebx, dword [esp + 0x64]
    mov edx, edi
    imul edx, ebx
    cmp eax, edx
    setl al
    mov ah, al
    cmp ebx, esi
    setl al
    mov dh, byte [esp + 0x84]
    xor al, ah
    xor dh, al
    mov byte [esp + 0x84], dh
    jmp short range_branch_aa3
    cmp dword [esp + 0x34], 0
    jl short range_branch_aa3
    xor byte [esp + 0x84], 1
    mov eax, dword [esp + 0x38]
    xor eax, ecx
    test eax, eax
    jge short range_branch_afa
    mov eax, dword [esp + 0x60]
    mov edi, dword [esp + 0x70]
    xor eax, edi
    test eax, eax
    jge short range_branch_aeb
    mov edx, dword [esp + 0x60]
    imul edx, ecx
    mov ebx, dword [esp + 0x38]
    mov eax, edi
    imul eax, ebx
    cmp edx, eax
    setl al
    mov ah, al
    cmp ecx, ebx
    setg al
    mov bh, byte [esp + 0x84]
    xor al, ah
    xor bh, al
    mov byte [esp + 0x84], bh
    jmp short range_branch_afa
    cmp dword [esp + 0x60], 0
    jl short range_branch_afa
    xor byte [esp + 0x84], 1
    cmp byte [esp + 0x84], 0
    je short range_advance_sprite
    mov eax, dword [esp]
    mov ebp, dword [esp + 0x2c]
    cmp eax, ebp
    jle short range_branch_b2e
    mov edx, dword [esp + 0x98]
    cmp ebp, dword [edx]
    jle short range_branch_b2e
    mov eax, dword [esp + 0x68]
    mov dword [edx], ebp
    mov edx, dword [esp + 0x9c]
    add eax, 0xc000
    mov dword [edx], eax
    mov eax, dword [esp]
    mov ecx, dword [esp + 0x28]
    cmp eax, ecx
    jge short range_advance_sprite
    mov edx, dword [esp + 0xa0]
    cmp ecx, dword [edx]
    jge short range_advance_sprite
    mov eax, dword [esp + 0x68]
    mov dword [edx], ecx
    mov edx, dword [esp + 0xa4]
    add eax, 0xc000
    mov dword [edx], eax
    mov eax, dword [esp + 0x68]
    movsx eax, word [nosplit eax*2 + nextspritesect]
    mov dword [esp + 0x68], eax
    mov ebx, dword [esp + 0x68]
    test ebx, ebx
    jge near range_process_sprite
    inc dword [esp + 0x78]
    mov edx, dword [esp + 0x78]
    movsx eax, word [clipsectnum]
    cmp eax, edx
    jg near range_get_sprite_head
    add esp, 0x88
    jmp clipmove_return
