; Trace a direction for tagged walls, sectors, and sprites.
BITS 32

sintable equ 0x2300a0
clipsectorlist equ 0x195f50
sector equ 0x27c3a0
wall equ 0x2310a0
headspritesect equ 0x28891e
sprite equ 0x2040a0
tilesizy equ 0x1f4020
picanm equ 0x1ed3a0
tilesizx equ 0x1f2020
nextspritesect equ 0x1f9ca0
lintersect equ 0x5261d

; The remaining instructions retain their original virtual addresses.
neartag_process_sector equ 0x5209c
neartag_process_wall equ 0x520e5
neartag_branch_185 equ 0x52146
neartag_branch_1b1 equ 0x52172
neartag_branch_1cd equ 0x5218e
neartag_branch_1e9 equ 0x521aa
neartag_branch_1fd equ 0x521be
neartag_branch_293 equ 0x52254
neartag_branch_2ab equ 0x5226c
neartag_branch_31c equ 0x522dd
neartag_find_queued_sector equ 0x522f0
neartag_branch_339 equ 0x522fa
neartag_branch_33e equ 0x522ff
neartag_advance_wall equ 0x5231d
neartag_test_wall equ 0x52329
neartag_process_sprite equ 0x5234a
neartag_branch_3b7 equ 0x52378
neartag_test_sprite_tags equ 0x52394
neartag_branch_47a equ 0x5243b
neartag_branch_4b1 equ 0x52472
neartag_branch_574 equ 0x52535
neartag_branch_582 equ 0x52543
neartag_branch_591 equ 0x52552
neartag_branch_59f equ 0x52560
neartag_advance_sprite equ 0x525e0
neartag_test_sprite equ 0x525ec
neartag_restore_stack equ 0x52612

section .neartag_51fc1 align=1 vstart=0x51fc1 follows=.text
    push esi
    push edi
    push ebp
    sub esp, 0x5c

section .neartag_52002 align=1 vstart=0x52002 follows=.neartag_51fc1
    jl near neartag_restore_stack

section .neartag_52014 align=1 vstart=0x52014 follows=.neartag_52002
    jl near neartag_restore_stack

section .neartag_5201d align=1 vstart=0x5201d follows=.neartag_52014
    jg near neartag_restore_stack

section .neartag_5203e align=1 vstart=0x5203e follows=.neartag_5201d
    imul ebx
    shrd eax, edx, 0xe

section .neartag_52066 align=1 vstart=0x52066 follows=.neartag_5203e
    imul ebx
    shrd eax, edx, 0xe

section .neartag_520e0 align=1 vstart=0x520e0 follows=.neartag_52066
    jmp near neartag_test_wall

section .neartag_52116 align=1 vstart=0x52116 follows=.neartag_520e0
    jl short neartag_branch_1b1

section .neartag_52126 align=1 vstart=0x52126 follows=.neartag_52116
    je short neartag_branch_185

section .neartag_5213d align=1 vstart=0x5213d follows=.neartag_52126
    je short neartag_branch_185

section .neartag_52154 align=1 vstart=0x52154 follows=.neartag_5213d
    je short neartag_branch_1b1

section .neartag_5216b align=1 vstart=0x5216b follows=.neartag_52154
    je short neartag_branch_1b1

section .neartag_52180 align=1 vstart=0x52180 follows=.neartag_5216b
    je short neartag_branch_1cd

section .neartag_52187 align=1 vstart=0x52187 follows=.neartag_52180
    je short neartag_branch_1cd

section .neartag_5219c align=1 vstart=0x5219c follows=.neartag_52187
    je short neartag_branch_1e9

section .neartag_521a3 align=1 vstart=0x521a3 follows=.neartag_5219c
    je short neartag_branch_1e9

section .neartag_521b0 align=1 vstart=0x521b0 follows=.neartag_521a3
    jne short neartag_branch_1fd

section .neartag_521b8 align=1 vstart=0x521b8 follows=.neartag_521b0
    jl near neartag_advance_wall
    mov eax, dword [esp + 0x10]
    mov edx, dword [esp + 0x40]
    mov ebx, dword [esp + 0x28]
    sub eax, edx
    mov edx, esi
    sub edx, ebx
    mov ebx, eax
    imul ebx, edx
    mov ecx, dword [esp + 0x40]
    mov edx, edi
    mov eax, dword [esp + 0x38]
    sub edx, ecx
    sub eax, dword [esp + 0x28]
    imul eax, edx
    cmp ebx, eax
    jl near neartag_advance_wall
    mov eax, esp
    push eax
    lea eax, [esp + 8]
    push eax
    lea eax, [esp + 0x10]
    push eax
    push esi
    push edi
    mov esi, dword [esp + 0x4c]
    push esi
    mov edi, dword [esp + 0x28]
    push edi
    mov eax, dword [esp + 0x48]
    mov edx, dword [esp + 0x4c]
    push eax
    mov ecx, dword [esp + 0x54]
    mov ebx, dword [esp + 0x40]
    push edx
    mov eax, dword [esp + 0x64]
    mov edx, dword [esp + 0x4c]
    call lintersect
    cmp eax, 1
    jne near neartag_advance_wall
    mov esi, dword [esp + 0x50]
    test si, si
    je near neartag_branch_31c
    mov eax, esi
    xor ah, ah
    and al, 1
    cwde
    test eax, eax
    je short neartag_branch_293
    mov edx, dword [esp + 0x70]
    mov eax, dword [esp + 0x58]
    mov word [edx], ax
    mov eax, dword [esp + 0x50]
    xor ah, ah
    and al, 2
    cwde
    test eax, eax
    je short neartag_branch_2ab
    mov edx, dword [esp + 0x74]
    mov eax, dword [esp + 0x24]
    mov word [edx], ax
    movsx edx, word [esp + 0x6c]
    lea eax, [edx + 0x800]
    mov esi, dword [esp + 4]
    and eax, 0x7ff
    mov ebx, dword [esp + 0x28]
    mov ecx, dword [esp + 0x40]
    mov di, word [nosplit eax*2 + sintable]
    lea eax, [edx + 0xa00]
    sub esi, ebx
    and eax, 0x7ff
    movsx edi, di
    mov dx, word [nosplit eax*2 + sintable]
    mov eax, dword [esp + 8]
    movsx ebx, dx
    sub eax, ecx
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0xe
    mov edx, dword [esp + 0x7c]
    mov dword [edx], eax
    mov eax, dword [esp + 8]
    mov dword [esp + 0x34], eax
    mov eax, dword [esp + 4]
    mov dword [esp + 0x30], eax
    mov eax, dword [esp]
    mov dword [esp + 0x2c], eax
    cmp word [esp + 0x58], 0
    jl short neartag_advance_wall
    movsx eax, word [esp + 0x44]
    mov ebx, dword [esp + 0x58]
    jmp short neartag_branch_339
    cmp bx, word [nosplit eax*2 + clipsectorlist]
    je short neartag_branch_33e
    dec eax
    test eax, eax
    jge short neartag_find_queued_sector
    test eax, eax
    jge short neartag_advance_wall
    movsx eax, word [esp + 0x44]
    mov ecx, dword [esp + 0x44]
    mov edx, dword [esp + 0x58]
    inc ecx
    mov word [nosplit eax*2 + clipsectorlist], dx
    mov dword [esp + 0x44], ecx
    mov ecx, dword [esp + 0x24]
    inc ecx
    add ebp, 0x20
    mov dword [esp + 0x24], ecx
    movsx eax, word [esp + 0x48]
    cmp eax, dword [esp + 0x24]
    jge near neartag_process_wall
    movsx eax, word [esp + 0x54]
    movsx eax, word [nosplit eax*2 + headspritesect]
    jmp near neartag_test_sprite
    imul esi, esi, 0x2c
    xor ebx, ebx
    mov al, byte [esp + 0x84]
    mov word [esp + 0x50], bx
    and al, 1
    add esi, sprite
    and eax, 0xff
    je short neartag_branch_3b7
    cmp word [esi + 0x26], 0
    je short neartag_branch_3b7
    mov word [esp + 0x50], 1
    mov al, byte [esp + 0x84]
    and al, 2
    and eax, 0xff
    je short neartag_test_sprite_tags
    cmp word [esi + 0x28], 0
    je short neartag_test_sprite_tags
    or byte [esp + 0x50], 1
    cmp word [esp + 0x50], 0
    je near neartag_advance_sprite
    mov eax, dword [esi]
    mov dword [esp + 0x10], eax
    mov eax, dword [esi + 4]
    mov dword [esp + 0x38], eax
    mov eax, dword [esi + 8]
    mov ebp, dword [esp + 0x40]
    mov dword [esp + 0x18], eax
    mov eax, dword [esp + 0x10]
    mov edx, dword [esp + 0x3c]
    sub eax, ebp
    imul eax, edx
    mov ebx, dword [esp + 0x28]
    mov edx, dword [esp + 0x38]
    mov ecx, dword [esp + 0xc]
    sub edx, ebx
    imul edx, ecx
    lea edi, [eax + edx]
    test edi, edi
    jle near neartag_advance_sprite
    mov eax, dword [esp + 0x3c]
    imul eax, eax
    mov ebp, ecx
    imul ebp, ecx
    add ebp, eax
    je near neartag_advance_sprite
    mov eax, dword [esp + 0x1c]
    mov ecx, ebp
    mov ebx, edi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x20]
    add edx, eax
    mov dword [esp], edx
    movsx eax, word [esi + 0xe]
    movsx edx, word [nosplit eax*2 + tilesizy]
    xor eax, eax
    mov al, byte [esi + 0x15]
    imul eax, edx
    mov dx, word [esi + 0xc]
    xor dh, dh
    and dl, 0x80
    movsx edx, dx
    test edx, edx
    je short neartag_branch_47a
    mov ebx, dword [esp + 0x18]
    lea edx, [eax + eax]
    add ebx, edx
    mov dword [esp + 0x18], ebx
    movsx edx, word [esi + 0xe]
    shl edx, 2
    test byte [edx + picanm+2], 0xff
    je short neartag_branch_4b1
    mov edx, dword [edx + picanm]
    sar edx, 0x10
    xor ebx, ebx
    and edx, 0xff
    mov bl, byte [esi + 0x15]
    movsx edx, dl
    imul edx, ebx
    mov ecx, dword [esp + 0x18]
    shl edx, 2
    sub ecx, edx
    mov dword [esp + 0x18], ecx
    mov edx, dword [esp]
    mov ebx, dword [esp + 0x18]
    cmp edx, ebx
    jg near neartag_advance_sprite
    shl eax, 2
    mov edx, ebx
    mov ecx, dword [esp]
    sub edx, eax
    cmp edx, ecx
    jg near neartag_advance_sprite
    mov eax, dword [esp + 0x38]
    mov edx, dword [esp + 0x28]
    mov ebx, dword [esp + 0x3c]
    sub eax, edx
    imul eax, ebx
    mov ecx, dword [esp + 0x40]
    mov edx, dword [esp + 0x10]
    sub edx, ecx
    imul edx, dword [esp + 0xc]
    sub eax, edx
    mov ecx, ebp
    mov ebx, eax
    mov eax, dword [esp + 0x3c]
    imul ebx
    idiv ecx
    mov dword [esp + 0x14], eax
    mov eax, dword [esp + 0xc]
    imul ebx
    idiv ecx
    imul eax, eax
    mov ebx, dword [esp + 0x14]
    imul ebx, ebx
    add ebx, eax
    movsx eax, word [esi + 0xe]
    movsx edx, word [nosplit eax*2 + tilesizx]
    xor eax, eax
    mov al, byte [esi + 0x14]
    imul eax, edx
    imul eax, eax
    sar eax, 7
    cmp ebx, eax
    jg near neartag_advance_sprite
    mov eax, dword [esp + 0x3c]
    mov ebx, edi
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x40]
    add edx, eax
    mov eax, dword [esp + 0xc]
    mov dword [esp + 8], edx
    imul ebx
    idiv ecx
    mov edx, dword [esp + 0x28]
    mov esi, dword [esp + 0x40]
    add edx, eax
    mov eax, dword [esp + 8]
    mov edi, dword [esp + 0x28]
    sub eax, esi
    mov dword [esp + 4], edx
    test eax, eax
    jns short neartag_branch_574
    neg eax
    mov edx, eax
    mov eax, dword [esp + 4]
    sub eax, edi
    test eax, eax
    jns short neartag_branch_582
    neg eax
    lea ebx, [edx + eax]
    mov eax, dword [esp + 0x34]
    sub eax, esi
    test eax, eax
    jns short neartag_branch_591
    neg eax
    mov edx, eax
    mov eax, dword [esp + 0x30]
    sub eax, edi
    test eax, eax
    jns short neartag_branch_59f
    neg eax
    add eax, edx
    cmp ebx, eax
    jge short neartag_advance_sprite
    mov edx, dword [esp + 0x78]
    mov eax, dword [esp + 0x24]
    mov word [edx], ax
    movsx edx, word [esp + 0x6c]
    lea eax, [edx + 0x800]
    and eax, 0x7ff
    mov ebx, dword [esp + 0x40]
    mov ebp, dword [esp + 4]
    mov si, word [nosplit eax*2 + sintable]
    lea eax, [edx + 0xa00]
    sub ebp, edi
    and eax, 0x7ff
    movsx edi, si
    mov dx, word [nosplit eax*2 + sintable]
    mov eax, dword [esp + 8]
    mov esi, ebp
    sub eax, ebx
    movsx ebx, dx
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0xe
    mov edx, dword [esp + 0x7c]
    mov dword [edx], eax
    mov eax, dword [esp + 8]
    mov dword [esp + 0x34], eax
    mov eax, dword [esp + 4]
    mov dword [esp + 0x30], eax
    mov eax, dword [esp]
    mov dword [esp + 0x2c], eax
    mov eax, dword [esp + 0x24]
    movsx eax, word [nosplit eax*2 + nextspritesect]
    mov dword [esp + 0x24], eax
    mov esi, dword [esp + 0x24]
    test esi, esi
    jge near neartag_process_sprite
    mov eax, dword [esp + 0x4c]
    inc eax
    mov edx, dword [esp + 0x44]
    mov dword [esp + 0x4c], eax
    cmp ax, dx
    jl near neartag_process_sector
    xor eax, eax
    add esp, 0x5c
    pop ebp
    pop edi
    pop esi
    ret 0x1c
